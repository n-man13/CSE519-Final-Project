"""Create comparison plots from one or more 20 Questions experiment JSON files."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import statistics
import sys
import textwrap
from typing import Any


PARAMETER_COUNTS_B = {
    "llama3.2": 3.2,
    "vanta-research/apollo-astralis-4b": 4.0,
    "thox-ai/thoxhuman-chat-8b": 8.2,
    "huihui_ai/qwen3.5-abliterated:4b": 4.5,
}


@dataclass(frozen=True)
class Experiment:
    name: str
    status: str
    models: tuple[str, ...]
    games: tuple[dict[str, Any], ...]


def _validate_game(game: Any, source: Path) -> dict[str, Any]:
    if not isinstance(game, dict):
        raise ValueError(f"{source}: each game must be a JSON object.")
    for key in ("questioner_model", "answerer_model", "won", "turns"):
        if key not in game:
            raise ValueError(f"{source}: game is missing required field {key!r}.")
    if not isinstance(game["questioner_model"], str):
        raise ValueError(f"{source}: game questioner_model must be a string.")
    if not isinstance(game["answerer_model"], str):
        raise ValueError(f"{source}: game answerer_model must be a string.")
    if not isinstance(game["won"], bool):
        raise ValueError(f"{source}: game won must be true or false.")
    if not isinstance(game["turns"], list):
        raise ValueError(f"{source}: game turns must be a list.")
    if not all(isinstance(turn, dict) for turn in game["turns"]):
        raise ValueError(f"{source}: each turn must be a JSON object.")
    return game


def load_experiment(path: Path) -> Experiment:
    """Load a matrix checkpoint, a batch result, or a single-game result."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Could not read JSON experiment {path}: {error}") from error
    if not isinstance(payload, dict):
        raise ValueError(f"{path}: the JSON root must be an object.")

    raw_games: list[Any] = []
    model_names = payload.get("models")
    if "pairs" in payload:
        pairs = payload["pairs"]
        if not isinstance(pairs, list):
            raise ValueError(f"{path}: pairs must be a list.")
        for pair in pairs:
            if not isinstance(pair, dict) or not isinstance(pair.get("games"), list):
                raise ValueError(f"{path}: each pair must contain a games list.")
            raw_games.extend(pair["games"])
        active_pair = payload.get("in_progress_pair")
        if active_pair is not None:
            if not isinstance(active_pair, dict) or not isinstance(
                active_pair.get("games"), list
            ):
                raise ValueError(f"{path}: in_progress_pair must contain a games list.")
            raw_games.extend(active_pair["games"])
    elif "games" in payload:
        if not isinstance(payload["games"], list):
            raise ValueError(f"{path}: games must be a list.")
        raw_games = payload["games"]
    elif "turns" in payload:
        raw_games = [payload]
    else:
        raise ValueError(
            f"{path}: expected a matrix, batch, or single-game result JSON."
        )

    games = tuple(_validate_game(game, path) for game in raw_games)
    if not games:
        raise ValueError(f"{path}: no completed games were found to plot.")

    discovered_models = sorted(
        {
            model
            for game in games
            for model in (game["questioner_model"], game["answerer_model"])
        }
    )
    if not isinstance(model_names, list) or not all(
        isinstance(model, str) for model in model_names
    ):
        model_names = discovered_models
    else:
        model_names = list(dict.fromkeys([*model_names, *discovered_models]))

    return Experiment(
        name=path.stem,
        status=str(payload.get("status", "available")),
        models=tuple(model_names),
        games=games,
    )


def _filename_component(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._")
    return cleaned or "experiment"


def _pyplot():
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as error:
        raise RuntimeError(
            "Plotting requires matplotlib. Install it with "
            '`python -m pip install -e ".[plots]".'
        ) from error
    return plt


def _pairwise_win_rates(
    experiment: Experiment,
) -> tuple[list[list[float]], list[list[int]]]:
    rates: list[list[float]] = []
    counts: list[list[int]] = []
    for questioner in experiment.models:
        rate_row = []
        count_row = []
        for answerer in experiment.models:
            matching_games = [
                game
                for game in experiment.games
                if game["questioner_model"] == questioner
                and game["answerer_model"] == answerer
            ]
            count = len(matching_games)
            count_row.append(count)
            rate_row.append(
                sum(game["won"] for game in matching_games) / count
                if count
                else math.nan
            )
        rates.append(rate_row)
        counts.append(count_row)
    return rates, counts


def _plot_win_rate_heatmap(experiment: Experiment, destination: Path) -> None:
    plt = _pyplot()
    rates, counts = _pairwise_win_rates(experiment)
    side = max(6.5, len(experiment.models) * 1.65)
    fig, axis = plt.subplots(figsize=(side, max(5.5, len(experiment.models) * 1.25)))
    image = axis.imshow(rates, vmin=0, vmax=1, cmap="YlGnBu")

    labels = [textwrap.fill(model, width=20) for model in experiment.models]
    axis.set_xticks(range(len(labels)), labels=labels, rotation=35, ha="right")
    axis.set_yticks(range(len(labels)), labels=labels)
    axis.set_xlabel("Answerer model")
    axis.set_ylabel("Questioner model")
    axis.set_title("Pairwise Model Games: Questioner Win Rate")
    for row, rate_row in enumerate(rates):
        for column, rate in enumerate(rate_row):
            count = counts[row][column]
            annotation = f"{rate:.0%}\n(n={count})" if count else "no games"
            color = "white" if not math.isnan(rate) and rate >= 0.6 else "black"
            axis.text(column, row, annotation, ha="center", va="center", color=color)
    fig.colorbar(image, ax=axis, label="Questioner win rate")
    fig.tight_layout()
    fig.savefig(destination, dpi=160)
    plt.close(fig)


def _latency_samples(
    experiment: Experiment,
) -> tuple[dict[str, list[float]], dict[str, list[float]]]:
    questioner: dict[str, list[float]] = {model: [] for model in experiment.models}
    answerer: dict[str, list[float]] = {model: [] for model in experiment.models}
    for game in experiment.games:
        for turn in game["turns"]:
            q_latency = turn.get("response_latency_seconds")
            a_latency = turn.get("answer_latency_seconds")
            if isinstance(q_latency, (int, float)) and not isinstance(q_latency, bool):
                questioner[game["questioner_model"]].append(float(q_latency))
            if isinstance(a_latency, (int, float)) and not isinstance(a_latency, bool):
                answerer[game["answerer_model"]].append(float(a_latency))
    return questioner, answerer


def _plot_latency(experiment: Experiment, destination: Path) -> None:
    plt = _pyplot()
    questioner, answerer = _latency_samples(experiment)
    positions = list(range(len(experiment.models)))
    width = 0.38
    fig, axis = plt.subplots(figsize=(max(8, len(experiment.models) * 2.2), 5.5))
    q_medians = [
        statistics.median(questioner[model]) if questioner[model] else math.nan
        for model in experiment.models
    ]
    a_medians = [
        statistics.median(answerer[model]) if answerer[model] else math.nan
        for model in experiment.models
    ]
    axis.bar(
        [position - width / 2 for position in positions],
        q_medians,
        width,
        label="Question generation",
    )
    axis.bar(
        [position + width / 2 for position in positions],
        a_medians,
        width,
        label="Answer generation",
    )
    labels = [textwrap.fill(model, width=18) for model in experiment.models]
    axis.set_xticks(positions, labels=labels, rotation=25, ha="right")
    axis.set_ylabel("Median response latency (seconds)")
    axis.set_title("Response Latency by Role")
    axis.legend()
    axis.grid(axis="y", alpha=0.25)
    axis.text(
        0.99,
        0.99,
        "Answer latency includes retries when recorded.",
        transform=axis.transAxes,
        ha="right",
        va="top",
        fontsize=8,
    )
    fig.tight_layout()
    fig.savefig(destination, dpi=160)
    plt.close(fig)


def _role_memory_outcomes(
    experiment: Experiment,
) -> tuple[
    dict[str, tuple[float, int, int]],
    dict[str, tuple[float, int, int]],
]:
    questioner_data: dict[str, list[tuple[float, bool]]] = {
        model: [] for model in experiment.models
    }
    answerer_data: dict[str, list[tuple[float, bool]]] = {
        model: [] for model in experiment.models
    }
    for game in experiment.games:
        metrics = game.get("metrics", {})
        for role, memory_field, destination in (
            ("questioner", "questioner_loaded_bytes_peak", questioner_data),
            ("answerer", "answerer_loaded_bytes_peak", answerer_data),
        ):
            memory = metrics.get(memory_field) if isinstance(metrics, dict) else None
            if (
                not isinstance(memory, (int, float))
                or isinstance(memory, bool)
                or memory <= 0
            ):
                turn_values = [
                    turn.get(f"{role}_memory", {}).get("loaded_bytes")
                    for turn in game["turns"]
                    if isinstance(turn.get(f"{role}_memory"), dict)
                ]
                memory = max(
                    (
                        value
                        for value in turn_values
                        if isinstance(value, (int, float))
                        and not isinstance(value, bool)
                    ),
                    default=None,
                )
            if (
                not isinstance(memory, (int, float))
                or isinstance(memory, bool)
                or memory <= 0
            ):
                continue
            model = game[f"{role}_model"]
            role_outcome = game["won"] if role == "questioner" else not game["won"]
            destination.setdefault(model, []).append((float(memory), role_outcome))

    def summarize(
        values_by_model: dict[str, list[tuple[float, bool]]],
    ) -> dict[str, tuple[float, int, int]]:
        return {
            model: (
                statistics.median(memory for memory, _ in values),
                len(values),
                sum(outcome for _, outcome in values),
            )
            for model, values in values_by_model.items()
            if values
        }

    return summarize(questioner_data), summarize(answerer_data)


def _short_model_name(model: str) -> str:
    lowered = model.casefold()
    if "llama3.2" in lowered:
        return "Llama 3.2"
    if "apollo-astralis-4b" in lowered:
        return "Apollo 4B"
    if "thoxhuman-chat-8b" in lowered:
        return "Thox 8B"
    if "qwen3.5-abliterated" in lowered:
        return "Qwen Ablit. 4B"
    return textwrap.shorten(model, width=22, placeholder="...")


def _plot_parameters_vs_loaded_bytes(
    experiment: Experiment, destination: Path
) -> bool:
    model_data: dict[str, list[float]] = {model: [] for model in experiment.models}
    for game in experiment.games:
        metrics = game.get("metrics", {})
        for role in ("questioner", "answerer"):
            loaded_bytes = (
                metrics.get(f"{role}_loaded_bytes_peak")
                if isinstance(metrics, dict)
                else None
            )
            if (
                isinstance(loaded_bytes, (int, float))
                and not isinstance(loaded_bytes, bool)
                and loaded_bytes > 0
            ):
                model_data[game[f"{role}_model"]].append(float(loaded_bytes))

    points = []
    for model, values in model_data.items():
        parameter_count = PARAMETER_COUNTS_B.get(model.casefold())
        if parameter_count is not None and values:
            points.append((model, parameter_count, statistics.median(values)))
    if len(points) < 2:
        return False

    plt = _pyplot()
    fig, axis = plt.subplots(figsize=(8, 5.5))
    max_parameters = max(parameter_count for _, parameter_count, _ in points)
    max_memory_gb = max(loaded_bytes / 1e9 for _, _, loaded_bytes in points)
    for model, parameter_count, loaded_bytes in points:
        memory_gb = loaded_bytes / 1e9
        axis.scatter(parameter_count, memory_gb, s=70, zorder=2)
        axis.annotate(
            f"{_short_model_name(model)}\n{parameter_count:g}B params",
            (parameter_count, memory_gb),
            xytext=(-8, 7) if parameter_count == max_parameters else (7, 7),
            textcoords="offset points",
            ha="right" if parameter_count == max_parameters else "left",
            fontsize=9,
        )
    axis.set_xlabel("Model parameter count (billions)")
    axis.set_ylabel("Median peak loaded memory (GB, both roles)")
    axis.set_xlim(left=0, right=max_parameters + 0.8)
    axis.set_ylim(bottom=0, top=max_memory_gb + 0.8)
    axis.set_title("Model Parameters vs. Loaded Memory")
    axis.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(destination, dpi=160)
    plt.close(fig)
    return True


def _plot_memory_vs_win_rate(experiment: Experiment, destination: Path) -> bool:
    questioner, answerer = _role_memory_outcomes(experiment)
    if not questioner and not answerer:
        return False

    plt = _pyplot()
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
    panels = (
        (axes[0], questioner, "Questioner win rate"),
        (axes[1], answerer, "Answerer hold rate"),
    )
    offsets_by_panel = (
        ((8, 8), (8, 8), (-8, 28), (-8, 8)),
        ((8, -25), (8, 8), (-8, -25), (-8, 8)),
    )
    for panel_index, (axis, outcomes, title) in enumerate(panels):
        for model in experiment.models:
            summary = outcomes.get(model)
            if summary is None:
                continue
            memory_bytes, games_played, wins = summary
            rate = wins / games_played
            axis.scatter(memory_bytes / 1e9, rate, s=60, zorder=2)
            offset = offsets_by_panel[panel_index][
                experiment.models.index(model) % len(offsets_by_panel[panel_index])
            ]
            axis.annotate(
                f"{_short_model_name(model)}\n{wins}/{games_played}",
                (memory_bytes / 1e9, rate),
                xytext=offset,
                textcoords="offset points",
                ha="left" if offset[0] > 0 else "right",
                fontsize=8,
                bbox={"facecolor": "white", "alpha": 0.75, "edgecolor": "none"},
            )
        axis.set_title(title)
        axis.set_xlabel("Median peak loaded memory (GB)")
        axis.set_ylim(-0.05, 1.08)
        axis.set_xlim(left=0)
        axis.grid(alpha=0.25)
    axes[0].set_ylabel("Rate")
    fig.suptitle("Loaded Memory vs. Win Rate by Role")
    fig.text(
        0.5,
        0.01,
        "Each point is a model in that role; labels show successful games / games with memory data. "
        "Answerer hold rate means the questioner did not guess the word.",
        ha="center",
        fontsize=8,
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.92))
    fig.savefig(destination, dpi=160)
    plt.close(fig)
    return True


def _questioner_win_rates(experiment: Experiment) -> dict[str, float]:
    rates = {}
    for model in experiment.models:
        games = [
            game
            for game in experiment.games
            if game["questioner_model"] == model
        ]
        if games:
            rates[model] = sum(game["won"] for game in games) / len(games)
    return rates


def _plot_multi_experiment_comparison(
    experiments: list[Experiment], destination: Path
) -> None:
    plt = _pyplot()
    models = list(dict.fromkeys(model for item in experiments for model in item.models))
    positions = list(range(len(experiments)))
    width = 0.8 / max(len(models), 1)
    fig, axis = plt.subplots(figsize=(max(9, len(experiments) * 1.6), 5.5))

    for model_index, model in enumerate(models):
        values = []
        x_positions = []
        for experiment_index, experiment in enumerate(experiments):
            rate = _questioner_win_rates(experiment).get(model)
            if rate is not None:
                values.append(rate)
                x_positions.append(
                    experiment_index - 0.4 + width / 2 + model_index * width
                )
        if values:
            axis.bar(x_positions, values, width, label=textwrap.shorten(model, 28))

    axis.set_xticks(
        positions,
        labels=[
            textwrap.fill(
                f"{item.name}\n(n={len(item.games)}, {item.status})", width=22
            )
            for item in experiments
        ],
    )
    axis.set_ylim(0, 1)
    axis.set_ylabel("Questioner win rate")
    axis.set_title("Questioner win rates across input files")
    axis.legend(title="Questioner model", bbox_to_anchor=(1.02, 1), loc="upper left")
    axis.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(destination, dpi=160, bbox_inches="tight")
    plt.close(fig)


def create_plots(inputs: list[Path], output_dir: Path) -> list[Path]:
    experiments = [load_experiment(path) for path in inputs]
    output_dir.mkdir(parents=True, exist_ok=True)
    created = []
    for index, experiment in enumerate(experiments, start=1):
        prefix = f"{index:02d}_{_filename_component(experiment.name)}"
        heatmap_path = output_dir / f"{prefix}_win_rates.png"
        latency_path = output_dir / f"{prefix}_latency.png"
        _plot_win_rate_heatmap(experiment, heatmap_path)
        _plot_latency(experiment, latency_path)
        created.extend((heatmap_path, latency_path))
        memory_path = output_dir / f"{prefix}_memory_vs_win_rate.png"
        if _plot_memory_vs_win_rate(experiment, memory_path):
            created.append(memory_path)
        parameter_memory_path = output_dir / f"{prefix}_parameters_vs_loaded_memory.png"
        if _plot_parameters_vs_loaded_bytes(experiment, parameter_memory_path):
            created.append(parameter_memory_path)

    if len(experiments) > 1:
        comparison_path = output_dir / "questioner_win_rate_comparison.png"
        _plot_multi_experiment_comparison(experiments, comparison_path)
        created.append(comparison_path)
    return created


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Plot questioner win rates and response latency from one or more "
            "20 Questions result JSON files."
        )
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="One or more matrix, batch, or single-game result JSON files.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("plots"),
        help="Directory for PNG plots (default: plots).",
    )
    args = parser.parse_args(argv)
    try:
        created = create_plots(args.inputs, args.output_dir)
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))
    for path in created:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
