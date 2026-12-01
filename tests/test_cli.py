import json

import pytest

from twenty_questions import cli


class FakeModel:
    name = "fake"

    def complete(self, prompt: str) -> str:
        if "Answer this question with only" in prompt:
            return "yes"
        if "final guess" in prompt:
            return "GUESS: penguin"
        return "QUESTION: Is it an animal?"


def test_cli_runs_requested_number_of_games_with_random_words(
    monkeypatch, tmp_path, capsys
):
    monkeypatch.setattr(
        cli,
        "OllamaModel",
        lambda model, name, keep_alive="5m", request_timeout_seconds=600, max_response_tokens=128, disable_thinking=False: FakeModel(),
    )
    output = tmp_path / "games.json"

    monkeypatch.setattr(
        "sys.argv",
        ["twenty_questions.cli", "--games", "3", "--output", str(output)],
    )
    cli.main()

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["games_requested"] == 3
    assert payload["games_played"] == 3
    assert len(payload["games"]) == 3
    assert 0.0 <= payload["aggregate_metrics"]["win_rate"] <= 1.0
    assert capsys.readouterr().out.count("Completed game") == 3


def test_cli_prompts_when_game_count_is_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(
        cli,
        "OllamaModel",
        lambda model, name, keep_alive="5m", request_timeout_seconds=600, max_response_tokens=128, disable_thinking=False: FakeModel(),
    )
    monkeypatch.setattr("builtins.input", lambda prompt: "1")
    output = tmp_path / "games.json"
    monkeypatch.setattr(
        "sys.argv",
        ["twenty_questions.cli", "--secret-word", "penguin", "--output", str(output)],
    )

    cli.main()

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["games_requested"] == 1
    assert payload["games"][0]["secret_word"] == "penguin"


@pytest.mark.parametrize("games", ["0", "-1"])
def test_cli_rejects_non_positive_game_count(monkeypatch, games):
    monkeypatch.setattr("sys.argv", ["twenty_questions.cli", "--games", games])

    with pytest.raises(SystemExit):
        cli.main()


def test_cli_uses_separate_questioner_and_answerer_models(monkeypatch, tmp_path):
    created = []

    class SeparateFakeModel:
        def __init__(
            self,
            model,
            name,
            keep_alive="5m",
            request_timeout_seconds=600,
            max_response_tokens=128,
            disable_thinking=False,
        ):
            self.model = model
            self.name = name
            self.keep_alive = keep_alive
            self.request_timeout_seconds = request_timeout_seconds
            self.max_response_tokens = max_response_tokens
            self.disable_thinking = disable_thinking
            created.append(self)

        def complete(self, prompt):
            if "Answer this question with only" in prompt:
                return "no"
            return "GUESS: penguin"

    monkeypatch.setattr(cli, "OllamaModel", SeparateFakeModel)
    output = tmp_path / "separate.json"
    monkeypatch.setattr(
        "sys.argv",
        [
            "twenty_questions.cli",
            "--questioner-model",
            "llama3.2",
            "--answerer-model",
            "qwen2.5:7b",
            "--keep-alive",
            "10m",
            "--max-response-tokens",
            "64",
            "--disable-thinking",
            "--secret-word",
            "penguin",
            "--games",
            "1",
            "--output",
            str(output),
        ],
    )

    cli.main()

    assert [
        (
            model.model,
            model.keep_alive,
            model.request_timeout_seconds,
            model.max_response_tokens,
            model.disable_thinking,
        )
        for model in created
    ] == [
        ("llama3.2", "10m", 600, 64, True),
        ("qwen2.5:7b", "10m", 600, 64, True),
    ]
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["games"][0]["questioner_model"] == "llama3.2"
    assert payload["games"][0]["answerer_model"] == "qwen2.5:7b"


def test_cli_runs_seeded_games_for_every_ordered_model_pair(
    monkeypatch, tmp_path
):
    class PairingFakeModel:
        def __init__(
            self,
            model,
            name,
            keep_alive="5m",
            request_timeout_seconds=600,
            max_response_tokens=128,
            disable_thinking=False,
        ):
            self.name = name

        def complete(self, prompt):
            if "Answer this question with only" in prompt:
                return "yes"
            if "final guess" in prompt:
                return "GUESS: penguin"
            return "QUESTION: Is it an animal?"

    monkeypatch.setattr(cli, "OllamaModel", PairingFakeModel)
    output = tmp_path / "pairings.json"
    monkeypatch.setattr(
        "sys.argv",
        [
            "twenty_questions.cli",
            "--models",
            "model-a",
            "model-b",
            "--games",
            "2",
            "--secret-word",
            "penguin",
            "--seed",
            "519",
            "--output",
            str(output),
        ],
    )

    cli.main()

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["pairs_requested"] == 4
    assert payload["pairs_completed"] == 4
    assert payload["games_per_pair"] == 2
    assert [
        (pair["questioner_model"], pair["answerer_model"])
        for pair in payload["pairs"]
    ] == [
        ("model-a", "model-a"),
        ("model-a", "model-b"),
        ("model-b", "model-a"),
        ("model-b", "model-b"),
    ]
    assert all(pair["games_played"] == 2 for pair in payload["pairs"])
    word_sequences = [
        [game["secret_word"] for game in pair["games"]]
        for pair in payload["pairs"]
    ]
    assert all(sequence == word_sequences[0] for sequence in word_sequences)
    assert payload["status"] == "completed"
    assert payload["games_completed"] == 8
    assert payload["max_response_tokens"] == 128
    assert payload["disable_thinking"] is False


def test_cli_resumes_from_last_game_checkpoint(monkeypatch, tmp_path):
    class FailingModel:
        def __init__(
            self,
            model,
            name,
            keep_alive="5m",
            request_timeout_seconds=600,
            max_response_tokens=128,
            disable_thinking=False,
        ):
            self.name = name
            self.calls = 0

        def complete(self, prompt):
            self.calls += 1
            if self.name == "model-a" and self.calls == 2:
                raise RuntimeError("inference interrupted")
            return "GUESS: penguin"

    output = tmp_path / "pairings.json"
    failing_models = []

    def failing_factory(
        model,
        name,
        keep_alive="5m",
        request_timeout_seconds=600,
        max_response_tokens=128,
        disable_thinking=False,
    ):
        instance = FailingModel(model, name, keep_alive)
        failing_models.append(instance)
        return instance

    monkeypatch.setattr(cli, "OllamaModel", failing_factory)
    monkeypatch.setattr(
        "sys.argv",
        [
            "twenty_questions.cli",
            "--models",
            "model-a",
            "model-b",
            "--games",
            "2",
            "--secret-word",
            "penguin",
            "--seed",
            "519",
            "--output",
            str(output),
        ],
    )
    with pytest.raises(RuntimeError, match="inference interrupted"):
        cli.main()

    partial = json.loads(output.read_text(encoding="utf-8"))
    assert partial["status"] == "running"
    assert partial["games_completed"] == 1
    assert partial["in_progress_pair"]["games_played"] == 1

    successful_models = []

    class SuccessfulModel:
        def __init__(
            self,
            model,
            name,
            keep_alive="5m",
            request_timeout_seconds=600,
            max_response_tokens=128,
            disable_thinking=False,
        ):
            self.name = name
            self.calls = 0
            successful_models.append(self)

        def complete(self, prompt):
            self.calls += 1
            return "GUESS: penguin"

    monkeypatch.setattr(cli, "OllamaModel", SuccessfulModel)
    monkeypatch.setattr(
        "sys.argv",
        [
            "twenty_questions.cli",
            "--models",
            "model-a",
            "model-b",
            "--games",
            "2",
            "--secret-word",
            "penguin",
            "--seed",
            "519",
            "--output",
            str(output),
            "--resume",
        ],
    )
    cli.main()

    completed = json.loads(output.read_text(encoding="utf-8"))
    assert completed["status"] == "completed"
    assert completed["pairs_completed"] == 4
    assert completed["games_completed"] == 8
    assert all(pair["games_played"] == 2 for pair in completed["pairs"])
    assert sum(model.calls for model in successful_models) == 7
