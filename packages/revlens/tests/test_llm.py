import json
from pathlib import Path

import httpx
import pytest

from revlens.llm import Completion, ModelError, OllamaModel, RecordedModel, RecordingMissing


class FakeModel:
    name = "fake"

    def __init__(self) -> None:
        self.calls = 0

    def complete(self, prompt: str) -> Completion:
        self.calls += 1
        return Completion(text=prompt.upper(), input_tokens=3, output_tokens=2, seconds=0.5)


def test_records_once_then_replays_without_calling_the_model(tmp_path: Path) -> None:
    inner = FakeModel()
    path = tmp_path / "rec.json"

    first = RecordedModel(inner.name, path, inner).complete("abc")
    second = RecordedModel(inner.name, path).complete("abc")

    assert first == second
    assert inner.calls == 1


def test_missing_recording_fails_in_replay_mode(tmp_path: Path) -> None:
    with pytest.raises(RecordingMissing):
        RecordedModel("fake", tmp_path / "rec.json").complete("never seen")


def test_recording_is_keyed_by_model_name(tmp_path: Path) -> None:
    path = tmp_path / "rec.json"
    RecordedModel("fake", path, FakeModel()).complete("abc")

    with pytest.raises(RecordingMissing):
        RecordedModel("other", path).complete("abc")


def _ollama(handler: httpx.MockTransport) -> OllamaModel:
    return OllamaModel("m", client=httpx.Client(transport=handler, base_url="http://test"))


def test_ollama_model_sends_deterministic_options_and_reads_usage() -> None:
    seen: dict[str, object] = {}

    def handle(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "response": "{}",
                "prompt_eval_count": 7,
                "eval_count": 2,
                "total_duration": 1_500_000_000,
            },
        )

    result = _ollama(httpx.MockTransport(handle)).complete("hi")

    assert result == Completion(text="{}", input_tokens=7, output_tokens=2, seconds=1.5)
    assert seen["stream"] is False
    assert seen["think"] is False
    assert seen["format"] == "json"
    assert seen["options"] == {"temperature": 0, "seed": 0, "num_ctx": 8192, "presence_penalty": 0}


@pytest.mark.parametrize(
    "response",
    [httpx.Response(500, text="boom"), httpx.Response(200, json={"unexpected": 1})],
)
def test_ollama_failures_are_reported_as_model_errors(response: httpx.Response) -> None:
    with pytest.raises(ModelError):
        _ollama(httpx.MockTransport(lambda _: response)).complete("hi")
