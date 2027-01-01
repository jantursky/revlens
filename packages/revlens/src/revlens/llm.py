"""Provider-neutral model interface, a local Ollama client and record/replay."""

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

import httpx

NANOSECONDS = 1_000_000_000
REQUEST_TIMEOUT_SECONDS = 300.0
CONTEXT_TOKENS = 8192


class ModelError(RuntimeError):
    """The model could not produce a completion."""


class RecordingMissing(ModelError):
    """Replay mode was asked for a prompt that was never recorded."""


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int
    output_tokens: int
    seconds: float


class Model(Protocol):
    name: str

    def complete(self, prompt: str) -> Completion: ...


class OllamaModel:
    def __init__(self, name: str, client: httpx.Client | None = None) -> None:
        self.name = name
        self._client = client or httpx.Client(
            base_url="http://127.0.0.1:11434", timeout=REQUEST_TIMEOUT_SECONDS
        )

    def complete(self, prompt: str) -> Completion:
        payload = {
            "model": self.name,
            "prompt": prompt,
            "stream": False,
            "think": False,
            "format": "json",
            # The model ships with a presence penalty, which punishes copying values from the excerpts.
            "options": {"temperature": 0, "seed": 0, "num_ctx": CONTEXT_TOKENS, "presence_penalty": 0},
        }
        try:
            response = self._client.post("/api/generate", json=payload)
            response.raise_for_status()
            body = response.json()
            return Completion(
                text=str(body["response"]),
                input_tokens=int(body["prompt_eval_count"]),
                output_tokens=int(body["eval_count"]),
                seconds=int(body["total_duration"]) / NANOSECONDS,
            )
        except (httpx.HTTPError, KeyError, ValueError) as error:
            raise ModelError(f"Ollama request for {self.name} failed: {error}") from error


class RecordedModel:
    """Replays stored completions. With `live`, records the prompts it has not seen yet."""

    def __init__(self, name: str, path: Path, live: Model | None = None) -> None:
        self.name = name
        self._path = path
        self._live = live
        self._records: dict[str, dict[str, object]] = (
            json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        )

    def complete(self, prompt: str) -> Completion:
        key = hashlib.sha256(f"{self.name}\0{prompt}".encode()).hexdigest()
        if stored := self._records.get(key):
            return Completion(**stored)  # type: ignore[arg-type]
        if self._live is None:
            raise RecordingMissing(f"No recording for this prompt and model {self.name} in {self._path}")
        completion = self._live.complete(prompt)
        self._records[key] = asdict(completion)
        self._save()
        return completion

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self._records, indent=1, sort_keys=True), encoding="utf-8")
        temporary.replace(self._path)
