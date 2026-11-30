"""Command-line entry point for the first local prototype."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from .game import BatchResult, TwentyQuestionsGame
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
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    games = args.games
    if games is None:
        try:
            games = int(input("How many games should be played? ").strip())
        except ValueError as error:
            parser.error("game count must be a positive integer")
            raise AssertionError from error
    if games < 1:
        parser.error("game count must be a positive integer")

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
        models = {}
        for model_name in model_names:
            adapter = OllamaModel(
                model=model_name,
                name=model_name,
                keep_alive=args.keep_alive,
            )
            validate_model = getattr(adapter, "validate_model", None)
            if callable(validate_model):
                validate_model()
            models[model_name] = adapter

        word_sequence = [
            args.secret_word or rng.choice(STARTER_WORDS)["word"]
            for _ in range(games)
        ]
        pairs = []
        total_pairs = len(model_names) ** 2
        pair_number = 0
        for questioner_name in model_names:
            for answerer_name in model_names:
                pair_number += 1
                results = []
                print(
                    f"Starting pair {pair_number}/{total_pairs} "
                    f"({questioner_name} -> {answerer_name})"
                )
                for game_number, secret_word in enumerate(word_sequence, start=1):
                    result = TwentyQuestionsGame().play(
                        secret_word,
                        models[questioner_name],
                        models[answerer_name],
                    )
                    results.append(result)
                    outcome = "won" if result.won else "lost"
                    print(
                        f"Completed pair {pair_number}/{total_pairs} "
                        f"({questioner_name} -> {answerer_name}), "
                        f"game {game_number}/{games}: {outcome} "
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
        batch = {
            "experiment": "ordered_model_pairings",
            "models": model_names,
            "games_per_pair": games,
            "random_seed": args.seed,
            "secret_word": args.secret_word,
            "pairs_requested": total_pairs,
            "pairs_completed": len(pairs),
            "pairs": pairs,
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(batch, indent=2), encoding="utf-8")
        print(
            f"Saved {games} games for each of {len(pairs)} ordered pairs "
            f"({games * len(pairs)} games total) to {output}"
        )
        return

    questioner_name = args.questioner_model or args.model
    answerer_name = args.answerer_model or args.model
    questioner = OllamaModel(
        model=questioner_name,
        name=questioner_name,
        keep_alive=args.keep_alive,
    )
    answerer = OllamaModel(
        model=answerer_name,
        name=answerer_name,
        keep_alive=args.keep_alive,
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
