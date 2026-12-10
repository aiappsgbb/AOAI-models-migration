"""
Client factory and model calling for Azure OpenAI / Foundry models.

- v1 models (gpt-4.1+, gpt-5.x, gpt-6.x, o-series, model router): ``OpenAI``
  client with ``base_url=<endpoint>/openai/v1/``; no api-version needed.
- Legacy models kept on the classic surface (gpt-4o, gpt-4o-mini, embeddings):
  ``AzureOpenAI`` with an api-version.
- Authentication: Entra ID (DefaultAzureCredential) by default, API key only
  when passed explicitly.

``call_model()`` adapts parameters per model (see ``src.config.ModelInfo``) and
switches to the Responses API automatically when Chat Completions can't serve
the request (``needs_responses_api``). Both paths return an object exposing
``choices[0].message.content`` / ``.tool_calls`` and ``finish_reason``.
"""

import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

from openai import AzureOpenAI, OpenAI

from src.config import (
    DEPLOYMENT_ENV_VARS,
    SAMPLING_PARAMS,
    ModelInfo,
    get_model_info,
    needs_responses_api,
)

logger = logging.getLogger(__name__)

# F62 CONFLICT (fonti.md): current v1 samples (api-version-lifecycle, supported
# languages, reasoning how-to SDK samples, model router quickstart) use
# https://ai.azure.com/.default; the classic migration sample and the REST
# prerequisite still use https://cognitiveservices.azure.com/.default.
# We follow the majority for the v1 OpenAI client and keep the classic scope for
# the legacy AzureOpenAI client. Override both with AZURE_OPENAI_TOKEN_SCOPE.
V1_TOKEN_SCOPE = "https://ai.azure.com/.default"
CLASSIC_TOKEN_SCOPE = "https://cognitiveservices.azure.com/.default"

ROUTER_CONTROLS_HEADER = {"Foundry-Features": "ModelRouterControls=V1Preview"}

ApiChoice = Literal["auto", "chat", "responses"]

# Learn (reasoning how-to): reserve at least 25,000 tokens for reasoning and
# output. Smaller caps on reasoning models are raised to this floor unless the
# effective reasoning_effort is "none".
REASONING_MIN_OUTPUT_TOKENS = 25_000

_warned: set[tuple[str, str]] = set()


def _warn_once(key: tuple[str, str], msg: str, *args: Any) -> None:
    if key not in _warned:
        _warned.add(key)
        logger.warning(msg, *args)


def _get_token_provider(scope: str = CLASSIC_TOKEN_SCOPE) -> Callable[[], str]:
    """Create an Entra ID bearer-token provider (refreshes automatically)."""
    from azure.identity import DefaultAzureCredential, get_bearer_token_provider

    return get_bearer_token_provider(
        DefaultAzureCredential(),
        os.getenv("AZURE_OPENAI_TOKEN_SCOPE") or scope,
    )


def v1_base_url(endpoint: str) -> str:
    """Return the v1 base URL (``<endpoint>/openai/v1/``) for a resource endpoint."""
    endpoint = endpoint.rstrip("/")
    if endpoint.endswith("/openai/v1"):
        return endpoint + "/"
    return endpoint + "/openai/v1/"


def _key_headers(api_key: str) -> dict[str, str]:
    # OpenAI() sends the key as "Authorization: Bearer"; Azure OpenAI and API
    # gateways such as APIM read the "api-key" header, so we always send both.
    return {"api-key": api_key}


def create_client(
    model_name: str,
    endpoint: str | None = None,
    api_key: str | None = None,
    api_version: str = "2024-12-01-preview",
    *,
    base_url: str | None = None,
    default_headers: dict[str, str] | None = None,
) -> AzureOpenAI | OpenAI:
    """
    Create the appropriate client for a given model.

    - Legacy models (gpt-4o, gpt-4o-mini, embeddings): AzureOpenAI with api_version
    - v1 models (gpt-4.1+, gpt-5.x, gpt-6.x, model-router, model='auto'):
      OpenAI with base_url ``<endpoint>/openai/v1/``
    - Default auth: Entra ID. Only uses an API key if explicitly passed.

    ``model_name`` is the model (e.g. "gpt-6-luna"), not the deployment name;
    it only selects the client type.

    Gateways (e.g. APIM / AI Gateway): set ``base_url`` or
    ``AZURE_OPENAI_BASE_URL`` to the gateway's v1 URL; it's used as-is for v1
    models (e.g. ``https://<apim>.azure-api.net/models/``). In that mode
    ``AZURE_OPENAI_API_KEY`` is read from the environment when ``api_key``
    isn't passed. Whenever a key is used it's sent both as Bearer token and as
    the ``api-key`` header.

    For model router Auto, ``FOUNDRY_RESOURCE_ENDPOINT`` is used when
    ``AZURE_OPENAI_ENDPOINT`` isn't set.
    """
    info = get_model_info(model_name)
    base_url = base_url or os.getenv("AZURE_OPENAI_BASE_URL") or None
    if base_url and api_key is None:
        api_key = os.getenv("AZURE_OPENAI_API_KEY") or None
    headers = dict(default_headers or {})
    if api_key is not None:
        headers = {**_key_headers(api_key), **headers}

    if info.uses_v1 and base_url:
        credential: str | Callable[[], str] = (
            api_key if api_key is not None else _get_token_provider(V1_TOKEN_SCOPE)
        )
        return OpenAI(base_url=base_url, api_key=credential, default_headers=headers or None)

    endpoint = endpoint or os.getenv("AZURE_OPENAI_ENDPOINT")
    if not endpoint and info.is_router:
        endpoint = os.getenv("FOUNDRY_RESOURCE_ENDPOINT")
    if not endpoint:
        raise ValueError(
            "endpoint is required (or set AZURE_OPENAI_ENDPOINT, or AZURE_OPENAI_BASE_URL "
            "for a gateway)"
        )

    if info.uses_v1:
        # OpenAI() accepts a callable api_key and refreshes Entra tokens itself.
        credential = api_key if api_key is not None else _get_token_provider(V1_TOKEN_SCOPE)
        return OpenAI(
            base_url=v1_base_url(endpoint), api_key=credential, default_headers=headers or None
        )

    if api_key is None:
        return AzureOpenAI(
            azure_endpoint=endpoint,
            azure_ad_token_provider=_get_token_provider(CLASSIC_TOKEN_SCOPE),
            api_version=api_version,
            default_headers=headers or None,
        )
    return AzureOpenAI(
        azure_endpoint=endpoint, api_key=api_key, api_version=api_version,
        default_headers=headers or None,
    )


# ---------------------------------------------------------------------------
# Normalized result for the Responses path
# ---------------------------------------------------------------------------

@dataclass
class FunctionCall:
    name: str
    arguments: str


@dataclass
class ToolCall:
    id: str
    function: FunctionCall
    type: str = "function"


@dataclass
class Message:
    content: str | None
    tool_calls: list[ToolCall] | None = None
    role: str = "assistant"
    # Raw Responses API output items (reasoning, function_call, message). When
    # this message is appended to the conversation, they're replayed verbatim on
    # the next Responses call so reasoning carries across tool-calling turns.
    output_items: list[Any] | None = field(default=None, repr=False)

    def to_dict(self) -> dict[str, Any]:
        """Chat Completions style dict (tool_calls included)."""
        d: dict[str, Any] = {"role": self.role, "content": self.content}
        if self.tool_calls:
            d["tool_calls"] = [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in self.tool_calls
            ]
        return d


@dataclass
class Choice:
    message: Message
    finish_reason: str
    index: int = 0


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    reasoning_tokens: int = 0
    cached_tokens: int = 0
    cache_write_tokens: int = 0


@dataclass
class NormalizedResponse:
    """Chat-Completions-shaped view of a Responses API result."""

    choices: list[Choice]
    output_text: str
    id: str | None = None
    model: str | None = None
    status: str | None = None
    usage: Usage = field(default_factory=Usage)
    raw: Any = None
    api: str = "responses"


def _get(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _normalize_responses(response: Any) -> NormalizedResponse:
    texts: list[str] = []
    tool_calls: list[ToolCall] = []
    for item in _get(response, "output", None) or []:
        item_type = _get(item, "type")
        if item_type == "message":
            for part in _get(item, "content", None) or []:
                if _get(part, "type") == "output_text":
                    texts.append(_get(part, "text", "") or "")
        elif item_type == "function_call":
            tool_calls.append(ToolCall(
                id=_get(item, "call_id") or _get(item, "id") or "",
                function=FunctionCall(
                    name=_get(item, "name", ""),
                    arguments=_get(item, "arguments", "") or "{}",
                ),
            ))

    output_text = "".join(texts)
    sdk_text = _get(response, "output_text", None)
    if not output_text and isinstance(sdk_text, str):
        output_text = sdk_text

    status = _get(response, "status")
    if tool_calls:
        finish_reason = "tool_calls"
    elif status == "incomplete":
        # Learn recommends checking status on every response (reasoning tokens
        # count against max_output_tokens).
        reason = _get(_get(response, "incomplete_details") or {}, "reason")
        finish_reason = "length" if reason == "max_output_tokens" else "content_filter"
        logger.warning("Responses API returned status=incomplete (reason=%s)", reason)
    else:
        finish_reason = "stop"

    raw_usage = _get(response, "usage")
    usage = Usage()
    if raw_usage is not None:
        details = _get(raw_usage, "output_tokens_details") or {}
        in_details = _get(raw_usage, "input_tokens_details") or {}
        usage = Usage(
            prompt_tokens=_get(raw_usage, "input_tokens", 0) or 0,
            completion_tokens=_get(raw_usage, "output_tokens", 0) or 0,
            total_tokens=_get(raw_usage, "total_tokens", 0) or 0,
            reasoning_tokens=_get(details, "reasoning_tokens", 0) or 0,
            cached_tokens=_get(in_details, "cached_tokens", 0) or 0,
            cache_write_tokens=_get(in_details, "cache_write_tokens", 0) or 0,
        )

    return NormalizedResponse(
        choices=[Choice(
            message=Message(
                content=output_text,
                tool_calls=tool_calls or None,
                output_items=list(_get(response, "output", None) or []),
            ),
            finish_reason=finish_reason,
        )],
        output_text=output_text,
        id=_get(response, "id"),
        model=_get(response, "model"),
        status=status,
        usage=usage,
        raw=response,
    )


# ---------------------------------------------------------------------------
# Parameter adaptation
# ---------------------------------------------------------------------------

_EFFORT_ORDER = ("none", "minimal", "low", "medium", "high", "xhigh", "max")


def adapt_reasoning_effort(info: ModelInfo, effort: str | None) -> str | None:
    """Map a requested reasoning_effort to one the model accepts (None = omit)."""
    if effort is None:
        return None
    if info.reasoning_efforts is None:
        if info.known:  # model router: the router drops it if the selected model can't use it
            return effort
        _warn_once(
            (info.name, "effort-unknown"),
            "Model '%s' isn't in the registry; not sending reasoning_effort='%s'. "
            "Pass the model id as model_name (deployment names go in deployment=).",
            info.name, effort,
        )
        return None
    if not info.reasoning_efforts:
        logger.info("Model '%s' doesn't accept reasoning_effort; dropping it.", info.name)
        return None
    if effort in info.reasoning_efforts:
        return effort
    supported = [e for e in _EFFORT_ORDER if e in info.reasoning_efforts]
    if effort in ("none", "minimal"):
        # OpenAI GPT-6.2 guidance: if you used none or minimal, use low instead.
        mapped = "low" if "low" in supported else supported[0]
    elif effort in _EFFORT_ORDER:
        rank = _EFFORT_ORDER.index(effort)
        lower = [e for e in supported if _EFFORT_ORDER.index(e) <= rank]
        mapped = lower[-1] if lower else supported[0]
    else:
        mapped = info.default_effort or supported[0]
    _warn_once(
        (info.name, effort),
        "reasoning_effort='%s' isn't supported by '%s'; using '%s'.", effort, info.name, mapped,
    )
    return mapped


def _needs_reasoning_floor(info: ModelInfo, effort: str | None) -> bool:
    return info.is_reasoning and (effort or info.default_effort) != "none"


def effective_max_tokens(
    model_name: str,
    max_tokens: int,
    reasoning_effort: str | None = None,
    min_reasoning_tokens: int | None = None,
) -> int:
    """Token cap ``call_model`` would actually send for this model and effort.

    Applies the reasoning floor, then the model's documented max output.
    """
    floor = REASONING_MIN_OUTPUT_TOKENS if min_reasoning_tokens is None else min_reasoning_tokens
    info = get_model_info(model_name)
    effort = adapt_reasoning_effort(info, reasoning_effort)
    if floor and _needs_reasoning_floor(info, effort):
        max_tokens = max(max_tokens, floor)
    return clamp_to_model_max(info, max_tokens)


def clamp_to_model_max(info: ModelInfo, max_tokens: int) -> int:
    """Cap a token limit at the model's documented max output (if documented)."""
    if info.max_output_tokens is not None and max_tokens > info.max_output_tokens:
        return info.max_output_tokens
    return max_tokens


def _apply_model_max(info: ModelInfo, params: dict[str, Any]) -> None:
    for key in ("max_tokens", "max_completion_tokens", "max_output_tokens"):
        value = params.get(key)
        if isinstance(value, int):
            capped = clamp_to_model_max(info, value)
            if capped != value:
                _warn_once(
                    (info.name, "model-max"),
                    "Capping %s from %d to %d (documented max output of '%s').",
                    key, value, capped, info.name,
                )
                params[key] = capped


def _apply_reasoning_budget(
    info: ModelInfo, params: dict[str, Any], effort: str | None, floor: int
) -> None:
    """Raise small token caps on reasoning models so reasoning can't consume all output."""
    if not floor or not _needs_reasoning_floor(info, effort):
        return
    for key in ("max_tokens", "max_completion_tokens", "max_output_tokens"):
        value = params.get(key)
        if isinstance(value, int) and value < floor:
            _warn_once(
                (info.name, "budget"),
                "Raising %s from %d to %d for reasoning model '%s' (Learn: reserve at "
                "least 25,000 tokens for reasoning and output). Pass "
                "min_reasoning_tokens=0 to opt out.",
                key, value, floor, info.name,
            )
            params[key] = floor


_REPLAY_KEY = "_responses_output"


def _to_plain(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _to_plain(v) for k, v in obj.items() if v is not None}
    if isinstance(obj, (list, tuple)):
        return [_to_plain(v) for v in obj]
    if hasattr(obj, "model_dump"):
        return obj.model_dump(exclude_none=True)
    if hasattr(obj, "__dict__"):
        return {k: _to_plain(v) for k, v in vars(obj).items() if v is not None}
    return obj


def _message_to_dict(m: Any) -> dict[str, Any]:
    """Accept dicts, NormalizedResponse messages and SDK message objects."""
    if isinstance(m, dict):
        return m
    if isinstance(m, Message):
        d = m.to_dict()
        if m.output_items:
            d[_REPLAY_KEY] = m.output_items
        return d
    if hasattr(m, "model_dump"):
        return m.model_dump(exclude_none=True)
    raise TypeError(f"Unsupported message type: {type(m).__name__}")


def adapt_messages(info: ModelInfo, messages: list[Any]) -> list[dict[str, Any]]:
    """Normalize messages to dicts and use the 'developer' role for reasoning models.

    Never sends both a system and a developer message.
    """
    out = [_message_to_dict(m) for m in messages]
    if not info.uses_developer_role:
        return out
    return [{**m, "role": "developer"} if m.get("role") == "system" else m for m in out]


def _strip_replay(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: v for k, v in m.items() if k != _REPLAY_KEY} for m in messages]


def adapt_chat_params(info: ModelInfo, params: dict[str, Any]) -> dict[str, Any]:
    """Adapt Chat Completions parameters to what the model accepts."""
    params = dict(params)
    if "max_tokens" in params and info.uses_max_completion_tokens:
        params["max_completion_tokens"] = params.pop("max_tokens")
    if not info.sampling_params_supported:
        dropped = [p for p in SAMPLING_PARAMS if params.pop(p, None) is not None]
        if dropped:
            logger.debug("Dropped unsupported params for '%s': %s", info.name, dropped)
    return params


def _to_responses_tool(tool: dict[str, Any]) -> dict[str, Any]:
    if tool.get("type") == "function" and isinstance(tool.get("function"), dict):
        return {"type": "function", **tool["function"]}
    return tool


def _to_responses_tool_choice(choice: Any) -> Any:
    if isinstance(choice, dict) and isinstance(choice.get("function"), dict):
        return {"type": "function", "name": choice["function"].get("name")}
    return choice


def _to_responses_text_format(response_format: dict[str, Any]) -> dict[str, Any]:
    if response_format.get("type") == "json_schema" and "json_schema" in response_format:
        return {"type": "json_schema", **response_format["json_schema"]}
    return response_format


def _to_responses_content(content: Any) -> Any:
    if not isinstance(content, list):
        return content
    parts = []
    for part in content:
        ptype = part.get("type")
        if ptype == "text":
            parts.append({"type": "input_text", "text": part.get("text", "")})
        elif ptype == "image_url":
            url = part.get("image_url")
            url = url.get("url") if isinstance(url, dict) else url
            parts.append({"type": "input_image", "image_url": url})
        else:
            parts.append(part)
    return parts


def messages_to_responses_input(messages: list[Any]) -> list[dict[str, Any]]:
    """Convert Chat Completions messages to Responses API input items.

    Assistant messages returned by a previous Responses call (``Message`` with
    ``output_items``) are replayed as their original output items (reasoning,
    function_call, message), so reasoning carries across tool-calling turns
    without ``previous_response_id``. With ``store=False`` the reasoning items
    carry ``encrypted_content`` (returned by default), which is replayed as is.
    """
    items: list[dict[str, Any]] = []
    for m in (_message_to_dict(x) for x in messages):
        if m.get(_REPLAY_KEY):
            items.extend(_to_plain(item) for item in m[_REPLAY_KEY])
            continue
        role = m.get("role")
        if role == "tool":
            items.append({
                "type": "function_call_output",
                "call_id": m.get("tool_call_id"),
                "output": m.get("content") if isinstance(m.get("content"), str)
                else json.dumps(m.get("content")),
            })
            continue
        if role == "assistant" and m.get("tool_calls"):
            if m.get("content"):
                items.append({"role": "assistant", "content": m["content"]})
            for tc in m["tool_calls"]:
                fn = _get(tc, "function")
                items.append({
                    "type": "function_call",
                    "call_id": _get(tc, "id"),
                    "name": _get(fn, "name"),
                    "arguments": _get(fn, "arguments") or "{}",
                })
            continue
        items.append({"role": role, "content": _to_responses_content(m.get("content"))})
    return items


# Chat Completions params with no Responses equivalent (C2R mapping: seed → remove).
_RESPONSES_UNSUPPORTED = ("seed", "n", "stop", "logit_bias", "presence_penalty",
                          "frequency_penalty", "logprobs", "stream_options")


def build_responses_kwargs(
    info: ModelInfo,
    messages: list[dict[str, Any]],
    params: dict[str, Any],
    tools: list[dict[str, Any]] | None,
    reasoning_effort: str | None,
    verbosity: str | None,
) -> dict[str, Any]:
    """Map Chat-Completions-style arguments to ``client.responses.create`` kwargs."""
    params = dict(params)
    kwargs: dict[str, Any] = {"input": messages_to_responses_input(adapt_messages(info, messages))}

    for key in ("max_tokens", "max_completion_tokens"):
        if key in params:
            kwargs["max_output_tokens"] = params.pop(key)
    if "max_output_tokens" in params:
        kwargs["max_output_tokens"] = params.pop("max_output_tokens")

    text: dict[str, Any] = dict(params.pop("text", None) or {})
    response_format = params.pop("response_format", None)
    if response_format:
        text["format"] = _to_responses_text_format(response_format)
    if verbosity and (info.supports_verbosity or not info.known):
        text["verbosity"] = verbosity
    if text:
        kwargs["text"] = text

    reasoning: dict[str, Any] = dict(params.pop("reasoning", None) or {})
    if reasoning_effort:
        reasoning["effort"] = reasoning_effort
    if reasoning:
        kwargs["reasoning"] = reasoning

    if tools:
        kwargs["tools"] = [_to_responses_tool(t) for t in tools]
    if "tool_choice" in params:
        kwargs["tool_choice"] = _to_responses_tool_choice(params.pop("tool_choice"))

    if not info.sampling_params_supported:
        for p in SAMPLING_PARAMS:
            params.pop(p, None)
    for p in _RESPONSES_UNSUPPORTED:
        if params.pop(p, None) is not None:
            if p in ("stop", "n"):
                _warn_once((info.name, f"drop-{p}"),
                           "Dropped '%s': not supported by the Responses API.", p)
            else:
                logger.debug("Dropped '%s' (not supported by the Responses API).", p)

    kwargs.update(params)
    return kwargs


def _apply_routing_config(
    info: ModelInfo, kwargs: dict[str, Any], routing_config: dict[str, Any] | None
) -> None:
    """Per-request model router controls (preview): header + routing_config body."""
    if not routing_config:
        return
    if not info.is_router:
        logger.warning("routing_config ignored: '%s' isn't a model router model.", info.name)
        return
    kwargs["extra_headers"] = {**(kwargs.get("extra_headers") or {}), **ROUTER_CONTROLS_HEADER}
    kwargs["extra_body"] = {**(kwargs.get("extra_body") or {}), "routing_config": routing_config}


# ---------------------------------------------------------------------------
# call_model
# ---------------------------------------------------------------------------

def call_model(
    client: AzureOpenAI | OpenAI,
    model_name: str,
    messages: list[dict[str, Any]],
    deployment: str | None = None,
    *,
    tools: list[dict[str, Any]] | None = None,
    reasoning_effort: str | None = None,
    verbosity: str | None = None,
    routing_config: dict[str, Any] | None = None,
    api: ApiChoice = "auto",
    min_reasoning_tokens: int | None = REASONING_MIN_OUTPUT_TOKENS,
    **params: Any,
) -> Any:
    """
    Call a model with automatic parameter, message and API adaptation.

    Args:
        client: Client from ``create_client``.
        model_name: Model name used for capability lookup (e.g. "gpt-6.2-sol",
            "model-router", "auto"). Always pass the model, not the deployment
            name: custom deployment names (e.g. "mr-prod") aren't classified.
        messages: Chat Completions style messages. Assistant messages returned
            by ``call_model`` (``resp.choices[0].message``) can be appended
            directly; on the Responses path their output items (incl.
            reasoning) are replayed on the next turn.
        deployment: Deployment name sent to the API if different from ``model_name``.
        tools: Function tools in Chat Completions format (converted for Responses).
        reasoning_effort: none/minimal/low/medium/high/xhigh/max; mapped to the
            closest value the model accepts.
        verbosity: low/medium/high (GPT-5+ only; dropped otherwise).
        routing_config: Model router per-request controls (preview), e.g.
            ``{"mode": "cost"}``; adds the ``Foundry-Features`` header.
        api: "auto" (default) routes to the Responses API when
            ``needs_responses_api()`` is True; "chat" / "responses" force one.
        **params: Other Chat Completions parameters (max_tokens, temperature,
            response_format, tool_choice, ...). Unsupported ones are dropped.
        min_reasoning_tokens: Floor for the token cap on reasoning models when
            the effort isn't "none" (default 25,000, per Learn guidance).
            ``0`` or ``None`` disables it. See ``effective_max_tokens``.
            Token caps are always clamped to the model's documented max output
            (``ModelInfo.max_output_tokens``).

    Raises:
        NotImplementedError: ``stream=True`` on the Responses path.

    Returns:
        The Chat Completions response, or a ``NormalizedResponse`` with the same
        ``choices[0].message`` shape when the Responses API was used.
    """
    info = get_model_info(model_name)
    effort = adapt_reasoning_effort(info, reasoning_effort)
    params = dict(params)
    _apply_reasoning_budget(info, params, effort, min_reasoning_tokens or 0)
    _apply_model_max(info, params)

    use_responses = api == "responses" or (
        api == "auto" and needs_responses_api(model_name, bool(tools), effort)
    )
    target = deployment or model_name

    try:
        if use_responses:
            if params.get("stream"):
                raise NotImplementedError(
                    "stream=True isn't supported when call_model routes to the Responses "
                    "API; call client.responses.create(stream=True) directly."
                )
            kwargs = build_responses_kwargs(info, messages, params, tools, effort, verbosity)
            _apply_routing_config(info, kwargs, routing_config)
            logger.debug("Routing '%s' to the Responses API.", target)
            return _normalize_responses(client.responses.create(model=target, **kwargs))

        kwargs = adapt_chat_params(info, params)
        if tools:
            kwargs["tools"] = tools
        if effort:
            kwargs["reasoning_effort"] = effort
        if verbosity and (info.supports_verbosity or not info.known):
            kwargs["verbosity"] = verbosity
        _apply_routing_config(info, kwargs, routing_config)
        return client.chat.completions.create(
            model=target,
            messages=_strip_replay(adapt_messages(info, messages)),
            **kwargs,
        )
    except NotImplementedError:
        raise
    except Exception as e:
        _raise_actionable(e, target, model_name)
        raise


def _raise_actionable(e: Exception, target: str, model_name: str) -> None:
    """Re-raise HTTP errors (by status code) with an actionable message."""
    status = getattr(e, "status_code", None)
    if status is None:
        return
    headers = getattr(getattr(e, "response", None), "headers", None) or {}
    body = getattr(e, "body", None)
    detail = json.dumps(body) if isinstance(body, (dict, list)) else str(body or e)
    if status == 429 and headers.get("x-ms-budget-cause") == "budget_exceeded":
        raise RuntimeError(
            f"Request to '{target}' blocked by a Foundry cost control budget (HTTP 429, "
            f"x-ms-budget-cause: budget_exceeded). Raise or reset the budget."
        ) from e
    if status == 410:
        raise RuntimeError(
            f"Model behind '{target}' is retired (410 Gone). Move to the replacement "
            f"model; see get_model_info('{model_name}').replacement."
        ) from e
    if status == 404:
        if "DeploymentNotFound" in detail:
            env_var = DEPLOYMENT_ENV_VARS.get(
                get_model_info(model_name).name,
                model_name.upper().replace("-", "_").replace(".", "") + "_DEPLOYMENT",
            )
            raise RuntimeError(
                f"Deployment '{target}' not found. "
                f"Check your deployment name in Azure portal or .env file. "
                f"Available env vars: {env_var}"
            ) from e
        if "OperationNotFound" in detail or "Resource not found" in detail:
            raise RuntimeError(
                f"Route not found (404) for '{target}': the endpoint or gateway doesn't "
                f"expose this path. Check AZURE_OPENAI_ENDPOINT, or set AZURE_OPENAI_BASE_URL "
                f"to the gateway's v1 URL (used as-is, e.g. https://<apim>.azure-api.net/models/)."
            ) from e
        raise RuntimeError(
            f"Not found (404) for '{target}': check the deployment name and the endpoint "
            f"or gateway base URL. Details: {detail[:200]}"
        ) from e
    if status == 401:
        raise RuntimeError(
            f"Authentication failed for '{target}'. "
            f"Run 'az login' for Entra ID auth, or check your API key."
        ) from e
