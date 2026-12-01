import json
from urllib.error import HTTPError

from twenty_questions import models


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


def test_ollama_memory_usage_matches_running_model(monkeypatch):
    payload = {
        "models": [
            {
                "name": "llama3.2:latest",
                "size": 1000,
                "size_vram": 700,
            },
            {
                "name": "qwen2.5:7b",
                "size": 2000,
                "size_vram": 1500,
            },
        ]
    }
    monkeypatch.setattr(
        models.request,
        "urlopen",
        lambda http_request, timeout: FakeResponse(payload),
    )

    llama = models.OllamaModel(model="llama3.2")
    qwen = models.OllamaModel(model="qwen2.5:7b")

    assert llama.memory_usage() == {
        "loaded_bytes": 1000,
        "ram_bytes": 300,
        "vram_bytes": 700,
    }
    assert qwen.memory_usage() == {
        "loaded_bytes": 2000,
        "ram_bytes": 500,
        "vram_bytes": 1500,
    }


def test_ollama_memory_usage_reports_unloaded_model(monkeypatch):
    monkeypatch.setattr(
        models.request,
        "urlopen",
        lambda http_request, timeout: FakeResponse({"models": []}),
    )

    usage = models.OllamaModel(model="llama3.2").memory_usage()

    assert usage == {
        "loaded_bytes": 0,
        "ram_bytes": 0,
        "vram_bytes": 0,
    }


def test_ollama_memory_usage_handles_missing_endpoint(monkeypatch):
    def unavailable(http_request, timeout):
        raise OSError("Ollama unavailable")

    monkeypatch.setattr(models.request, "urlopen", unavailable)

    usage = models.OllamaModel(model="llama3.2").memory_usage()

    assert usage == {
        "loaded_bytes": None,
        "ram_bytes": None,
        "vram_bytes": None,
    }


def test_ollama_validate_model_accepts_short_name(monkeypatch):
    monkeypatch.setattr(
        models.request,
        "urlopen",
        lambda http_request, timeout: FakeResponse(
            {"models": [{"name": "llama3.2:latest"}]}
        ),
    )

    models.OllamaModel(model="llama3.2").validate_model()


def test_ollama_validate_model_lists_installed_models(monkeypatch):
    monkeypatch.setattr(
        models.request,
        "urlopen",
        lambda http_request, timeout: FakeResponse(
            {"models": [{"name": "llama3.2:latest"}]}
        ),
    )

    try:
        models.OllamaModel(model="qwen2.5:7b").validate_model()
    except RuntimeError as error:
        assert "qwen2.5:7b" in str(error)
        assert "llama3.2:latest" in str(error)
        assert "ollama pull qwen2.5:7b" in str(error)
    else:
        raise AssertionError("Missing model should raise a clear RuntimeError")


def test_ollama_complete_explains_missing_model(monkeypatch):
    def missing(http_request, timeout):
        raise HTTPError(
            http_request.full_url,
            404,
            "Not Found",
            hdrs=None,
            fp=None,
        )

    monkeypatch.setattr(models.request, "urlopen", missing)

    try:
        models.OllamaModel(model="qwen2.5:7b").complete("hello")
    except RuntimeError as error:
        assert "qwen2.5:7b" in str(error)
        assert "ollama pull qwen2.5:7b" in str(error)
    else:
        raise AssertionError("404 response should explain that the model is missing")


def test_ollama_complete_uses_configured_request_timeout(monkeypatch):
    observed = {}

    def complete(http_request, timeout):
        observed["timeout"] = timeout
        observed["payload"] = json.loads(http_request.data.decode("utf-8"))
        return FakeResponse({"response": "yes"})

    monkeypatch.setattr(models.request, "urlopen", complete)

    result = models.OllamaModel(
        model="llama3.2",
        request_timeout_seconds=37,
        max_response_tokens=64,
        disable_thinking=True,
    ).complete("hello")

    assert result == "yes"
    assert observed["timeout"] == 37
    assert observed["payload"]["options"]["num_predict"] == 64
    assert observed["payload"]["think"] is False
