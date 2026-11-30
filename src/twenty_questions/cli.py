"""Command-line entry point for the first local prototype."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

from .game import BatchResult, GameResult, Turn, TwentyQuestionsGame
from .models import OllamaModel
from .words import STARTER_WORDS


def _aggregate_metrics(results: list) -> dict[str, float | int | None]:
    won_games = sum(result.won for result in results)
    numeric_metrics = {
        key: [
            result.metrics[key]
            for result in results
            if isinstance(result.metrics.get(key), (int, float))
        ]
        for key in results[0].metrics
    }
    aggregate: dict[str, float | int | None] = {
        "win_rate": won_games / len(results),
        "games_won": won_games,
        "average_questions_used": sum(
            result.questions_used for result in results
        )
        / len(results),
    }
    for key, values in numeric_metrics.items():
        if key in {"questions_used", "answer_yes_count", "answer_no_count"}:
            aggregate[key] = sum(values)
        elif values:
            aggregate[f"average_{key}"] = sum(values) / len(values)
        else:
            aggregate[f"average_{key}"] = None
    return aggregate


def _restore_game(game: dict[str, Any]) -> GameResult:
    return GameResult(
        secret_word=game["secret_word"],
        questioner_model=game["questioner_model"],
        answerer_model=game["answerer_model"],
        won=game["won"],
        questions_used=game["questions_used"],
        turns=tuple(Turn(**turn) for turn in game["turns"]),
        metrics=game["metrics"],
    )


def _write_matrix_checkpoint(
    output: Path,
    model_names: list[str],
    games_per_pair: int,
    random_seed: int | None,
    secret_word: str | None,
    word_sequence: list[str],
    pairs: list[dict[str, Any]],
    in_progress_pair: dict[str, Any] | None,
    status: str,
) -> None:
    total_pairs = len(model_names) ** 2
    games_completed = sum(pair["games_played"] for pair in pairs)
    if in_progress_pair is not None:
        games_completed += in_progress_pair["games_played"]
    payload = {
        "experiment": "ordered_model_pairings",
        "status": status,
        "models": model_names,
        "games_per_pair": games_per_pair,
        "random_seed": random_seed,
        "secret_word": secret_word,
        "word_sequence": word_sequence,
        "pairs_requested": total_pairs,
        "pairs_completed": len(pairs),
        "games_requested": total_pairs * games_per_pair,
        "games_completed": games_completed,
        "pairs": pairs,
        "in_progress_pair": in_progress_pair,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_output = output.with_name(f"{output.name}.tmp")
    temporary_output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temporary_output.replace(output)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local 20 Questions games.")
    parser.add_argument("--model", default="llama3.2", help="Ollama model name.")
    parser.add_argument(
        "--models",
        nargs="+",
        help=(
            "Run every ordered questioner/answerer pairing from these models, "
            "including self-play. --games applies to each pairing."
        ),
    )
    parser.add_argument(
        "--questioner-model",
        help="Ollama model used to ask questions. Defaults to --model.",
    )
    parser.add_argument(
        "--answerer-model",
        help="Ollama model used to answer questions. Defaults to --model.",
    )
    parser.add_argument(
        "--keep-alive",
        default="5m",
        help="Ollama keep-alive duration for loaded models (default: 5m).",
    )
    parser.add_argument(
        "--request-timeout",
        type=int,
        default=600,
        help="Maximum wait for each Ollama inference in seconds (default: 600).",
    )
    parser.add_argument(
        "--games",
        type=int,
        help="Number of games to play. If omitted, prompt in the terminal.",
    )
    parser.add_argument(
        "--secret-word",
        help="Use this word for every game instead of random starter words.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        help="Seed word selection; in matrix mode, each pair uses the same word sequence.",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume an incomplete --models experiment from its checkpoint.",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if args.resume and (not args.models or not args.output or args.games is None):
        parser.error("--resume requires --models, --games, and an explicit --output")
    games = args.games
    if games is None:
        try:
            games = int(input("How many games should be played? ").strip())
        except ValueError as error:
            parser.error("game count must be a positive integer")
            raise AssertionError from error
    if games < 1:
        parser.error("game count must be a positive integer")
    if args.request_timeout < 1:
        parser.error("request timeout must be a positive number of seconds")

    if args.models and (args.questioner_model or args.answerer_model):
        parser.error("--models cannot be combined with role-specific model options")

    output = args.output or Path(
        "results/model-pairings.json" if args.models else "results/games.json"
    )
    rng = random.Random(args.seed)

    if args.models:
        if len(set(args.models)) != len(args.models):
            parser.error("--models must not contain duplicate model names")
        model_names = args.models
        total_pairs = len(model_names) ** 2
        pairings = [
            (questioner_name, answerer_name)
            for questioner_name in model_names
            for answerer_name in model_names
        ]
        models = {}
        for model_name in model_names:
            adapter = OllamaModel(
                model=model_name,
                name=model_name,
                keep_alive=args.keep_alive,
                request_timeout_seconds=args.request_timeout,
            )
            validate_model = getattr(adapter, "validate_model", None)
            if callable(validate_model):
                validate_model()
            models[model_name] = adapter

        if args.resume:
            try:
                checkpoint = json.loads(output.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                raise ValueError(
                    f"Cannot resume: checkpoint {output} is unavailable or invalid."
                ) from error
            if checkpoint.get("status") != "running":
                raise ValueError("Cannot resume: checkpoint is not marked running.")
            for key, expected in (
                ("experiment", "ordered_model_pairings"),
                ("models", model_names),
                ("games_per_pair", games),
                ("random_seed", args.seed),
                ("secret_word", args.secret_word),
            ):
                if checkpoint.get(key) != expected:
                    raise ValueError(
                        f"Cannot resume: checkpoint {key} does not match this run."
                    )
            word_sequence = checkpoint.get("word_sequence")
            pairs = checkpoint.get("pairs")
            in_progress_pair = checkpoint.get("in_progress_pair")
            if (
                not isinstance(word_sequence, list)
                or len(word_sequence) != games
                or not all(isinstance(word, str) for word in word_sequence)
                or not isinstance(pairs, list)
                or len(pairs) > total_pairs
            ):
                raise ValueError("Cannot resume: checkpoint data is malformed.")
            for index, pair in enumerate(pairs):
                if (
                    index >= total_pairs
                    or (pair.get("questioner_model"), pair.get("answerer_model"))
                    != pairings[index]
                    or pair.get("games_played") != games
                    or len(pair.get("games", [])) != games
                ):
                    raise ValueError(
                        "Cannot resume: completed pair data is inconsistent."
                    )
            if in_progress_pair is not None:
                if (
                    not isinstance(in_progress_pair, dict)
                    or len(pairs) >= total_pairs
                    or (
                        in_progress_pair.get("questioner_model"),
                        in_progress_pair.get("answerer_model"),
                    )
                    != pairings[len(pairs)]
                    or not isinstance(in_progress_pair.get("games"), list)
                    or len(in_progress_pair["games"]) > games
                ):
                    raise ValueError(
                        "Cannot resume: in-progress pair data is inconsistent."
                    )
        else:
            word_sequence = [
                args.secret_word or rng.choice(STARTER_WORDS)["word"]
                for _ in range(games)
            ]
            pairs = []
            in_progress_pair = None
            _write_matrix_checkpoint(
                output,
                model_names,
                games,
                args.seed,
                args.secret_word,
                word_sequence,
                pairs,
                in_progress_pair,
                "running",
            )

        if len(pairs) == total_pairs and in_progress_pair is None:
            _write_matrix_checkpoint(
                output,
                model_names,
                games,
                args.seed,
                args.secret_word,
                word_sequence,
                pairs,
                None,
                "completed",
            )
            print(f"Experiment checkpoint already contains all {total_pairs} pairs.")
            return

        for pair_index in range(len(pairs), total_pairs):
            questioner_name, answerer_name = pairings[pair_index]
            print(
                f"Starting pair {pair_index + 1}/{total_pairs} "
                f"({questioner_name} -> {answerer_name})"
            )
            if in_progress_pair is None:
                in_progress_pair = {
                    "questioner_model": questioner_name,
                    "answerer_model": answerer_name,
                    "games_requested": games,
                    "games_played": 0,
                    "games": [],
                    "aggregate_metrics": None,
                }
                _write_matrix_checkpoint(
                    output,
                    model_names,
                    games,
                    args.seed,
                    args.secret_word,
                    word_sequence,
                    pairs,
                    in_progress_pair,
                    "running",
                )
            results = [
                _restore_game(game) for game in in_progress_pair["games"]
            ]
            for game_index in range(len(results), games):
                result = TwentyQuestionsGame().play(
                    word_sequence[game_index],
                    models[questioner_name],
                    models[answerer_name],
                )
                results.append(result)
                in_progress_pair = {
                    "questioner_model": questioner_name,
                    "answerer_model": answerer_name,
                    "games_requested": games,
                    "games_played": len(results),
                    "games": [game.to_dict() for game in results],
                    "aggregate_metrics": _aggregate_metrics(results),
                }
                _write_matrix_checkpoint(
                    output,
                    model_names,
                    games,
                    args.seed,
                    args.secret_word,
                    word_sequence,
                    pairs,
                    in_progress_pair,
                    "running",
                )
                outcome = "won" if result.won else "lost"
                print(
                    f"Completed pair {pair_index + 1}/{total_pairs} "
                    f"({questioner_name} -> {answerer_name}), "
                    f"game {game_index + 1}/{games}: {outcome} "
                    f"({result.questions_used} questions)"
                )
            pairs.append(
                {
                    "questioner_model": questioner_name,
                    "answerer_model": answerer_name,
                    "games_requested": games,
                    "games_played": len(results),
                    "games": [result.to_dict() for result in results],
                    "aggregate_metrics": _aggregate_metrics(results),
                }
            )
            in_progress_pair = None
            _write_matrix_checkpoint(
                output,
                model_names,
                games,
                args.seed,
                args.secret_word,
                word_sequence,
                pairs,
                in_progress_pair,
                "running",
            )

        _write_matrix_checkpoint(
            output,
            model_names,
            games,
            args.seed,
            args.secret_word,
            word_sequence,
            pairs,
            None,
            "completed",
        )
        print(
            f"Saved {games} games for each of {total_pairs} ordered pairs "
            f"({games * len(pairs)} games total) to {output}"
        )
        return

    questioner_name = args.questioner_model or args.model
    answerer_name = args.answerer_model or args.model
    questioner = OllamaModel(
        model=questioner_name,
        name=questioner_name,
        keep_alive=args.keep_alive,
        request_timeout_seconds=args.request_timeout,
    )
    answerer = OllamaModel(
        model=answerer_name,
        name=answerer_name,
        keep_alive=args.keep_alive,
        request_timeout_seconds=args.request_timeout,
    )
    for adapter in (questioner, answerer):
        validate_model = getattr(adapter, "validate_model", None)
        if callable(validate_model):
            validate_model()
    results = []
    for game_number in range(1, games + 1):
        secret_word = args.secret_word or rng.choice(STARTER_WORDS)["word"]
        result = TwentyQuestionsGame().play(secret_word, questioner, answerer)
        results.append(result)
        outcome = "won" if result.won else "lost"
        print(
            f"Completed game {game_number}/{games}: {outcome} "
            f"({result.questions_used} questions)"
        )
    batch = BatchResult(
        games_requested=games,
        games=tuple(results),
        aggregate_metrics=_aggregate_metrics(results),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(batch.to_dict(), indent=2), encoding="utf-8")
    print(f"Saved {games} games to {output}")


if __name__ == "__main__":
    main()
