"""Offline test: the default LLM judge (gpt-6-luna) gets reasoning-safe parameters."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from src.config import DEFAULT_EVAL_MODEL
from src.evaluate.core import _judge_response


def test_judge_on_reasoning_model_sends_no_temperature():
    client = MagicMock()
    client.chat.completions.create.return_value = SimpleNamespace(choices=[SimpleNamespace(
        message=SimpleNamespace(content='{"score": 4, "reason": "ok"}'))])
    result = _judge_response(client, DEFAULT_EVAL_MODEL, "coherence", response="Azure is a cloud.",
                             query="What is Azure?", deployment="judge-luna")
    assert result == {"score": 4, "reason": "ok"}
    kwargs = client.chat.completions.create.call_args.kwargs
    assert DEFAULT_EVAL_MODEL == "gpt-6-luna"
    assert kwargs["model"] == "judge-luna"
    assert "temperature" not in kwargs
    assert kwargs["reasoning_effort"] == "none"
    assert kwargs["messages"][0]["role"] == "developer"
