"""Model interfaces and a local Ollama adapter."""

from __future__ import annotations

import json
import shutil
import sys
import subprocess
import time
from dataclasses import dataclass
from http.client import RemoteDisconnected
from typing import Protocol
from urllib import request
from urllib.error import HTTPError, URLError


def process_memory_bytes() -> int | None:
    """Return this process's resident memory when the host exposes it."""
    if sys.platform == "win32":
        import ctypes

        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("page_fault_count", ctypes.c_ulong),
                ("peak_working_set_size", ctypes.c_size_t),
                ("working_set_size", ctypes.c_size_t),
            ]

        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        if ctypes.windll.psapi.GetProcessMemoryInfo(
            ctypes.windll.kernel32.GetCurrentProcess(),
            ctypes.byref(counters),
            counters.cb,
        ):
            return int(counters.working_set_size)
        return None
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(usage * (1024 if sys.platform == "darwin" else 1))
    except (ImportError, AttributeError):
        return None


def gpu_memory_bytes() -> int | None:
    """Return total memory used by visible GPUs when nvidia-smi is available."""
    executable = shutil.which("nvidia-smi")
    if executable is None:
        return None
    try:
        completed = subprocess.run(
            [
                executable,
                "--query-gpu=memory.used",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            check=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    values = []
    for line in completed.stdout.splitlines():
        try:
            values.append(int(line.strip()) * 1024 * 1024)
        except ValueError:
            continue
    return sum(values) if values else None


class ModelAdapter(Protocol):
    """Interface required by the game engine."""

    name: str

    def complete(self, prompt: str) -> str:
        """Return a model response for a prompt."""


@dataclass
class OllamaModel:
    """Small standard-library adapter for a model served by Ollama."""

    model: str
    endpoint: str = "http://localhost:11434/api/generate"
    name: str = "ollama"
    keep_alive: str | int = "5m"
    request_timeout_seconds: int = 600
    max_response_tokens: int = 128
    disable_thinking: bool = False
    retry_attempts: int = 3
    retry_backoff_seconds: float = 2.0

    def complete(self, prompt: str) -> str:
        request_payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": self.keep_alive,
            "options": {"num_predict": self.max_response_tokens},
        }
        if self.disable_thinking:
            request_payload["think"] = False
        payload = json.dumps(request_payload).encode("utf-8")
        result = None
        for attempt in range(self.retry_attempts + 1):
            http_request = request.Request(
                self.endpoint,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with request.urlopen(
                    http_request, timeout=self.request_timeout_seconds
                ) as response:
                    body = json.loads(response.read().decode("utf-8"))
                result = body.get("response")
                if isinstance(result, str) and result.strip():
                    break
                detail = "Ollama returned no usable text response"
                last_error = RuntimeError(detail)
                if not self.disable_thinking:
                    request_payload["think"] = False
                    payload = json.dumps(request_payload).encode("utf-8")
            except HTTPError as error:
                if error.code == 404:
                    raise RuntimeError(
                        f"Ollama model {self.model!r} was not found. "
                        f"Install it with 'ollama pull {self.model}'."
                    ) from error
                retryable = error.code == 429 or 500 <= error.code < 600
                detail = f"HTTP {error.code}: {error.reason}"
                if not retryable:
                    raise RuntimeError(
                        f"Could not query Ollama at {self.endpoint}: {detail}"
                    ) from error
                last_error = error
            except (
                URLError,
                TimeoutError,
                RemoteDisconnected,
                ConnectionError,
                OSError,
            ) as error:
                detail = str(error)
                last_error = error
            except (json.JSONDecodeError, UnicodeDecodeError) as error:
                raise RuntimeError(
                    f"Ollama at {self.endpoint} returned invalid JSON: {error}"
                ) from error

            if attempt == self.retry_attempts:
                raise RuntimeError(
                    f"Could not query Ollama at {self.endpoint} after "
                    f"{attempt + 1} attempt(s): {detail}. Check that Ollama is "
                    "running and reachable from this machine."
                ) from last_error
            time.sleep(self.retry_backoff_seconds * (attempt + 1))

        if not isinstance(result, str) or not result.strip():
            raise RuntimeError(
                f"Could not query Ollama at {self.endpoint} after "
                f"{self.retry_attempts + 1} attempt(s): {detail}."
            ) from last_error
        return result.strip()

    def validate_model(self) -> None:
        """Raise a clear error before a run if this model is not installed."""
        base_endpoint = self.endpoint.rsplit("/api/", 1)[0]
        tags_endpoint = f"{base_endpoint}/api/tags"
        http_request = request.Request(tags_endpoint, method="GET")
        try:
            with request.urlopen(http_request, timeout=10) as response:
                body = json.loads(response.read().decode("utf-8"))
        except Exception as error:
            raise RuntimeError(
                f"Could not check installed Ollama models at {tags_endpoint}: "
                f"{error}"
            ) from error

        models = body.get("models")
        if not isinstance(models, list):
            raise RuntimeError(
                f"Ollama returned an invalid model list from {tags_endpoint}."
            )

        requested = self.model.casefold()
        requested_base = requested.split(":", 1)[0]
        available = []
        for model in models:
            if not isinstance(model, dict):
                continue
            name = model.get("name")
            if isinstance(name, str):
                available.append(name)

        for name in available:
            normalized = name.casefold()
            if (
                normalized == requested
                or normalized.split(":", 1)[0] == requested
                or normalized.split(":", 1)[0] == requested_base
            ):
                return

        available_text = ", ".join(available) if available else "(none)"
        raise RuntimeError(
            f"Ollama model {self.model!r} is not installed. "
            f"Available models: {available_text}. "
            f"Install it with 'ollama pull {self.model}'."
        )

    def memory_usage(self) -> dict[str, int | None]:
        """Return loaded Ollama memory attributed to this model."""
        base_endpoint = self.endpoint.rsplit("/api/", 1)[0]
        ps_endpoint = f"{base_endpoint}/api/ps"
        http_request = request.Request(ps_endpoint, method="GET")
        try:
            with request.urlopen(http_request, timeout=10) as response:
                body = json.loads(response.read().decode("utf-8"))
        except Exception:
            return {
                "loaded_bytes": None,
                "ram_bytes": None,
                "vram_bytes": None,
            }

        models = body.get("models")
        if not isinstance(models, list):
            return {
                "loaded_bytes": None,
                "ram_bytes": None,
                "vram_bytes": None,
            }

        requested_names = {
            self.model.casefold(),
            self.model.split(":", 1)[0].casefold(),
        }
        for model in models:
            if not isinstance(model, dict):
                continue
            running_name = model.get("name")
            if not isinstance(running_name, str):
                continue
            running_names = {
                running_name.casefold(),
                running_name.split(":", 1)[0].casefold(),
            }
            if requested_names.isdisjoint(running_names):
                continue

            loaded = model.get("size")
            vram = model.get("size_vram")
            loaded_bytes = loaded if isinstance(loaded, int) else None
            vram_bytes = vram if isinstance(vram, int) else None
            ram_bytes = (
                loaded_bytes - vram_bytes
                if loaded_bytes is not None and vram_bytes is not None
                else None
            )
            return {
                "loaded_bytes": loaded_bytes,
                "ram_bytes": ram_bytes,
                "vram_bytes": vram_bytes,
            }

        return {
            "loaded_bytes": 0,
            "ram_bytes": 0,
            "vram_bytes": 0,
        }
