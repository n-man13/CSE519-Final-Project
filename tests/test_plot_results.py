import json

from scripts.plot_results import create_plots, load_experiment


def _game(questioner, answerer, won=True):
    return {
        "questioner_model": questioner,
        "answerer_model": answerer,
        "won": won,
        "turns": [
            {
                "response_latency_seconds": 1.25,
                "answer_latency_seconds": 0.5,
            }
        ],
    }


def test_loads_batch_and_pairwise_checkpoint_with_active_games(tmp_path):
    batch = tmp_path / "batch.json"
    batch.write_text(
        json.dumps({"games": [_game("model-a", "model-b")]}),
        encoding="utf-8",
    )
    loaded_batch = load_experiment(batch)
    assert len(loaded_batch.games) == 1
    assert loaded_batch.models == ("model-a", "model-b")

    checkpoint = tmp_path / "checkpoint.json"
    checkpoint.write_text(
        json.dumps(
            {
                "status": "running",
                "models": ["model-a", "model-b"],
                "pairs": [
                    {"games": [_game("model-a", "model-a", won=False)]}
                ],
                "in_progress_pair": {
                    "games": [_game("model-a", "model-b")]
                },
            }
        ),
        encoding="utf-8",
    )
    loaded_checkpoint = load_experiment(checkpoint)
    assert loaded_checkpoint.status == "running"
    assert len(loaded_checkpoint.games) == 2


def test_creates_per_file_and_cross_file_plots(tmp_path):
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    first.write_text(
        json.dumps({"games": [_game("model-a", "model-b")]}),
        encoding="utf-8",
    )
    second.write_text(
        json.dumps({"games": [_game("model-b", "model-a", won=False)]}),
        encoding="utf-8",
    )

    output_dir = tmp_path / "plots"
    created = create_plots([first, second], output_dir)

    assert len(created) == 5
    assert all(path.is_file() and path.stat().st_size > 0 for path in created)
    assert (output_dir / "questioner_win_rate_comparison.png").is_file()
