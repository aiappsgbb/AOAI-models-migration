# Migrating from Chat Completions to the Responses API

> Last verified: December 2026

> **⚠️ Important:** Some newer models **can't call tools on Chat Completions at all**. If you upgrade to gpt-6-astra, gpt-6.1-sol, gpt-6.2-astra or gpt-6.2-sol and your app uses function tools, you must move those calls to the Responses API ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).

"Chat Completions remains supported, but Responses is designed to handle more of the patterns developers now build into AI apps" ([Migrate from Chat Completions to Responses](https://learn.microsoft.com/azure/developer/ai/how-to/azure-openai-to-responses), 2026-06-01). This guide shows when you have to migrate, how the parameters map and how to handle tools and conversation state. For the model-specific parameter rules, see [API Changes](api-changes-by-model.md).

> **💡 Tip:** Microsoft publishes an agent skill for an agent-assisted migration: [Azure OpenAI To Responses Agent Skill](https://github.com/Azure-Samples/azure-openai-to-responses) ([source](https://learn.microsoft.com/azure/developer/ai/how-to/azure-openai-to-responses)).

---

## When You Must Migrate

```mermaid
flowchart TD
    A[Request to an Azure OpenAI model] --> B{"Sends function tools?"}
    B -- No --> F{"Needs reasoning_effort max<br/>or reasoning.mode?"}
    B -- Yes --> C{"Target model"}
    C -- "gpt-6-astra, gpt-6.1-sol,<br/>gpt-6.2-astra, gpt-6.2-sol" --> R["Responses API required"]
    C -- "gpt-6-sol, gpt-6-luna,<br/>gpt-6.1-terra" --> D{"reasoning_effort none?"}
    D -- Yes --> K["Chat Completions works"]
    D -- No --> R
    C -- "gpt-5.6-*" --> E{"reasoning_effort<br/>omitted or none?"}
    E -- Yes --> K
    E -- No --> R
    C -- "Older models" --> K
    F -- Yes --> R
    F -- No --> K2["Chat Completions works;<br/>Responses recommended"]
```

| Situation | Chat Completions | Source |
|---|---|---|
| Tools on gpt-6-astra, gpt-6.1-sol, gpt-6.2-astra, gpt-6.2-sol | **Fails** on every request with tools | [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) |
| Tools on gpt-6-sol, gpt-6-luna, gpt-6.1-terra | Works only with `reasoning_effort: "none"` | [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) |
| Tools on gpt-5.6 | Works when effort is omitted or `none` | [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) |
| `reasoning_effort: "max"` | Not available: "max works only with GPT-6 or GPT-5.6 models and the Responses API" | [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) |
| `reasoning.mode` (`standard` / `pro`) | Responses only | [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) |
| Assistants API | Sunset 2026-08-26; use Foundry Agents and Responses | [Navigate from classic](https://learn.microsoft.com/azure/foundry/how-to/navigate-from-classic) |
| Hosted-agent optimization (Agent Optimizer) | "Hosted-agent optimization requires the Responses protocol." | [Agent Optimizer](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview) |

> **💡 Tip:** This repo's `call_model()` in [`src/clients.py`](../src/clients.py) routes to the Responses API automatically when the model requires it; the capability lookup is in [`src/config.py`](../src/config.py) (`needs_responses_api()`, `get_model_info()`). You can still call `client.responses.create()` directly as shown below.

---

## Parameter Mapping

From [Migrate from Chat Completions to Responses](https://learn.microsoft.com/azure/developer/ai/how-to/azure-openai-to-responses):

| Chat Completions | Responses API | Notes |
|---|---|---|
| `client.chat.completions.create(...)` | `client.responses.create(...)` | Same v1 `OpenAI` client |
| `messages` | `input` | A string or a list of items |
| `max_tokens` / `max_completion_tokens` | `max_output_tokens` | "Rename to max_output_tokens" |
| `response_format` | `text.format` | "Move to text.format" |
| `choices[0].message.content` | `output_text` | Convenience property on the response |
| messages with role `tool` | `function_call_output` items | Linked by `call_id` |
| `seed` | — | "Remove." |
| content type `text` / `image_url` | `input_text` / `input_image` | |
| `reasoning_effort` | `reasoning={"effort": ...}` | Plus `reasoning.context` and `reasoning.mode` ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)) |

### Before and After (illustrative)

The snippets below are illustrative (not copied from an official page). They use the v1 client from [API Changes](api-changes-by-model.md#client-configuration).

**Chat Completions:**

```python
completion = client.chat.completions.create(
    model="YOUR_DEPLOYMENT",
    messages=[
        {"role": "developer", "content": "Answer in one sentence."},
        {"role": "user", "content": "What is retrieval-augmented generation?"},
    ],
    max_completion_tokens=2000,
)
print(completion.choices[0].message.content)
```

**Responses API:**

```python
response = client.responses.create(
    model="YOUR_DEPLOYMENT",
    input=[
        {"role": "developer", "content": "Answer in one sentence."},
        {"role": "user", "content": "What is retrieval-augmented generation?"},
    ],
    max_output_tokens=2000,
)
print(response.output_text)
```

### Structured Outputs

`response_format` moves to `text.format`. Illustrative:

```python
response = client.responses.create(
    model="YOUR_DEPLOYMENT",
    input="Extract the city and country from: 'Contoso opened an office in Lisbon, Portugal.'",
    text={
        "format": {
            "type": "json_schema",
            "name": "location",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "city": {"type": "string"},
                    "country": {"type": "string"},
                },
                "required": ["city", "country"],
                "additionalProperties": False,
            },
        }
    },
)
print(response.output_text)
```

---

## Tools and Function Results

Official sample from the [Responses API how-to](https://learn.microsoft.com/azure/foundry/openai/how-to/responses) (2026-08-18). It uses an API key; for Entra ID, build the client as in [API Changes](api-changes-by-model.md#client-configuration).

```python
import os
import json
from openai import OpenAI

client = OpenAI(
    base_url="https://YOUR-RESOURCE-NAME.openai.azure.com/openai/v1/",
    api_key=os.getenv("AZURE_OPENAI_API_KEY")
)

response = client.responses.create(
    model="MODEL_NAME",
    tools=[
        {
            "type": "function",
            "name": "get_weather",
            "description": "Get weather for a location",
            "parameters": {
                "type": "object",
                "properties": {"location": {"type": "string"}},
                "required": ["location"],
            },
        }
    ],
    input="What is the weather in San Francisco?",
)

tool_outputs = []
for item in response.output:
    if item.type == "function_call" and item.name == "get_weather":
        args = json.loads(item.arguments)
        weather = {"location": args["location"], "temperature": "70 F"}
        tool_outputs.append(
            {
                "type": "function_call_output",
                "call_id": item.call_id,
                "output": json.dumps(weather),
            }
        )

final_response = client.responses.create(
    model="MODEL_NAME",
    previous_response_id=response.id,
    input=tool_outputs,
)

print(final_response.output_text)
```

What changes compared with Chat Completions, as the sample shows:

- The tool definition is flat: `name`, `description` and `parameters` sit next to `"type": "function"` instead of inside a nested `function` object.
- Tool calls arrive as `function_call` items in `response.output` (with `call_id`, `name`, `arguments`), not in `choices[0].message.tool_calls`.
- You return results as `function_call_output` items with the matching `call_id`, not as `role: "tool"` messages.

---

## Conversation State

With reasoning models and function calls, the model's **reasoning items** must travel with the conversation. [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) documents two options:

| Option | How | When |
|---|---|---|
| **Server-side state** | Pass `previous_response_id=response.id` on the next call (as in the sample above) | Simplest; the service keeps the prior items |
| **Stateless** | Send `store=False` and replay the output items yourself in `input` | You keep the history client-side. "In stateless mode, reasoning items … include an encrypted_content property by default." |

Illustrative stateless loop:

```python
history = [{"role": "user", "content": "What is the weather in San Francisco?"}]

response = client.responses.create(
    model="YOUR_DEPLOYMENT",
    input=history,
    tools=tools,
    store=False,
)

# Replay every output item, including reasoning items with encrypted_content.
history += response.output
history += run_tools(response.output)  # your code: returns function_call_output items

final = client.responses.create(
    model="YOUR_DEPLOYMENT",
    input=history,
    tools=tools,
    store=False,
)
```

> **⚠️ Important:** On GPT-5.6 and GPT-6, `reasoning.context` defaults to `all_turns`, which carries earlier reasoning into later turns. "If you upgrade an existing workload to a GPT-5.6 model, expect higher token consumption on multi-turn conversations even when your code doesn't change." Set `reasoning={"context": "current_turn"}` to keep the earlier behavior ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).

> **📝 Note:** Stored completions (a Chat Completions feature) retired on 2026-10-15 ([stored completions retirement](https://learn.microsoft.com/azure/foundry-classic/openai/how-to/stored-completions-retirement)). This is separate from the `store` parameter of the Responses API.

### `store` and Data Retention

- Stored responses: "By default, response data is retained for 30 days." You can delete a stored response by ID ([Responses API](https://learn.microsoft.com/azure/foundry/openai/how-to/responses)). `previous_response_id` and background mode ("Background mode requires store=true") depend on stored responses.
- `store=false` (stateless): your application keeps the output items, including encrypted reasoning items, and replays them; "Don't use previous_response_id for an unstored response." "Setting store=false isn't a blanket guarantee of zero retention across every service process"; see [Data, privacy, and security for Azure OpenAI](https://learn.microsoft.com/azure/foundry/responsible-ai/openai/data-privacy) ([Responses API](https://learn.microsoft.com/azure/foundry/openai/how-to/responses)).
- Default: "By default, response data is retained for 30 days" ([Responses API](https://learn.microsoft.com/azure/foundry/openai/how-to/responses)), so a migrated call stores responses unless you send `store=False`. Decide this per workload and set it explicitly.

### Switching Models Mid-Conversation (Canary, Rollback)

A canary or a rollback can move an ongoing conversation to a different model. What's documented:

- Learn: `reasoning.context` "renders available, **compatible** reasoning items from earlier turns", and "replaying an item makes compatible reasoning available" ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning), [Responses API](https://learn.microsoft.com/azure/foundry/openai/how-to/responses)). Which items are compatible across models isn't documented.
- OpenAI: "Starting with GPT-6.2, the Responses API drops reasoning items after … certain model changes (including downgrades) … When the model loses access to reasoning items, answer quality can decline and the model may use more tokens to repeat earlier work" ([OpenAI GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model)).
- Gateways: "If you route through Azure API Management, validate encrypted reasoning replay across your configured backends before relying on it. If the service returns `invalid_encrypted_content`, inspect the error and the resource routing" ([Responses API](https://learn.microsoft.com/azure/foundry/openai/how-to/responses)).

> **⚠️ Important:** Cross-model reuse of `previous_response_id` or encrypted reasoning items is **not documented**: test it before relying on it. The safer default is to keep each conversation on one model (sticky routing per conversation) and switch models at conversation boundaries.

### Behind an AI Gateway (APIM)

With `api="auto"`, `call_model()` sends tool calls for models that need it to `/openai/v1/responses`. If your gateway (for example API Management) exposes only `chat/completions`, those GPT-6.x tool calls fail with **404**, and `call_model()` reports a route-not-found error. Expose the Responses path on the gateway and point the client at the gateway's v1 URL with `AZURE_OPENAI_BASE_URL` (used as-is, for example `https://YOUR-GATEWAY.azure-api.net/models/`); see [`src/clients.py`](../src/clients.py) and [Getting Started](getting-started.md#3-configure-environment-variables).

### Agent Frameworks and SDKs

If an agent framework makes the calls, the migration happens in the framework's client choice, not in your `create()` calls:

- **Microsoft Agent Framework** has a Responses client (recommended; hosted tools) and a Chat Completion client ([Agent Framework: Azure OpenAI](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/azure-openai)). In Python, "Use OpenAIChatClient for the Responses API"; `OpenAIChatCompletionClient` is the Chat Completions one ([Agent Framework OpenAI provider](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/openai)).
- **Conversation state maps to the options above.** Agent Framework keeps history locally in the session (the stateless pattern) or service-managed, where the session holds a `resp_*` ID used as `previous_response_id` or a `conv_*` conversation ID ([session](https://learn.microsoft.com/agent-framework/concepts/agents/conversations/session)). Restore a session only "with the same agent/provider configuration that created it" ([storage](https://learn.microsoft.com/agent-framework/concepts/agents/conversations/storage)).
- **Tool calling on GPT-6.x** needs the Responses client for the models in [When You Must Migrate](#when-you-must-migrate).

Details and a checklist: [Migrating Multi-Step Apps — Agent Frameworks](migrating-multi-step-apps.md#agent-frameworks-client-type-and-conversation-state).

---

## Response Handling Checklist

From [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) unless noted:

- [ ] **Check `status`** on every response; handle `incomplete`. "reserve at least 25,000 tokens for reasoning and output".
- [ ] **Use `phase`** (`commentary` / `final_answer`) with gpt-5.5 and gpt-5.4: "omitting it can cause the model to treat a preamble as the final answer and stop early".
- [ ] **Don't send both** a developer and a system message in one request.
- [ ] **Read text with `output_text`**, not `choices[0]`.
- [ ] **Remove `seed`** ([Chat Completions → Responses](https://learn.microsoft.com/azure/developer/ai/how-to/azure-openai-to-responses)).

### GPT-6.2 Specifics

From the [OpenAI GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model) (OpenAI API documentation; page shows no date):

- "GPT-6.2 Astra and GPT-6.2 Sol support Chat Completions, but tool calling requires Responses."
- Put stable instructions in a `developer` message at the start of `input`. "Models starting with GPT-6.2 append top-level instructions after input in the Responses API."
- GPT-6.2 drops reasoning items after prefix edits.
- Replace `prompt_cache_retention` with `prompt_cache_options.ttl` (`"30m"`); on Azure Standard deployments you can opt in to `"12h"` ([GPT-6.2 announcement](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/gpt-6-2-astra-and-gpt-6-2-sol-now-generally-available-in-microsoft-foundry/4574122)).
- Output is more concise: revisit "be concise" instructions.
- Full prompt checklist (verbosity, no step-by-step scaffolding, cache after a switch): [Migration Paths](migration-paths.md#prompt-migration-checklist).

### Streaming

> **📝 Note:** Streaming on the Responses API isn't covered by the sources verified for this update. Check the [Responses API how-to](https://learn.microsoft.com/azure/foundry/openai/how-to/responses) before you migrate streaming code.

---

## Responses API with Model Router

Model router accepts Responses (`/openai/v1/responses`) and Chat Completions on resource and project endpoints ([model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router)).

> **📝 Note:** [Learn](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router) lists Responses as supported for model router; the [Ignite 2026 devblog](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) calls it preview — test before relying on it. See [Model Router](model-router.md).

With model router, a multi-turn conversation can move between models unless you use session affinity (preview): "a later turn can then go to a different model, which can't reuse the earlier model's prompt cache and might answer in a different style". The router recognizes a conversation from a session ID, the Responses conversation ID or `previous_response_id` ([session affinity](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-session-affinity)).

## Next Steps

- **[API Changes](api-changes-by-model.md)**: per-model parameters and the tools matrix
- **[Upgrade Paths](migration-paths.md)**: choose a target model
- **[Migrating Multi-Step Apps](migrating-multi-step-apps.md)**: pipelines and agents
- **[Evaluation Guide](evaluation-guide.md)**: compare old and new before rollout
