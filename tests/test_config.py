"""Offline tests for the model capability registry in src/config.py."""

import logging
from pathlib import Path

import pytest

from src.config import (
    get_model_info,
    is_o_series,
    is_reasoning,
    is_router,
    is_v1,
    load_config,
    needs_responses_api,
    uses_developer_role,
)


@pytest.mark.parametrize(
    "model, family, uses_v1, reasoning, tools",
    [
        ("gpt-4o", "gpt-4o", False, False, "yes"),
        ("gpt-4o-mini", "gpt-4o", False, False, "yes"),
        ("gpt-4.1", "gpt-4.1", True, False, "yes"),
        ("gpt-4.1-nano", "gpt-4.1", True, False, "yes"),
        ("gpt-5", "gpt-5", True, True, "yes"),
        ("gpt-5-pro", "gpt-5", True, True, "yes"),
        ("gpt-5.1", "gpt-5.1", True, True, "yes"),
        ("gpt-5.1-codex-max", "gpt-5-codex", True, True, "yes"),
        ("gpt-5.3-codex", "gpt-5-codex", True, True, "yes"),
        ("gpt-5.4-mini", "gpt-5.4", True, True, "yes"),
        ("gpt-5.5", "gpt-5.5", True, True, "yes"),
        ("gpt-5.6-sol", "gpt-5.6", True, True, "effort_none_only"),
        ("gpt-5.6-terra", "gpt-5.6", True, True, "effort_none_only"),
        ("gpt-5.6-luna", "gpt-5.6", True, True, "effort_none_only"),
        ("gpt-6-astra", "gpt-6", True, True, "no"),
        ("gpt-6-sol", "gpt-6", True, True, "effort_none_only"),
        ("gpt-6-luna", "gpt-6", True, True, "effort_none_only"),
        ("gpt-6.1-sol", "gpt-6.1", True, True, "no"),
        ("gpt-6.1-terra", "gpt-6.1", True, True, "effort_none_only"),
        ("gpt-6.2-astra", "gpt-6.2", True, True, "no"),
        ("gpt-6.2-sol", "gpt-6.2", True, True, "no"),
        ("gpt-chat-latest", "gpt-chat-latest", True, True, "yes"),
        ("o3", "o-series", True, True, "yes"),
        ("o4-mini", "o-series", True, True, "yes"),
        ("codex-mini", "codex-mini", True, True, "yes"),
        ("model-router", "model-router", True, False, "yes"),
        ("auto", "model-router", True, False, "yes"),
        ("text-embedding-3-large", "embedding", False, False, "yes"),
    ],
)
def test_family_classification(model, family, uses_v1, reasoning, tools):
    info = get_model_info(model)
    assert info.known
    assert info.family == family
    assert info.uses_v1 is uses_v1
    assert info.is_reasoning is reasoning
    assert info.tools_on_chat_completions == tools
    if reasoning:
        assert info.sampling_params_supported is False


def test_reasoning_effort_values():
    assert "none" not in get_model_info("gpt-6.2-sol").reasoning_efforts
    assert "none" not in get_model_info("gpt-6-astra").reasoning_efforts
    assert "max" in get_model_info("gpt-6-luna").reasoning_efforts
    assert "max" not in get_model_info("gpt-5.5").reasoning_efforts
    assert "minimal" in get_model_info("gpt-5").reasoning_efforts
    assert "minimal" not in get_model_info("gpt-5.1").reasoning_efforts
    assert get_model_info("gpt-5-pro").reasoning_efforts == ("high",)
    assert get_model_info("gpt-5.1").default_effort == "none"
    assert get_model_info("gpt-6-luna").default_effort == "medium"
    assert get_model_info("gpt-chat-latest").reasoning_efforts == ()
    assert get_model_info("gpt-4.1").reasoning_efforts == ()


def test_lifecycle():
    o3 = get_model_info("o3")
    assert (o3.lifecycle, o3.retirement_date, o3.replacement) == (
        "retired_or_retiring", "2026-11-19", "gpt-5.6-sol")
    assert get_model_info("o4-mini").replacement == "gpt-5.6-terra"
    gpt4o = get_model_info("gpt-4o")
    assert (gpt4o.lifecycle, gpt4o.replacement) == ("deprecated", "gpt-5.1")
    assert get_model_info("gpt-4.1").retirement_date == "2027-04-14"
    assert get_model_info("gpt-6.1-terra").retirement_date == "2027-10-26"
    assert get_model_info("gpt-6.2-sol").retirement_date is None
    assert get_model_info("gpt-chat-latest").lifecycle == "preview"
    assert get_model_info("auto").lifecycle == "preview"
    assert get_model_info("gpt-5-chat").replacement == "gpt-chat-latest"


@pytest.mark.parametrize(
    "name, expected",
    [
        ("gpt-6.2-sol-2026-11-17", "gpt-6.2-sol"),
        ("GPT-4o-mini-2024-07-18", "gpt-4o-mini"),
        ("gpt-4.1-2025-04-14", "gpt-4.1"),
        ("gpt-5.4-mini-eastus2", "gpt-5.4-mini"),
        ("gpt-5-mini-prod", "gpt-5-mini"),
        ("o3-mini-test", "o3-mini"),
    ],
)
def test_versioned_and_suffixed_names(name, expected):
    info = get_model_info(name)
    assert info.known
    assert info.family == get_model_info(expected).family
    assert info.tools_on_chat_completions == get_model_info(expected).tools_on_chat_completions
    assert info.reasoning_efforts == get_model_info(expected).reasoning_efforts


def test_prefix_does_not_cross_version_boundary():
    # "gpt-5.1-foo" must not resolve to "gpt-5" (prefix followed by ".")
    assert get_model_info("gpt-5.1-foo").family == "gpt-5.1"


def test_unknown_model_safe_defaults(caplog):
    with caplog.at_level(logging.WARNING, logger="src.config"):
        info = get_model_info("contoso-custom-model-x1")
    assert not info.known
    assert info.uses_v1 is True
    assert info.sampling_params_supported is False
    assert info.reasoning_efforts is None
    assert info.tools_on_chat_completions == "no"
    assert "Unknown model" in caplog.text


def test_backward_compatible_helpers():
    assert is_v1("gpt-4.1") and not is_v1("gpt-4o")
    assert is_reasoning("gpt-5.1") and is_reasoning("o3") and not is_reasoning("gpt-4.1")
    assert is_o_series("o4-mini") and not is_o_series("gpt-5")
    assert uses_developer_role("gpt-6-luna") and not uses_developer_role("gpt-4o")
    assert is_router("model-router") and is_router("auto") and not is_router("gpt-6-sol")


@pytest.mark.parametrize(
    "model, has_tools, effort, expected",
    [
        ("gpt-6.2-sol", True, None, True),
        ("gpt-6.2-sol", True, "low", True),
        ("gpt-6.2-astra", True, None, True),
        ("gpt-6-astra", True, None, True),
        ("gpt-6.1-sol", True, "high", True),
        ("gpt-6-luna", True, "none", False),
        ("gpt-6-luna", True, None, True),
        ("gpt-6-luna", True, "medium", True),
        ("gpt-6-sol", True, "none", False),
        ("gpt-6.1-terra", True, None, True),
        ("gpt-5.6-terra", True, None, False),
        ("gpt-5.6-terra", True, "none", False),
        ("gpt-5.6-terra", True, "high", True),
        ("gpt-4.1", True, None, False),
        ("gpt-4o", True, None, False),
        ("gpt-5.4", True, "high", False),
        ("model-router", True, None, False),
        ("gpt-6.2-sol", False, None, False),
        ("gpt-6-luna", False, "max", True),
        ("gpt-5.4", False, "max", False),
        ("contoso-custom-model-x1", True, None, True),
    ],
)
def test_needs_responses_api(model, has_tools, effort, expected):
    assert needs_responses_api(model, has_tools, effort) is expected


def test_load_config_defaults(monkeypatch):
    for var in ("EVAL_MODEL_DEPLOYMENT", "AZURE_AI_MODEL_DEPLOYMENT_NAME"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("GPT62_SOL_DEPLOYMENT", "contoso-gpt62-sol")
    monkeypatch.setenv("MODEL_ROUTER_DEPLOYMENT", "router-prod")
    config = load_config(str(Path(__file__).parent / "does-not-exist.env"))
    assert config["eval_model"] == "gpt-6-luna"
    assert config["model_deployment_name"] == "gpt-6-luna"
    assert config["deployments"]["gpt-6.2-sol"] == "contoso-gpt62-sol"
    assert config["deployments"]["model-router"] == "router-prod"


def test_undocumented_lifecycle_is_unknown():
    assert get_model_info("o1-mini").lifecycle == "unknown"
    assert get_model_info("contoso-custom-model-x1").lifecycle == "unknown"


def test_resolve_eval_model(monkeypatch):
    from src.config import resolve_eval_model

    monkeypatch.delenv("EVAL_MODEL", raising=False)
    monkeypatch.delenv("EVAL_MODEL_DEPLOYMENT", raising=False)
    assert resolve_eval_model() == ("gpt-6-luna", "gpt-6-luna")
    monkeypatch.setenv("EVAL_MODEL_DEPLOYMENT", "judge-prod")
    assert resolve_eval_model() == ("gpt-6-luna", "judge-prod")
    monkeypatch.setenv("EVAL_MODEL", "gpt-4.1")
    assert resolve_eval_model() == ("gpt-4.1", "judge-prod")
    monkeypatch.delenv("EVAL_MODEL")
    monkeypatch.setenv("EVAL_MODEL_DEPLOYMENT", "gpt-5.4-mini")  # legacy usage
    assert resolve_eval_model() == ("gpt-5.4-mini", "gpt-5.4-mini")


@pytest.mark.parametrize("model, expected", [
    ("gpt-4o", 4_096), ("gpt-4o-2024-05-13", 4_096), ("gpt-4o-2024-08-06", 16_384),
    ("gpt-4o-mini", 16_384), ("gpt-4.1", 32_768), ("gpt-5", 128_000), ("gpt-6.2-sol", 128_000),
    ("o3", 100_000), ("o1-mini", 65_536), ("gpt-chat-latest", 16_384),
    ("gpt-chat-latest-2026-10-07", 128_000), ("model-router", None),
])
def test_max_output_tokens(model, expected):
    assert get_model_info(model).max_output_tokens == expected


def test_resolve_eval_model_warns_on_unregistered_deployment(monkeypatch, caplog):
    from src.config import resolve_eval_model

    monkeypatch.delenv("EVAL_MODEL", raising=False)
    monkeypatch.setenv("EVAL_MODEL_DEPLOYMENT", "contoso-judge-warn")
    with caplog.at_level(logging.WARNING, logger="src.config"):
        assert resolve_eval_model() == ("gpt-6-luna", "contoso-judge-warn")
    assert "Set EVAL_MODEL" in caplog.text
