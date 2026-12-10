"""Offline tests for parameter adaptation and API routing in src/clients.py."""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from openai import AzureOpenAI, OpenAI

import src.clients as clients
from src.clients import (
    REASONING_MIN_OUTPUT_TOKENS,
    adapt_chat_params,
    adapt_reasoning_effort,
    build_responses_kwargs,
    call_model,
    create_client,
    messages_to_responses_input,
)
from src.config import get_model_info

WEATHER_TOOL = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get weather for a location",
        "parameters": {
            "type": "object",
            "properties": {"location": {"type": "string"}},
            "required": ["location"],
        },
    },
}
MESSAGES = [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "Weather in Seattle?"},
]


def _responses_output(text: str = "", call: dict | None = None, status: str = "completed"):
    output = []
    if text:
        output.append(SimpleNamespace(
            type="message", content=[SimpleNamespace(type="output_text", text=text)]))
    if call:
        output.append(SimpleNamespace(type="function_call", **call))
    return SimpleNamespace(
        id="resp_1", model="gpt-6.2-sol", status=status, output=output,
        incomplete_details=None,
        usage=SimpleNamespace(input_tokens=10, output_tokens=5, total_tokens=15,
                              output_tokens_details=SimpleNamespace(reasoning_tokens=2)),
    )


# -- Parameter adaptation ---------------------------------------------------------

@pytest.mark.parametrize(
    "model, requested, expected",
    [
        ("gpt-6.2-sol", "none", "low"),
        ("gpt-6.2-sol", "minimal", "low"),
        ("gpt-6-luna", "none", "none"),
        ("gpt-5.4", "max", "xhigh"),
        ("gpt-5.1", "minimal", "low"),
        ("gpt-5-pro", "low", "high"),
        ("gpt-4.1", "high", None),
        ("gpt-chat-latest", "high", None),
        ("model-router", "high", "high"),
        ("gpt-6-luna", None, None),
    ],
)
def test_adapt_reasoning_effort(model, requested, expected):
    assert adapt_reasoning_effort(get_model_info(model), requested) == expected


def test_adapt_chat_params_legacy_keeps_max_tokens_and_temperature():
    out = adapt_chat_params(get_model_info("gpt-4o"), {"max_tokens": 100, "temperature": 0.0})
    assert out == {"max_tokens": 100, "temperature": 0.0}


def test_adapt_chat_params_v1_non_reasoning():
    out = adapt_chat_params(get_model_info("gpt-4.1"), {"max_tokens": 100, "temperature": 0.2})
    assert out == {"max_completion_tokens": 100, "temperature": 0.2}


def test_adapt_chat_params_reasoning_drops_sampling():
    out = adapt_chat_params(
        get_model_info("gpt-6-astra"),
        {"max_tokens": 100, "temperature": 0.0, "top_p": 1, "logprobs": True, "seed": 1},
    )
    assert out == {"max_completion_tokens": 100, "seed": 1}


def test_messages_to_responses_input_maps_tool_history_and_images():
    items = messages_to_responses_input([
        {"role": "user", "content": [
            {"type": "text", "text": "What is this?"},
            {"type": "image_url", "image_url": {"url": "https://contoso.com/a.png"}},
        ]},
        {"role": "assistant", "content": None, "tool_calls": [
            {"id": "call_1", "type": "function",
             "function": {"name": "get_weather", "arguments": '{"location": "Seattle"}'}},
        ]},
        {"role": "tool", "tool_call_id": "call_1", "content": '{"temp": "70 F"}'},
    ])
    assert items[0]["content"] == [
        {"type": "input_text", "text": "What is this?"},
        {"type": "input_image", "image_url": "https://contoso.com/a.png"},
    ]
    assert items[1] == {"type": "function_call", "call_id": "call_1", "name": "get_weather",
                        "arguments": '{"location": "Seattle"}'}
    assert items[2] == {"type": "function_call_output", "call_id": "call_1",
                        "output": '{"temp": "70 F"}'}


def test_build_responses_kwargs_mapping():
    kwargs = build_responses_kwargs(
        get_model_info("gpt-6.2-sol"),
        MESSAGES,
        {
            "max_completion_tokens": 30000,
            "temperature": 0.0,
            "seed": 42,
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "w", "schema": {"type": "object"}}},
            "tool_choice": {"type": "function", "function": {"name": "get_weather"}},
        },
        [WEATHER_TOOL],
        "high",
        "low",
    )
    assert kwargs["max_output_tokens"] == 30000
    assert kwargs["input"][0]["role"] == "developer"
    assert kwargs["text"] == {"format": {"type": "json_schema", "name": "w",
                                         "schema": {"type": "object"}}, "verbosity": "low"}
    assert kwargs["reasoning"] == {"effort": "high"}
    assert kwargs["tools"][0]["name"] == "get_weather"
    assert "function" not in kwargs["tools"][0]
    assert kwargs["tool_choice"] == {"type": "function", "name": "get_weather"}
    for dropped in ("temperature", "seed", "max_completion_tokens", "response_format"):
        assert dropped not in kwargs


# -- call_model routing -------------------------------------------------------------

def test_call_model_chat_path_for_gpt41_with_tools():
    client = MagicMock()
    call_model(client, "gpt-4.1", MESSAGES, tools=[WEATHER_TOOL], max_tokens=200, temperature=0.0)
    client.responses.create.assert_not_called()
    kwargs = client.chat.completions.create.call_args.kwargs
    assert kwargs["model"] == "gpt-4.1"
    assert kwargs["tools"] == [WEATHER_TOOL]
    assert kwargs["max_completion_tokens"] == 200
    assert kwargs["temperature"] == 0.0
    assert kwargs["messages"][0]["role"] == "system"


def test_call_model_chat_path_for_gpt6_luna_tools_effort_none():
    client = MagicMock()
    call_model(client, "gpt-6-luna", MESSAGES, deployment="luna-prod",
               tools=[WEATHER_TOOL], reasoning_effort="none", max_tokens=150, temperature=0.0)
    client.responses.create.assert_not_called()
    kwargs = client.chat.completions.create.call_args.kwargs
    assert kwargs["model"] == "luna-prod"
    assert kwargs["reasoning_effort"] == "none"
    assert kwargs["max_completion_tokens"] == 150  # effort none: no budget raise
    assert "temperature" not in kwargs
    assert kwargs["messages"][0]["role"] == "developer"


def test_call_model_routes_gpt62_sol_tools_to_responses():
    client = MagicMock()
    client.responses.create.return_value = _responses_output(
        call={"call_id": "call_9", "name": "get_weather",
              "arguments": json.dumps({"location": "Seattle"})})
    result = call_model(client, "gpt-6.2-sol", MESSAGES, tools=[WEATHER_TOOL],
                        max_tokens=1024, temperature=0.0)
    client.chat.completions.create.assert_not_called()
    kwargs = client.responses.create.call_args.kwargs
    assert kwargs["model"] == "gpt-6.2-sol"
    assert kwargs["tools"][0]["type"] == "function" and kwargs["tools"][0]["name"] == "get_weather"
    assert kwargs["max_output_tokens"] == REASONING_MIN_OUTPUT_TOKENS
    assert "temperature" not in kwargs
    choice = result.choices[0]
    assert choice.finish_reason == "tool_calls"
    assert choice.message.tool_calls[0].id == "call_9"
    assert choice.message.tool_calls[0].function.name == "get_weather"
    assert json.loads(choice.message.tool_calls[0].function.arguments) == {"location": "Seattle"}
    assert result.api == "responses"
    assert result.usage.prompt_tokens == 10 and result.usage.reasoning_tokens == 2


def test_call_model_responses_text_result_is_chat_compatible():
    client = MagicMock()
    client.responses.create.return_value = _responses_output(text="Hello")
    result = call_model(client, "gpt-6-luna", MESSAGES, reasoning_effort="max")
    assert client.responses.create.call_args.kwargs["reasoning"] == {"effort": "max"}
    assert result.choices[0].message.content == "Hello"
    assert result.choices[0].message.tool_calls is None
    assert result.choices[0].finish_reason == "stop"
    assert result.output_text == "Hello"


def test_call_model_incomplete_maps_to_length():
    client = MagicMock()
    resp = _responses_output(text="Partial", status="incomplete")
    resp.incomplete_details = SimpleNamespace(reason="max_output_tokens")
    client.responses.create.return_value = resp
    result = call_model(client, "gpt-6.2-sol", MESSAGES, api="responses")
    assert result.choices[0].finish_reason == "length"


def test_call_model_forced_chat():
    client = MagicMock()
    call_model(client, "gpt-6.2-sol", MESSAGES, api="chat")
    client.responses.create.assert_not_called()
    client.chat.completions.create.assert_called_once()


def test_call_model_model_router_routing_config():
    client = MagicMock()
    call_model(client, "model-router", MESSAGES, deployment="router-prod",
               temperature=0.3, routing_config={"mode": "cost"})
    kwargs = client.chat.completions.create.call_args.kwargs
    assert kwargs["model"] == "router-prod"
    assert kwargs["temperature"] == 0.3  # router drops it if the selected model can't use it
    assert kwargs["extra_headers"] == {"Foundry-Features": "ModelRouterControls=V1Preview"}
    assert kwargs["extra_body"] == {"routing_config": {"mode": "cost"}}


def test_call_model_auto_router():
    client = MagicMock()
    call_model(client, "auto", MESSAGES)
    assert client.chat.completions.create.call_args.kwargs["model"] == "auto"


def test_call_model_not_found_is_actionable():
    client = MagicMock()
    client.chat.completions.create.side_effect = _HttpError(
        "Error code: 404", {"error": {"code": "DeploymentNotFound"}})
    with pytest.raises(RuntimeError, match="GPT62_SOL_DEPLOYMENT"):
        call_model(client, "gpt-6.2-sol", MESSAGES)


def test_call_model_unknown_model_drops_sampling_and_routes_tools(caplog):
    client = MagicMock()
    client.responses.create.return_value = _responses_output(text="ok")
    call_model(client, "contoso-new-model", MESSAGES, tools=[WEATHER_TOOL], temperature=0.0)
    kwargs = client.responses.create.call_args.kwargs
    assert "temperature" not in kwargs
    assert kwargs["input"][0]["role"] == "system"


# -- create_client ----------------------------------------------------------------

@pytest.fixture
def fake_token(monkeypatch):
    scopes: list[str] = []

    def provider(scope=clients.CLASSIC_TOKEN_SCOPE):
        scopes.append(scope)
        return lambda: "fake-token"

    monkeypatch.setattr(clients, "_get_token_provider", provider)
    return scopes


def test_create_client_v1_uses_openai_with_v1_base_url(fake_token):
    client = create_client("gpt-6-luna", endpoint="https://contoso.openai.azure.com/")
    assert isinstance(client, OpenAI) and not isinstance(client, AzureOpenAI)
    assert str(client.base_url) == "https://contoso.openai.azure.com/openai/v1/"
    assert fake_token == [clients.V1_TOKEN_SCOPE]


def test_create_client_legacy_uses_azure_openai(fake_token):
    client = create_client("gpt-4o", endpoint="https://contoso.openai.azure.com/")
    assert isinstance(client, AzureOpenAI)
    assert fake_token == [clients.CLASSIC_TOKEN_SCOPE]


def test_create_client_auto_uses_foundry_resource_endpoint(fake_token, monkeypatch):
    monkeypatch.delenv("AZURE_OPENAI_ENDPOINT", raising=False)
    monkeypatch.setenv("FOUNDRY_RESOURCE_ENDPOINT", "https://contoso.services.ai.azure.com")
    client = create_client("auto")
    assert str(client.base_url) == "https://contoso.services.ai.azure.com/openai/v1/"


def test_create_client_api_key():
    client = create_client("gpt-6.2-sol", endpoint="https://contoso.openai.azure.com",
                           api_key="placeholder-key")
    assert isinstance(client, OpenAI)
    assert client.api_key == "placeholder-key"


# -- Gateway support (APIM) ----------------------------------------------------

def test_create_client_gateway_base_url_from_env(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_BASE_URL", "https://contoso-apim.azure-api.net/models/")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "gw-key")
    monkeypatch.delenv("AZURE_OPENAI_ENDPOINT", raising=False)
    client = create_client("gpt-6-luna")
    assert str(client.base_url) == "https://contoso-apim.azure-api.net/models/"
    assert client.api_key == "gw-key"
    assert client.default_headers["api-key"] == "gw-key"


def test_create_client_explicit_key_sends_api_key_header(monkeypatch):
    monkeypatch.delenv("AZURE_OPENAI_BASE_URL", raising=False)
    client = create_client("gpt-6.2-sol", endpoint="https://contoso.openai.azure.com",
                           api_key="k1", default_headers={"x-trace": "1"})
    assert client.default_headers["api-key"] == "k1"
    assert client.default_headers["x-trace"] == "1"


def test_create_client_without_gateway_keeps_entra(fake_token, monkeypatch):
    monkeypatch.delenv("AZURE_OPENAI_BASE_URL", raising=False)
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "ignored-without-gateway")
    client = create_client("gpt-6-luna", endpoint="https://contoso.openai.azure.com")
    assert "api-key" not in client.default_headers
    assert fake_token == [clients.V1_TOKEN_SCOPE]


class _HttpError(Exception):
    def __init__(self, msg, body):
        super().__init__(msg)
        self.status_code = 404
        self.body = body


def test_gateway_route_not_found_is_not_deployment_not_found():
    client = MagicMock()
    client.chat.completions.create.side_effect = _HttpError(
        "Error code: 404 - Resource not found", {"statusCode": 404, "message": "Resource not found"})
    with pytest.raises(RuntimeError, match="Route not found.*AZURE_OPENAI_BASE_URL"):
        call_model(client, "gpt-6-luna", MESSAGES)


def test_deployment_not_found_from_body():
    client = MagicMock()
    client.chat.completions.create.side_effect = _HttpError(
        "Error code: 404", {"error": {"code": "DeploymentNotFound", "message": "Resource not found"}})
    with pytest.raises(RuntimeError, match="Deployment 'gpt-6-luna' not found"):
        call_model(client, "gpt-6-luna", MESSAGES)


def test_classification_uses_model_name_not_deployment():
    client = MagicMock()
    call_model(client, "model-router", MESSAGES, deployment="mr-prod", temperature=0.2)
    kwargs = client.chat.completions.create.call_args.kwargs
    assert kwargs["model"] == "mr-prod"
    assert kwargs["temperature"] == 0.2  # classified as model-router, not unknown


@pytest.mark.parametrize("model", ["gpt-6.2-sol", "gpt-6-astra"])
def test_effort_none_never_sent_where_live_rejected(model):
    # Live smoke test: these models reject reasoning_effort="none" on Chat Completions.
    client = MagicMock()
    call_model(client, model, MESSAGES, reasoning_effort="none", temperature=0.0)
    kwargs = client.chat.completions.create.call_args.kwargs
    assert kwargs["reasoning_effort"] == "low"
    assert "temperature" not in kwargs


# -- Review follow-ups -------------------------------------------------------------

def _fc_item(call_id="call_1"):
    return SimpleNamespace(type="function_call", id="fc_1", call_id=call_id,
                           name="get_weather", arguments='{"location": "Seattle"}',
                           status="completed")


def test_two_turn_tool_loop_on_responses_path_replays_reasoning():
    client = MagicMock()
    reasoning = SimpleNamespace(type="reasoning", id="rs_1", summary=[],
                                encrypted_content="ENC")
    first = _responses_output()
    first.output = [reasoning, _fc_item()]
    client.responses.create.side_effect = [first, _responses_output(text="70 F in Seattle")]

    msgs = list(MESSAGES)
    resp = call_model(client, "gpt-6.2-sol", msgs, tools=[WEATHER_TOOL], store=False)
    msgs.append(resp.choices[0].message)
    for tc in resp.choices[0].message.tool_calls:
        msgs.append({"role": "tool", "tool_call_id": tc.id, "content": '{"temp": "70 F"}'})
    final = call_model(client, "gpt-6.2-sol", msgs, tools=[WEATHER_TOOL], store=False)

    assert final.choices[0].message.content == "70 F in Seattle"
    second_input = client.responses.create.call_args_list[1].kwargs["input"]
    assert second_input[2] == {"type": "reasoning", "id": "rs_1", "summary": [],
                               "encrypted_content": "ENC"}
    assert second_input[3]["type"] == "function_call" and second_input[3]["call_id"] == "call_1"
    assert second_input[4] == {"type": "function_call_output", "call_id": "call_1",
                               "output": '{"temp": "70 F"}'}
    assert client.responses.create.call_args_list[1].kwargs["store"] is False


def test_normalized_message_on_chat_path_becomes_dict():
    client = MagicMock()
    msg = clients.Message(content=None, tool_calls=[clients.ToolCall(
        id="call_1", function=clients.FunctionCall("get_weather", "{}"))],
        output_items=[_fc_item()])
    call_model(client, "gpt-4.1", [*MESSAGES, msg,
               {"role": "tool", "tool_call_id": "call_1", "content": "{}"}], tools=[WEATHER_TOOL])
    sent = client.chat.completions.create.call_args.kwargs["messages"]
    assert sent[2] == {"role": "assistant", "content": None, "tool_calls": [
        {"id": "call_1", "type": "function", "function": {"name": "get_weather", "arguments": "{}"}}]}


def test_sdk_message_object_is_accepted():
    from openai.types.chat import ChatCompletionMessage

    client = MagicMock()
    sdk_msg = ChatCompletionMessage(role="assistant", content="Hi")
    call_model(client, "gpt-4.1", [*MESSAGES, sdk_msg])
    assert client.chat.completions.create.call_args.kwargs["messages"][2] == {
        "role": "assistant", "content": "Hi"}


def test_unknown_model_never_gets_reasoning_effort():
    client = MagicMock()
    call_model(client, "judge-prod", MESSAGES, reasoning_effort="none")
    assert "reasoning_effort" not in client.chat.completions.create.call_args.kwargs


@pytest.mark.parametrize("model", ["gpt-4.1", "gpt-4o"])
def test_non_reasoning_model_never_gets_reasoning_effort(model):
    client = MagicMock()
    call_model(client, model, MESSAGES, reasoning_effort="none")
    assert "reasoning_effort" not in client.chat.completions.create.call_args.kwargs


def test_reasoning_floor_opt_out_and_effective_cap():
    client = MagicMock()
    call_model(client, "gpt-6-luna", MESSAGES, max_tokens=300, min_reasoning_tokens=0)
    assert client.chat.completions.create.call_args.kwargs["max_completion_tokens"] == 300
    assert clients.effective_max_tokens("gpt-6.2-sol", 300) == REASONING_MIN_OUTPUT_TOKENS
    assert clients.effective_max_tokens("gpt-6-luna", 300, "none") == 300
    assert clients.effective_max_tokens("gpt-4.1", 300) == 300


def test_stream_on_responses_path_raises():
    with pytest.raises(NotImplementedError):
        call_model(MagicMock(), "gpt-6.2-sol", MESSAGES, tools=[WEATHER_TOOL], stream=True)


def test_dropping_stop_warns(caplog):
    client = MagicMock()
    client.responses.create.return_value = _responses_output(text="ok")
    with caplog.at_level("WARNING", logger="src.clients"):
        call_model(client, "gpt-6.1-sol", MESSAGES, tools=[WEATHER_TOOL], stop=["\n"])
    assert "stop" not in client.responses.create.call_args.kwargs
    assert "Dropped 'stop'" in caplog.text


def test_usage_keeps_cached_tokens():
    resp = _responses_output(text="ok")
    resp.usage.input_tokens_details = SimpleNamespace(cached_tokens=7)
    client = MagicMock()
    client.responses.create.return_value = resp
    assert call_model(client, "gpt-6.2-sol", MESSAGES, api="responses").usage.cached_tokens == 7


def test_errors_without_status_code_are_not_rewritten():
    client = MagicMock()
    client.chat.completions.create.side_effect = ValueError("value 404 in payload")
    with pytest.raises(ValueError):
        call_model(client, "gpt-4.1", MESSAGES)


def test_generic_404_is_not_called_deployment_not_found():
    client = MagicMock()
    client.chat.completions.create.side_effect = _HttpError("Error code: 404", {"error": {}})
    with pytest.raises(RuntimeError, match=r"^Not found \(404\)"):
        call_model(client, "gpt-4.1", MESSAGES)


def test_call_model_clamps_to_documented_max_output():
    client = MagicMock()
    call_model(client, "gpt-4o-2024-11-20", MESSAGES, max_tokens=25_000)
    assert client.chat.completions.create.call_args.kwargs["max_tokens"] == 16_384
    assert clients.effective_max_tokens("gpt-4o", 25_000) == 4_096
    assert clients.effective_max_tokens("gpt-6.2-sol", 300_000) == 128_000
    assert clients.effective_max_tokens("model-router", 300_000) == 300_000  # undocumented


def test_usage_keeps_cache_write_tokens():
    resp = _responses_output(text="ok")
    resp.usage.input_tokens_details = SimpleNamespace(cached_tokens=1, cache_write_tokens=9)
    client = MagicMock()
    client.responses.create.return_value = resp
    assert call_model(client, "gpt-6.2-sol", MESSAGES, api="responses").usage.cache_write_tokens == 9
