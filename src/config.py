"""
Configuration and capability registry for Azure OpenAI / Foundry model upgrades.

Every model the toolkit knows about is described by a ``ModelInfo`` record:
API surface (v1 vs classic), reasoning support and allowed ``reasoning_effort``
values, whether tool calling works on Chat Completions, whether sampling
parameters are accepted, and the documented lifecycle status.

``get_model_info()`` resolves exact names, versioned names
(``gpt-6.2-sol-2026-11-17``) and unknown names (safe defaults plus a warning).
The legacy helpers ``is_v1``, ``is_reasoning``, ``is_o_series`` and
``uses_developer_role`` are derived from the registry.

Facts last verified: December 2026 against the Azure OpenAI model retirement
schedule and the reasoning-models how-to on Microsoft Learn:
https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule
https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning
"""

import logging
import os
import re
from dataclasses import dataclass, replace
from typing import Literal

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

ToolsOnChat = Literal["yes", "effort_none_only", "no"]
# "unknown": no lifecycle documented (e.g. o1-mini, unregistered models).
Lifecycle = Literal["ga", "preview", "deprecated", "retired_or_retiring", "unknown"]

# Parameters that reasoning models reject on Chat Completions (Learn, "Unsupported parameters").
SAMPLING_PARAMS: tuple[str, ...] = (
    "temperature",
    "top_p",
    "presence_penalty",
    "frequency_penalty",
    "logprobs",
    "top_logprobs",
    "logit_bias",
)

# Model aliases that select model router without a deployment ("auto", preview).
AUTO_ROUTER_MODEL = "auto"


@dataclass(frozen=True)
class ModelInfo:
    """Capabilities and lifecycle of one model (or model family)."""

    name: str
    family: str
    uses_v1: bool = True
    is_reasoning: bool = False
    # Allowed reasoning_effort values. () = parameter not supported,
    # None = unknown model, pass the caller's value through unchanged.
    reasoning_efforts: tuple[str, ...] | None = ()
    default_effort: str | None = None
    tools_on_chat_completions: ToolsOnChat = "yes"
    # With "effort_none_only": True if omitting reasoning_effort is also accepted
    # (gpt-5.6), False if it must be explicitly "none" (gpt-6-sol/luna, gpt-6.1-terra).
    chat_tools_allow_omitted_effort: bool = False
    sampling_params_supported: bool = True
    lifecycle: Lifecycle = "ga"
    retirement_date: str | None = None
    replacement: str | None = None
    is_o_series: bool = False
    is_router: bool = False
    supports_verbosity: bool = False
    # Documented maximum output tokens (Learn, "Models sold directly by Azure").
    # None = not documented; no cap applied.
    max_output_tokens: int | None = None
    known: bool = True
    notes: str = ""

    @property
    def uses_developer_role(self) -> bool:
        """Reasoning models take the system prompt as a 'developer' message."""
        return self.is_reasoning

    @property
    def uses_max_completion_tokens(self) -> bool:
        """True if Chat Completions needs max_completion_tokens instead of max_tokens."""
        return self.uses_v1 or self.is_reasoning

    @property
    def supports_reasoning_effort(self) -> bool:
        return self.reasoning_efforts is None or len(self.reasoning_efforts) > 0


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

_E_GPT5 = ("minimal", "low", "medium", "high")
_E_LMH = ("low", "medium", "high")
_E_NONE_LMH = ("none", "low", "medium", "high")
_E_NONE_XHIGH = ("none", "low", "medium", "high", "xhigh")
_E_NONE_MAX = ("none", "low", "medium", "high", "xhigh", "max")
_E_NO_NONE_MAX = ("low", "medium", "high", "xhigh", "max")


_OUT_128K = 128_000
_OUT_100K = 100_000


def _legacy(
    name: str, family: str, retire: str | None, repl: str | None, uses_v1: bool,
    max_out: int | None = None,
) -> ModelInfo:
    return ModelInfo(
        name=name, family=family, uses_v1=uses_v1, lifecycle="deprecated",
        retirement_date=retire, replacement=repl, max_output_tokens=max_out,
    )


def _reasoning(
    name: str,
    family: str,
    efforts: tuple[str, ...],
    retire: str | None,
    *,
    default: str | None = None,
    tools: ToolsOnChat = "yes",
    lifecycle: Lifecycle = "ga",
    repl: str | None = None,
    o_series: bool = False,
    verbosity: bool = True,
    omitted_ok: bool = False,
    max_out: int | None = _OUT_128K,
    notes: str = "",
) -> ModelInfo:
    # F55 CONFLICT (fonti.md): the GPT-6 feature table marks temperature/top_p/logprobs
    # as supported, while the "Unsupported parameters" section (only GPT-6 Astra) and
    # the OpenAI GPT-6.2 guide say to omit them. Conservative choice: never send them
    # to any reasoning model, GPT-6 Astra included.
    return ModelInfo(
        name=name, family=family, uses_v1=True, is_reasoning=True,
        reasoning_efforts=efforts, default_effort=default,
        tools_on_chat_completions=tools, chat_tools_allow_omitted_effort=omitted_ok,
        sampling_params_supported=False,
        lifecycle=lifecycle, retirement_date=retire, replacement=repl,
        is_o_series=o_series, supports_verbosity=verbosity, max_output_tokens=max_out,
        notes=notes,
    )


_REGISTRY_LIST: list[ModelInfo] = [
    # -- GPT-4o / GPT-4.1 (classic, non-reasoning) --------------------------------
    # gpt-4o keeps the classic AzureOpenAI client in this toolkit to show the
    # before/after of a migration; it also works on the v1 endpoint.
    # Earliest date shown (version 2024-05-13); 2024-08-06 and 2024-11-20 retire 2027-04-14.
    # Max output: gpt-4o 2024-05-13 = 4,096; 2024-08-06 / 2024-11-20 = 16,384.
    # Unversioned "gpt-4o" uses the smallest documented value (see _VERSION_MAX_OUTPUT).
    _legacy("gpt-4o", "gpt-4o", "2027-01-14", "gpt-5.1", uses_v1=False, max_out=4_096),
    _legacy("gpt-4o-mini", "gpt-4o", "2027-04-14", None, uses_v1=False, max_out=16_384),
    _legacy("gpt-4.1", "gpt-4.1", "2027-04-14", None, uses_v1=True, max_out=32_768),
    _legacy("gpt-4.1-mini", "gpt-4.1", "2027-04-14", None, uses_v1=True, max_out=32_768),
    _legacy("gpt-4.1-nano", "gpt-4.1", "2027-04-14", None, uses_v1=True, max_out=32_768),
    # -- GPT-5 ----------------------------------------------------------------------
    _reasoning("gpt-5", "gpt-5", _E_GPT5, "2027-02-09"),
    _reasoning("gpt-5-mini", "gpt-5", _E_GPT5, "2027-07-13"),
    _reasoning("gpt-5-nano", "gpt-5", _E_GPT5, "2027-02-09"),
    _reasoning("gpt-5-pro", "gpt-5", ("high",), "2027-04-07", default="high"),
    _reasoning("gpt-5-codex", "gpt-5-codex", _E_LMH, "2027-03-17"),
    # -- GPT-5.1 / 5.2 / 5.3 ---------------------------------------------------------
    _reasoning("gpt-5.1", "gpt-5.1", _E_NONE_LMH, "2027-07-13", default="none"),
    _reasoning("gpt-5.1-codex", "gpt-5-codex", _E_NONE_LMH, "2027-05-15"),
    _reasoning("gpt-5.1-codex-mini", "gpt-5-codex", _E_NONE_LMH, "2027-05-15"),
    _reasoning("gpt-5.1-codex-max", "gpt-5-codex", _E_NONE_XHIGH, "2027-05-18"),
    _reasoning("gpt-5.2", "gpt-5.2", _E_NONE_LMH, "2027-06-08"),
    _reasoning("gpt-5.2-codex", "gpt-5-codex", _E_LMH, "2027-07-13"),
    _reasoning("gpt-5.3-codex", "gpt-5-codex", _E_LMH, "2027-08-24"),
    # -- GPT-5.4 / 5.5 -----------------------------------------------------------------
    _reasoning("gpt-5.4", "gpt-5.4", _E_NONE_XHIGH, "2027-09-02"),
    _reasoning("gpt-5.4-pro", "gpt-5.4", _E_NONE_XHIGH, "2027-09-07",
               notes="Effort values not documented separately from gpt-5.4."),
    _reasoning("gpt-5.4-mini", "gpt-5.4", _E_NONE_XHIGH, "2027-09-21"),
    _reasoning("gpt-5.4-nano", "gpt-5.4", _E_NONE_XHIGH, "2027-09-21"),
    _reasoning("gpt-5.5", "gpt-5.5", _E_NONE_XHIGH, "2027-10-26", default="medium"),
    # -- GPT-5.6 (tools on Chat Completions work only with effort omitted or none) ----
    _reasoning("gpt-5.6-sol", "gpt-5.6", _E_NONE_MAX, "2028-01-11", default="medium",
               tools="effort_none_only", omitted_ok=True),
    _reasoning("gpt-5.6-terra", "gpt-5.6", _E_NONE_MAX, "2028-01-11", default="medium",
               tools="effort_none_only", omitted_ok=True),
    _reasoning("gpt-5.6-luna", "gpt-5.6", _E_NONE_MAX, "2028-01-11", default="medium",
               tools="effort_none_only", omitted_ok=True),
    # -- GPT-6 / 6.1 / 6.2 ---------------------------------------------------------------
    _reasoning("gpt-6-astra", "gpt-6", _E_NO_NONE_MAX, "2028-01-11", tools="no"),
    _reasoning("gpt-6-sol", "gpt-6", _E_NONE_MAX, "2028-03-11", default="medium",
               tools="effort_none_only"),
    _reasoning("gpt-6-luna", "gpt-6", _E_NONE_MAX, "2028-03-11", default="medium",
               tools="effort_none_only"),
    _reasoning("gpt-6.1-sol", "gpt-6.1", _E_NO_NONE_MAX, "2028-03-11", default="medium",
               tools="no"),
    _reasoning("gpt-6.1-terra", "gpt-6.1", _E_NONE_MAX, "2027-10-26",
               tools="effort_none_only"),
    _reasoning("gpt-6.2-astra", "gpt-6.2", _E_NO_NONE_MAX, None, tools="no",
               notes="Retirement date not yet in the schedule."),
    _reasoning("gpt-6.2-sol", "gpt-6.2", _E_NO_NONE_MAX, None, tools="no",
               notes="Retirement date not yet in the schedule."),
    # -- gpt-chat-latest (preview, fixed reasoning level) ----------------------------------
    ModelInfo(
        name="gpt-chat-latest", family="gpt-chat-latest", is_reasoning=True,
        reasoning_efforts=(), sampling_params_supported=False, lifecycle="preview",
        max_output_tokens=16_384,  # smallest across snapshots; see _VERSION_MAX_OUTPUT
        notes="Fixed reasoning level; reasoning_effort can't be set. "
              "Each snapshot has its own retirement date.",
    ),
    # -- Retired chat models (retired 2026-06-29, replaced by gpt-chat-latest) ------------
    *[
        ModelInfo(name=n, family="gpt-5-chat", sampling_params_supported=False,
                  max_output_tokens=16_384,
                  lifecycle="retired_or_retiring", retirement_date="2026-06-29",
                  replacement="gpt-chat-latest")
        for n in ("gpt-5-chat", "gpt-5.1-chat", "gpt-5.2-chat", "gpt-5.3-chat")
    ],
    # -- o-series and codex-mini (retirement date 2026-11-19 / 2026-11-17) --------------
    *[
        _reasoning(n, "o-series", _E_LMH, "2026-11-19", lifecycle="retired_or_retiring",
                   repl="gpt-5.6-sol", o_series=True, verbosity=False, max_out=_OUT_100K)
        for n in ("o1", "o1-pro", "o3", "o3-pro", "o3-deep-research")
    ],
    *[
        _reasoning(n, "o-series", _E_LMH, "2026-11-19", lifecycle="retired_or_retiring",
                   repl="gpt-5.6-terra", o_series=True, verbosity=False, max_out=_OUT_100K)
        for n in ("o3-mini", "o4-mini")
    ],
    _reasoning("o1-mini", "o-series", (), None, o_series=True, verbosity=False,
               lifecycle="unknown", max_out=65_536,
               notes="Lifecycle not documented in the retirement schedule."),
    _reasoning("codex-mini", "codex-mini", _E_LMH, "2026-11-17",
               lifecycle="retired_or_retiring", verbosity=False, max_out=_OUT_100K),
    # -- Model router ------------------------------------------------------------------
    # Router drops optional parameters the selected model doesn't support (Learn,
    # model-router concepts), so sampling params can be passed through.
    ModelInfo(
        name="model-router", family="model-router", is_router=True,
        reasoning_efforts=None, retirement_date=None,
        notes="Version 2025-11-18 (GA) retires 2027-05-20; the router itself isn't retiring.",
    ),
    ModelInfo(
        name=AUTO_ROUTER_MODEL, family="model-router", is_router=True,
        reasoning_efforts=None, lifecycle="preview",
        notes="Model router Auto: model='auto' on the resource/project endpoint, no deployment.",
    ),
    # -- Embeddings (no upgrade path; re-embed to change model) -------------------------
    *[
        ModelInfo(name=n, family="embedding", uses_v1=False, retirement_date="2028-02-09")
        for n in ("text-embedding-3-large", "text-embedding-3-small", "text-embedding-ada-002")
    ],
]

MODEL_REGISTRY: dict[str, ModelInfo] = {m.name: m for m in _REGISTRY_LIST}

_DATE_SUFFIX = re.compile(r"-\d{4}-\d{2}-\d{2}$")

# Documented max output for specific versions that differ from the family entry.
_VERSION_MAX_OUTPUT: dict[str, int] = {
    "gpt-4o-2024-08-06": 16_384,
    "gpt-4o-2024-11-20": 16_384,
    "gpt-chat-latest-2026-08-06": _OUT_128K,
    "gpt-chat-latest-2026-10-07": _OUT_128K,
}
_warned_unknown: set[str] = set()


def _unknown(name: str) -> ModelInfo:
    # Safe defaults for an unknown model: v1 client, no sampling params (never
    # rejected for omission), tools via the Responses API (works for every v1
    # model), reasoning_effort passed through as given.
    if name not in _warned_unknown:
        _warned_unknown.add(name)
        logger.warning(
            "Unknown model '%s': using safe defaults (v1 client, no sampling params, "
            "tools via Responses API). Add it to MODEL_REGISTRY in src/config.py.",
            name,
        )
    return ModelInfo(
        name=name, family="unknown", uses_v1=True, is_reasoning=False,
        reasoning_efforts=None, tools_on_chat_completions="no",
        sampling_params_supported=False, lifecycle="unknown", known=False,
    )


def get_model_info(model: str) -> ModelInfo:
    """Return capabilities for a model name.

    Resolution order: exact match, name without a ``-YYYY-MM-DD`` version
    suffix, longest registry prefix followed by ``-`` (e.g. ``gpt-4o-mini-eu``),
    then safe defaults with a warning.
    """
    key = (model or "").strip().lower()
    if key in MODEL_REGISTRY:
        return MODEL_REGISTRY[key]
    base = _DATE_SUFFIX.sub("", key)
    if base in MODEL_REGISTRY:
        info = replace(MODEL_REGISTRY[base], name=key)
        if key in _VERSION_MAX_OUTPUT:
            info = replace(info, max_output_tokens=_VERSION_MAX_OUTPUT[key])
        return info
    candidates = [n for n in MODEL_REGISTRY if base.startswith(n + "-")]
    if candidates:
        return replace(MODEL_REGISTRY[max(candidates, key=len)], name=key)
    return _unknown(key)


# ---------------------------------------------------------------------------
# Backward-compatible helpers (derived from the registry)
# ---------------------------------------------------------------------------

def is_v1(model: str) -> bool:
    """True if the model uses the v1 API (OpenAI client with /openai/v1/)."""
    return get_model_info(model).uses_v1


def is_reasoning(model: str) -> bool:
    """True if the model is a reasoning model (no temperature/top_p)."""
    return get_model_info(model).is_reasoning


def is_o_series(model: str) -> bool:
    """True if the model is an o-series reasoning model (o1, o3, o4-mini, etc.)."""
    return get_model_info(model).is_o_series


def uses_developer_role(model: str) -> bool:
    """True if the model uses 'developer' instead of 'system' for the system message role."""
    return get_model_info(model).uses_developer_role


def is_router(model: str) -> bool:
    """True for model router deployments and model router Auto (model='auto')."""
    return get_model_info(model).is_router


def needs_responses_api(
    model: str,
    has_tools: bool = False,
    reasoning_effort: str | None = None,
) -> bool:
    """True if the request must go to the Responses API instead of Chat Completions.

    Rules (Learn, reasoning models how-to):
    - gpt-6-astra, gpt-6.1-sol, gpt-6.2-astra, gpt-6.2-sol: any request with tools.
    - gpt-6-sol, gpt-6-luna, gpt-6.1-terra: tools unless reasoning_effort is 'none'.
    - gpt-5.6-*: tools unless reasoning_effort is omitted or 'none'.
    - reasoning_effort='max' works only on the Responses API.
    - Unknown models with tools (safe default).
    """
    info = get_model_info(model)
    if not info.uses_v1:
        return False
    if reasoning_effort == "max" and not info.is_router and (
        info.reasoning_efforts is None or "max" in info.reasoning_efforts
    ):
        return True
    if not has_tools:
        return False
    if info.tools_on_chat_completions == "no":
        return True
    if info.tools_on_chat_completions == "effort_none_only":
        if reasoning_effort is None:
            return not info.chat_tools_allow_omitted_effort
        return reasoning_effort != "none"
    return False


# Derived sets kept for backward compatibility with older imports.
V1_MODELS = {n for n, m in MODEL_REGISTRY.items() if m.uses_v1}
REASONING_MODELS = {n for n, m in MODEL_REGISTRY.items() if m.is_reasoning and not m.is_o_series}
O_SERIES_MODELS = {n for n, m in MODEL_REGISTRY.items() if m.is_o_series}
MAX_COMPLETION_TOKEN_MODELS = {n for n, m in MODEL_REGISTRY.items() if m.uses_max_completion_tokens}


# ---------------------------------------------------------------------------
# Environment configuration
# ---------------------------------------------------------------------------

DEFAULT_EVAL_MODEL = "gpt-6-luna"


def resolve_eval_model() -> tuple[str, str]:
    """Return ``(judge_model, judge_deployment)`` from the environment.

    - ``EVAL_MODEL``: judge model id used for capability lookup (default gpt-6-luna).
    - ``EVAL_MODEL_DEPLOYMENT``: judge deployment name (default: the model id).

    Backward compatibility: if only ``EVAL_MODEL_DEPLOYMENT`` is set and it's a
    registered model name, it's also used as the model id.
    """
    deployment = os.getenv("EVAL_MODEL_DEPLOYMENT") or None
    model = os.getenv("EVAL_MODEL") or None
    if model is None:
        if deployment and deployment.strip().lower() in MODEL_REGISTRY:
            model = deployment
        else:
            model = DEFAULT_EVAL_MODEL
            if deployment and deployment not in _warned_unknown:
                _warned_unknown.add(deployment)
                logger.warning(
                    "EVAL_MODEL_DEPLOYMENT='%s' isn't a registered model name and EVAL_MODEL "
                    "is unset: assuming the judge is %s. Set EVAL_MODEL to the judge's model "
                    "id so its capabilities are right.",
                    deployment, DEFAULT_EVAL_MODEL,
                )
    return model, deployment or model

DEPLOYMENT_ENV_VARS: dict[str, str] = {
    "gpt-4o": "GPT4O_DEPLOYMENT",
    "gpt-4o-mini": "GPT4O_MINI_DEPLOYMENT",
    "gpt-4.1": "GPT41_DEPLOYMENT",
    "gpt-4.1-mini": "GPT41_MINI_DEPLOYMENT",
    "gpt-5": "GPT5_DEPLOYMENT",
    "gpt-5.1": "GPT51_DEPLOYMENT",
    "gpt-5.2": "GPT52_DEPLOYMENT",
    "gpt-5-mini": "GPT5_MINI_DEPLOYMENT",
    "gpt-5.4": "GPT54_DEPLOYMENT",
    "gpt-5.4-mini": "GPT54_MINI_DEPLOYMENT",
    "gpt-5.5": "GPT55_DEPLOYMENT",
    "gpt-5.6-sol": "GPT56_SOL_DEPLOYMENT",
    "gpt-5.6-terra": "GPT56_TERRA_DEPLOYMENT",
    "gpt-5.6-luna": "GPT56_LUNA_DEPLOYMENT",
    "gpt-6-astra": "GPT6_ASTRA_DEPLOYMENT",
    "gpt-6-sol": "GPT6_SOL_DEPLOYMENT",
    "gpt-6-luna": "GPT6_LUNA_DEPLOYMENT",
    "gpt-6.1-sol": "GPT61_SOL_DEPLOYMENT",
    "gpt-6.1-terra": "GPT61_TERRA_DEPLOYMENT",
    "gpt-6.2-astra": "GPT62_ASTRA_DEPLOYMENT",
    "gpt-6.2-sol": "GPT62_SOL_DEPLOYMENT",
    "model-router": "MODEL_ROUTER_DEPLOYMENT",
    "gpt-5-chat": "GPT5_DEPLOYMENT",
    "o3": "O3_DEPLOYMENT",
    "o3-mini": "O3_MINI_DEPLOYMENT",
    "o4-mini": "O4_MINI_DEPLOYMENT",
}


def load_config(env_path: str | None = None) -> dict:
    """Load configuration from .env file and return deployment mappings."""
    load_dotenv(env_path or ".env")

    config = {
        "endpoint": os.getenv("AZURE_OPENAI_ENDPOINT"),
        "api_key": os.getenv("AZURE_OPENAI_API_KEY"),
        "deployments": {},
    }

    for model_name, env_var in DEPLOYMENT_ENV_VARS.items():
        value = os.getenv(env_var)
        if value:
            config["deployments"][model_name] = value

    # Foundry evaluation config
    config["foundry_endpoint"] = os.getenv("AZURE_AI_PROJECT_ENDPOINT")
    config["eval_model"], config["eval_deployment"] = resolve_eval_model()
    config["model_deployment_name"] = os.getenv(
        "AZURE_AI_MODEL_DEPLOYMENT_NAME", config["eval_deployment"]
    )

    return config
