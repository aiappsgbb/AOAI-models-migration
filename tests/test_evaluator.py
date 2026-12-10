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
