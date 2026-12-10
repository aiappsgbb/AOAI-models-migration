"""Offline tests: MigrationEvaluator builds all clients via create_client and keeps auth settings."""

from unittest.mock import patch

from src.evaluate.core import MigrationEvaluator
from src.evaluate.core import TestCase as Case


def test_evaluator_clients_and_run_single_keep_endpoint_and_key():
    calls = []
    with patch("src.evaluate.core.create_client", side_effect=lambda *a, **k: calls.append(a) or object()):
        ev = MigrationEvaluator("gpt-4o", "gpt-6.2-sol", [Case(prompt="hi")],
                                judge_model="gpt-6-luna",
                                endpoint="https://contoso.openai.azure.com", api_key="k1")
        assert calls == [
            ("gpt-4o", "https://contoso.openai.azure.com", "k1"),
            ("gpt-6.2-sol", "https://contoso.openai.azure.com", "k1"),
            ("gpt-6-luna", "https://contoso.openai.azure.com", "k1"),
        ]
        with patch.object(MigrationEvaluator, "run") as run:
            run.return_value.results = ["r"]
            calls.clear()
            assert ev.run_single(Case(prompt="hi"), verbose=False) == "r"
        assert len(calls) == 3 and all(c[1:] == ("https://contoso.openai.azure.com", "k1") for c in calls)


def test_per_side_effort_and_shared_output_cap():
    from unittest.mock import MagicMock

    with patch("src.evaluate.core.create_client", return_value=MagicMock()):
        ev = MigrationEvaluator("gpt-4.1", "gpt-6.2-sol", [Case(prompt="hi")],
                                judge_model="gpt-6-luna", target_reasoning_effort="low",
                                target_verbosity="low")
    with patch("src.evaluate.core.call_model") as cm:
        cm.return_value.choices = [MagicMock(message=MagicMock(content="x"))]
        ev._call_source(Case(prompt="hi"))
        ev._call_target(Case(prompt="hi"))
    src_kwargs, tgt_kwargs = (c.kwargs for c in cm.call_args_list)
    assert src_kwargs["max_tokens"] == tgt_kwargs["max_tokens"] == 25_000
    assert src_kwargs["min_reasoning_tokens"] == tgt_kwargs["min_reasoning_tokens"] == 0
    assert tgt_kwargs["reasoning_effort"] == "low" and tgt_kwargs["verbosity"] == "low"
    assert src_kwargs["reasoning_effort"] is None


def test_judge_model_and_deployment_from_env(monkeypatch):
    monkeypatch.delenv("EVAL_MODEL", raising=False)
    monkeypatch.setenv("EVAL_MODEL_DEPLOYMENT", "judge-prod")
    with patch("src.evaluate.core.create_client", return_value=object()):
        ev = MigrationEvaluator("gpt-4o", "gpt-6.2-sol", [Case(prompt="hi")])
    assert (ev.judge_model, ev.judge_deployment) == ("gpt-6-luna", "judge-prod")


def test_relevance_prompt_includes_instructions_and_does_not_penalise_terse_labels():
    from src.evaluate.core import build_judge_prompt

    prompt = build_judge_prompt(
        "relevance", response='{"category": "billing_inquiry"}', query="I was charged twice",
        instructions="Classify the ticket. Return JSON with category only.")
    assert "Classify the ticket. Return JSON with category only." in prompt
    assert "do not penalise brevity" in prompt
    assert '{"category": "billing_inquiry"}' in prompt
    assert "{instructions}" not in prompt
