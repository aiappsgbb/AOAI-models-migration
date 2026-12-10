---
name: aoai-model-migration
description: >
  Upgrade Azure OpenAI / Foundry apps from any older model (GPT-4o, GPT-4.1,
  GPT-5.x, o-series, *-chat) to GPT-5.5, GPT-5.6, GPT-6.x or model router: v1
  OpenAI client and Entra scope, capability registry, parameter adaptation,
  tools-on-Chat-Completions breaking change, Responses API migration, Agent
  Framework client type and conversation state, prompt adjustments.
  USE FOR: migrate model, upgrade model, switch model, GPT-4o replacement,
  o-series replacement, GPT-5.6, GPT-6, gpt-6.2, gpt-6-luna, Responses API,
  tools fail on Chat Completions, AzureOpenAI to OpenAI client, v1 API, Entra
  scope, max_completion_tokens, reasoning_effort, developer role, model router,
  model="auto", call_model, Agent Framework, previous_response_id.
  DO NOT USE FOR: retirement dates or lifecycle planning (use aoai-model-lifecycle),
  evaluation, rubric, judge or Agent Optimizer (use aoai-migration-evaluation),
  phased rollout plans (use aoai-migration-plan).
---

# Azure OpenAI Model Upgrade Skill

> Last verified: December 2026

> **⚠️ Important:** Models, parameters and dates change often. The authoritative pages are the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule), [reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) and the [v1 API lifecycle](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle). Where official sources disagree, this skill states both and leaves the point open: never fill the gap by inference.

## Purpose

Guide code-level upgrades between Azure OpenAI model families: pick a target, switch to the v1 client, adapt parameters per model, move tool calls to the Responses API where required, or replace a pinned model with model router. Scope is any upgrade, not only GPT-4o.

## When to Use

- Upgrading GPT-4o / GPT-4.1 / GPT-5.x / o-series / `*-chat` code to GPT-5.5, GPT-5.6 or GPT-6.x
- Function tools started failing after a model switch (GPT-6.x on Chat Completions)
- Migrating Chat Completions code to the Responses API
- Setting `reasoning_effort`, `max_completion_tokens` / `max_output_tokens`, roles, sampling parameters
- Evaluating model router (deployment or `model="auto"`) as the target instead of one model

## 1. Choose the Target

Full matrix and decision tree: [`docs/migration-paths.md`](../../../docs/migration-paths.md). Dates: [`docs/retirement-timeline.md`](../../../docs/retirement-timeline.md).

| Current model | Official replacement | Notes |
|---|---|---|
| `gpt-4o` 2024-05-13 | `gpt-5.1` | Global Standard / Data Zone Standard auto-upgrade on 2027-01-14; Provisioned isn't auto-upgraded; the shared date "doesn't imply automatic upgrades for Global Batch". ⚠️ Runway trap below |
| `gpt-4o` 2024-08-06, 2024-11-20 | `gpt-5.1` | Retire 2027-04-14. Auto-upgrade only "where supported" (not listed per deployment type); Provisioned isn't auto-upgraded. ⚠️ Runway trap below |
| `gpt-4o-mini`, `gpt-4.1` family | none listed | Retire 2027-04-14; choose by evaluation |
| `o1`, `o1-pro`, `o3`, `o3-pro`, `o3-deep-research` | `gpt-5.6-sol` ⁴ | Retirement date 2026-11-19 has passed |
| `o3-mini`, `o4-mini` | `gpt-5.6-terra` ⁴ | Retirement date 2026-11-19 has passed |
| `gpt-5-chat` … `gpt-5.3-chat` | `gpt-chat-latest` (Preview) | Retired 2026-06-29 |
| GPT-5.x, GPT-6.x | none listed | Pick by capability and runway |

⁴ gpt-5.6 isn't offered for Batch or Regional Standard; suggested (untested) starting points: Global/US DZ Batch → `gpt-5.4`/`gpt-5.4-mini`, EU DZ Batch → `gpt-4.1`/`gpt-4.1-mini`, Regional Standard → `gpt-5.1`, Provisioned → check availability.

> **⚠️ gpt-5.1 runway trap:** gpt-5.1 retires **2027-07-13**. gpt-4o 2024-05-13 auto-upgrades to it on 2027-01-14, so a second migration follows about 6 months later (about 3 months for 2024-08-06 / 2024-11-20 moved at 2027-04-14; same end date for the Regional Standard suggestion). Recommend a longer-runway target (for example `gpt-6-luna` or `gpt-6-sol`, 2028-03-11); use gpt-5.1 only as a planned bridge.

Quick guidance (each one ends in an evaluation, see `aoai-migration-evaluation`):

- **GPT-4.x, minimal behavior change:** `gpt-6-luna` with `reasoning_effort: "none"` (OpenAI: "Most GPT-4.x use cases are expected to migrate with this setting"); `gpt-5.1` (defaults to `none`) only as a bridge (retires 2027-07-13). For **Provisioned**, check Luna first: the GPT-6 announcement lists Provisioned for Astra and Sol only, while the PTU sizing page lists gpt-6-luna (sources disagree).
- **Tools on Chat Completions, no API migration yet:** `gpt-5.6-*` (effort omitted or `none`), or `gpt-6-sol` / `gpt-6-luna` / `gpt-6.1-terra` with `none`.
- **Longest documented runway:** `gpt-6-sol`, `gpt-6-luna`, `gpt-6.1-sol` (2028-03-11). `gpt-6.1-terra` retires earlier (2027-10-26). `gpt-6.2-*` retirement isn't in the schedule yet.
- **Mixed workload, don't want to pin:** model router (section 7).
- The Astra / Sol / Luna / Terra suffixes have **no documented positioning**; choose by your own evaluation results.

> **⚠️ Important:** Never target a model whose retirement date has passed (o-series, codex-mini, `*-chat`), even if a catalog page still lists it. Whether the o-series retirement took effect is **not documented**.

## 2. Client and Authentication (v1 API)

Use the standard `OpenAI()` client with `base_url` ending in `/openai/v1/`; "api-version is no longer a required parameter with the v1 GA API". `OpenAI()` refreshes Entra tokens itself: pass the token **provider** (callable) as `api_key`, not a token string. `AzureOpenAI` is legacy only.

```python
from openai import OpenAI
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

token_provider = get_bearer_token_provider(
    DefaultAzureCredential(), "https://ai.azure.com/.default"
)
client = OpenAI(
    base_url="https://YOUR-RESOURCE-NAME.openai.azure.com/openai/v1/",
    api_key=token_provider,
)
```

> **📝 Note — Entra scope conflict:** `https://ai.azure.com/.default` is used by the v1 lifecycle, supported-languages, reasoning SDK samples and the model router quickstart; `https://cognitiveservices.azure.com/.default` still appears in the "navigate from classic" sample and the reasoning page's REST prerequisite. Keep the scope configurable and test it on your resource. In this repo: `V1_TOKEN_SCOPE` / `CLASSIC_TOKEN_SCOPE` in `src/clients.py`, override with `AZURE_OPENAI_TOKEN_SCOPE`.

- **Roles:** Cognitive Services OpenAI User (v1 page); model router needs **Foundry User** (previously Azure AI User).
- **Preview features** use feature headers, not a preview `api-version`.
- **Retired surfaces to remove:** `azure-ai-inference` (retired 2026-08-26, move to `openai`), Assistants API (sunset 2026-08-26, use Foundry Agents + Responses), stored completions (retired 2026-10-15).

## 3. Capability Registry (this repo)

`src/config.py` describes every known model in `MODEL_REGISTRY` as a `ModelInfo` (v1 or classic, reasoning, allowed `reasoning_efforts`, `default_effort`, `tools_on_chat_completions` = `yes` / `effort_none_only` / `no`, `sampling_params_supported`, lifecycle, `retirement_date`, `replacement`, `is_router`).

```python
from src.config import get_model_info, needs_responses_api

info = get_model_info("gpt-6.2-sol-2026-11-17")   # version suffix resolved
info.reasoning_efforts            # ('low', 'medium', 'high', 'xhigh', 'max')
info.tools_on_chat_completions    # 'no'
needs_responses_api("gpt-6-luna", has_tools=True, reasoning_effort="medium")  # True
needs_responses_api("gpt-6-luna", has_tools=True, reasoning_effort="none")    # False
```

- Unknown models get safe defaults (v1 client, no sampling parameters, tools via Responses) and a warning: add new models to `MODEL_REGISTRY` from the official pages.
- Other helpers: `is_v1()`, `is_reasoning()`, `is_o_series()`, `uses_developer_role()`, `is_router()`, `load_config()` (deployment env vars such as `GPT6_LUNA_DEPLOYMENT`, `GPT62_SOL_DEPLOYMENT`, `MODEL_ROUTER_DEPLOYMENT`).

`src/clients.py`:

```python
from src.clients import create_client, call_model

client = create_client("gpt-6.2-sol")          # OpenAI v1 + Entra by default
resp = call_model(client, "gpt-6.2-sol", messages,
                  deployment="my-gpt62-sol",   # optional
                  tools=tools,                 # Chat Completions format
                  reasoning_effort="medium",
                  max_tokens=30000)
print(resp.choices[0].message.content)
```

`call_model(client, model_name, messages, deployment=None, *, tools=None, reasoning_effort=None, verbosity=None, routing_config=None, api="auto", **params)`:
- maps `reasoning_effort` to the closest value the model accepts (`none`/`minimal` → `low` where `none` is rejected);
- renames `max_tokens`, drops sampling parameters, maps `system` → `developer`;
- raises token caps below 25,000 on reasoning models (unless effort is `none`);
- **routes to the Responses API automatically** when `needs_responses_api()` is true and returns the same `choices[0].message` shape (`api="chat"` / `"responses"` forces one);
- adds the router controls header when `routing_config` is set; turns `410 Gone` and budget `429` (`x-ms-budget-cause: budget_exceeded`) into actionable errors.

## 4. Parameter Adaptation

| Parameter | GPT-4o / 4.1 | GPT-5 … 5.5 | GPT-5.6 | GPT-6 / 6.1 / 6.2 |
|---|---|---|---|---|
| Output limit | `max_tokens` | `max_completion_tokens` (Chat), `max_output_tokens` (Responses) | same | same |
| `temperature`, `top_p`, `logprobs` | Yes | No | No | **Conflict** (omit) |
| `reasoning.context` | n/a | 5.4, 5.5 | default `all_turns` | default `all_turns` |
| Tools on Chat Completions | Yes | Yes | effort omitted or `none` | **Breaking** (section 5) |

### `reasoning_effort` by model ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning))

| Model | Values | Default |
|---|---|---|
| `gpt-5`, `-mini`, `-nano` | `minimal`, `low`, `medium`, `high` | not stated |
| `gpt-5-pro` | `high` only | `high` |
| `gpt-5.1`, `gpt-5.1-codex(-mini)`, `gpt-5.2` | `none`, `low`, `medium`, `high` | `gpt-5.1`: `none` |
| `gpt-5.1-codex-max`, `gpt-5.4*`, `gpt-5.5` | `none` … `xhigh` | `gpt-5.5`: `medium` (OpenAI) |
| `gpt-5.6-*`, `gpt-6-sol`, `gpt-6-luna`, `gpt-6.1-terra` | `none` … `max` | 5.6, 6-sol, 6-luna: `medium` |
| `gpt-6-astra`, `gpt-6.1-sol`, `gpt-6.2-*` | `low` … `max`, **no `none`** | 6.1-sol: `medium`; others not stated (OpenAI: start 6.2 at `medium`) |
| `gpt-chat-latest` | fixed, can't be set | — |

- `max` "works only with GPT-6 or GPT-5.6 models and the Responses API". `minimal` "doesn't work with gpt-5.1 or greater".
- The page names "GPT-6" for `xhigh`/`max` without listing 6.1 and 6.2 separately: verify on your deployment.
- "Treat reasoning_effort as a tuning knob rather than the first thing you reach for when quality drops": state goal, constraints and output contract first.

### Other controls and budgets

- `reasoning.context` (`auto` / `current_turn` / `all_turns`): default `all_turns` on 5.6 and 6 → "expect higher token consumption on multi-turn conversations even when your code doesn't change". Set `current_turn` to keep earlier behavior.
- `reasoning.mode` (`standard`/`pro`): Responses only; documented for gpt-5.6, GPT-6 support unconfirmed (in-page conflict).
- `phase` (`commentary`/`final_answer`): recommended for gpt-5.4/5.5 on Responses.
- From GPT-5.6: `prompt_cache_options.ttl` (`"30m"` default, `"12h"` on supported Responses and Decisions API deployments) replaces `prompt_cache_retention`. GPT-6.2: output is more concise, revisit "be concise" instructions.
- Context: GPT-5.5+ 1,050,000 tokens (922,000 input, 128,000 output). Reserve ≥ 25,000 tokens for reasoning + output and check `status: incomplete`.
- Roles: `developer` works like `system`; never send both in one request.

### Prompts, caching and capacity after a switch

- Prompts: revisit "be concise" (GPT-6.2 is more concise by default); control length with `verbosity` instead of length instructions; drop step-by-step scaffolding for reasoning models ("they don't need you to prescribe every intermediate step"; give goal, constraints, output contract); put stable instructions first in one `developer` message for caching.
- Cache: treat it as cold on the new model/deployment; re-baseline cost and latency after warm-up and record `cached_tokens` (plus `cache_write_tokens` on GPT-5.6+ Standard, where cache writes can be charged). Cross-model cache reuse isn't documented.
- PTU: no auto-upgrade; ensure target quota first. "Reasoning tokens are billed as output tokens": size from the candidate's measured `output_tokens`. GPT-6 and newer use normalized-token PTU sizing (cached input and cache writes count). Multi-turn: `all_turns` default raises billed tokens.
- Batch: gpt-5.6 isn't offered for Batch; GPT-6.x Batch availability on Azure is **not documented** (the Batch tables list models up to gpt-5.5).
- Detail and sources: [`docs/migration-paths.md`](../../../docs/migration-paths.md#prompt-migration-checklist).

> **📝 Note — sampling parameters on GPT-6 conflict:** the GPT-6 feature table marks `temperature`/`top_p`/`logprobs` supported; the same page's "Unsupported parameters" section says only GPT-6 Astra supports them; OpenAI's GPT-6.2 guide says omit them. This repo omits them on every reasoning model.

## 5. ⚠️ Breaking: Tools on Chat Completions

"For the GPT-6 models, the request fails even when you don't send reasoning_effort, because these models don't default to none. Sending tools is enough to trigger the error."

| Model | Chat Completions with `tools` |
|---|---|
| `gpt-5.6-*` | Works with effort omitted or `none` |
| `gpt-6-sol`, `gpt-6-luna`, `gpt-6.1-terra` | Only with `reasoning_effort: "none"` |
| `gpt-6-astra`, `gpt-6.1-sol`, `gpt-6.2-astra`, `gpt-6.2-sol` | **Always fails** |

Fix: send tool calls to the Responses API ("the only way to use function tools" for the last row). `call_model()` does this automatically. The models page lists gpt-6-astra tools without "(Responses API only)": follow the stricter rule.

## 6. Chat Completions → Responses API

Chat Completions remains supported; Responses is the recommended newer API. Detail: [`docs/responses-api-migration.md`](../../../docs/responses-api-migration.md). Agent-assisted option: [Azure OpenAI To Responses Agent Skill](https://github.com/Azure-Samples/azure-openai-to-responses).

| Chat Completions | Responses |
|---|---|
| `messages` | `input` |
| `max_tokens` / `max_completion_tokens` | `max_output_tokens` |
| `response_format` | `text.format` |
| `reasoning_effort` | `reasoning={"effort": ...}` |
| `choices[0].message.content` | `output_text` |
| role `tool` messages | `function_call_output` items (by `call_id`) |
| `seed` | remove |
| `text` / `image_url` parts | `input_text` / `input_image` |

```python
response = client.responses.create(model="gpt-6.2-sol", input=messages, tools=[{
    "type": "function", "name": "get_weather", "description": "Get weather",
    "parameters": {"type": "object", "properties": {"location": {"type": "string"}},
                   "required": ["location"]}}])
outputs = [{"type": "function_call_output", "call_id": i.call_id, "output": run_tool(i)}
           for i in response.output if i.type == "function_call"]
final = client.responses.create(model="gpt-6.2-sol",
                                previous_response_id=response.id, input=outputs)
print(final.output_text)
```

- Pass reasoning items back with `previous_response_id`, or replay all output items; with `store=false`, `encrypted_content` is returned by default.
- Responses are stored by default: "By default, response data is retained for 30 days" and can be deleted by ID; `store=false` "isn't a blanket guarantee of zero retention" ([Responses API](https://learn.microsoft.com/azure/foundry/openai/how-to/responses)).
- Switching models mid-conversation (canary, rollback): starting with GPT-6.2, reasoning items are dropped after "certain model changes (including downgrades)" (OpenAI GPT-6.2 guide); Learn only says compatible reasoning items are reused. Cross-model reuse of `previous_response_id` / encrypted reasoning isn't documented: test it, or pin a conversation to one model.
- Behind a gateway (APIM): tool calls go to `/responses`; if the gateway exposes only chat/completions, GPT-6.x tool calls fail with 404. Expose `/openai/v1/responses` and set `AZURE_OPENAI_BASE_URL`.
- GPT-6.2 appends top-level `instructions` after `input`: put stable instructions in a `developer` message at the start of `input`.
- Hosted-agent optimization (Agent Optimizer) requires the Responses protocol.

### Agent Framework and other agent SDKs

When a framework makes the calls, the upgrade includes the framework's **client type** and **state store**, not just the model name. Detail: [`docs/migrating-multi-step-apps.md`](../../../docs/migrating-multi-step-apps.md#agent-frameworks-client-type-and-conversation-state).

- Microsoft Agent Framework has a Responses client (recommended; hosted tools: code interpreter, file search, hosted MCP) and a Chat Completion client ([Azure OpenAI provider](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/azure-openai)). Python naming: `OpenAIChatClient` = **Responses**, `OpenAIChatCompletionClient` = Chat Completions; Azure via `azure_endpoint` + `credential` (or `base_url` ending `/openai/v1`) ([OpenAI provider](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/openai)).
- Function tools on gpt-6-astra, gpt-6.1-sol, gpt-6.2-* (and gpt-6-sol / gpt-6-luna / gpt-6.1-terra unless `none`) need the Responses client. Switch client and model in separate, tested steps.
- State: local history (`InMemoryHistoryProvider`) or service-managed (`service_session_id`: `resp_*` as `previous_response_id`, `conv_*` conversations). "Restore it with the same agent/provider configuration that created it"; upgrade framework packages together and don't share a session store between old and new workers ([storage](https://learn.microsoft.com/agent-framework/concepts/agents/conversations/storage)). Cut over at conversation boundaries.
- Other SDKs or custom code: find where the API (Chat Completions vs Responses) and history (client list, `previous_response_id`, conversation) are chosen, and evaluate whole conversations after the change.

## 7. Model Router as a Target

Instead of pinning one model: deploy `model-router` version **2025-11-18** (GA, retires 2027-05-20; "Model router itself isn't retiring") or call **Auto** with `model="auto"` (preview, no deployment, always Global Standard). Detail: [`docs/model-router.md`](../../../docs/model-router.md).

```python
client = create_client("auto")   # uses FOUNDRY_RESOURCE_ENDPOINT if AZURE_OPENAI_ENDPOINT is unset
resp = call_model(client, "auto", messages, routing_config={"mode": "cost"})
```

- Pool of 45 models as of 2026-11-18; new models join without a version change. **gpt-6.2 isn't in the pool.**
- Modes: Balanced (default), Quality, Cost. Subset via `properties.routing.models` (at least two models; new models not added automatically).
- Per-request `routing_config` (preview) needs the header `Foundry-Features: ModelRouterControls=V1Preview`, otherwise it's ignored.
- The router drops unsupported optional parameters (for example `temperature` on a reasoning model) unless `routing_config.require_parameters` is set.
- Limits: smallest context window in the pool/subset; routing on text only, no audio; not in Azure Government. Log `response.model` on every call.
- Responses API with the router: Learn lists Responses as supported for model router; the Ignite 2026 devblog calls it preview — test before relying on it.
- Pin a model instead when you need reproducible behavior, GPT-6.2, audio, data-zone processing with Auto, or parameters the router may drop.
- Organizations that reject routing to untested models: approved subset fixed at design time, same config in dev/eval/prod, Azure Policy approved-models policy (checked at deploy/update; it "doesn't filter which models a deployment or Auto routes to at request time"), re-evaluate on any pool change; front it with a gateway alias ([Azure Policy for model router](https://learn.microsoft.com/azure/foundry/how-to/model-router-policy)).

## Steps for an Upgrade

1. Pick the target (section 1) and check its runway in `docs/retirement-timeline.md`.
2. Switch to the v1 `OpenAI` client with Entra (section 2); remove retired SDKs.
3. Adapt parameters per model (section 4); start `reasoning_effort` low (`none` for GPT-4.x → Luna, `medium`/`low` for GPT-6.2).
4. Move tool calls to the Responses API where required (sections 5–6), or let `call_model()` route; in agent frameworks, switch to the Responses client.
5. Re-baseline token usage (`reasoning.context`, reasoning tokens) and re-test structured outputs.
6. Evaluate current vs candidate on the same golden dataset and judge (`aoai-migration-evaluation`).
7. Roll out progressively (`aoai-migration-plan`).

## Must Not

- Target a model whose retirement date has passed, or assume a newer version has a longer runway (gpt-6.1-terra retires before gpt-6.1-sol).
- Send tools on Chat Completions to gpt-6-astra, gpt-6.1-sol or gpt-6.2; or to gpt-6-sol / gpt-6-luna / gpt-6.1-terra without `none`.
- Send `reasoning_effort: "none"` to gpt-6-astra, gpt-6.1-sol, gpt-6.2; `minimal` to gpt-5.1+; `max` on Chat Completions.
- Send `temperature` / `top_p` / `logprobs` to reasoning models, or `max_tokens` to v1 reasoning models.
- Send a `system` and a `developer` message in the same request.
- Pass a token string as `api_key` (it expires); pass the provider.
- Use `azure-ai-inference`, the Assistants API or stored completions.
- Hard-code model names deep in code; use config and `MODEL_REGISTRY`.
- Ship without evaluation.

## Repository Resources

- `src/config.py`: `MODEL_REGISTRY`, `get_model_info()`, `needs_responses_api()`, `load_config()`
- `src/clients.py`: `create_client()`, `call_model()`, `build_responses_kwargs()`
- [`docs/migration-paths.md`](../../../docs/migration-paths.md) · [`docs/api-changes-by-model.md`](../../../docs/api-changes-by-model.md) · [`docs/responses-api-migration.md`](../../../docs/responses-api-migration.md) · [`docs/model-router.md`](../../../docs/model-router.md) · [`docs/retirement-timeline.md`](../../../docs/retirement-timeline.md) · [`samples/rag_pipeline/`](../../../samples/rag_pipeline/)

## References

- [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) · [v1 API lifecycle](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle) · [Responses API](https://learn.microsoft.com/azure/foundry/openai/how-to/responses) · [Chat Completions → Responses](https://learn.microsoft.com/azure/developer/ai/how-to/azure-openai-to-responses)
- [Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure) · [Retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) · [Model migration](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration)
- [Agent Framework: Azure OpenAI](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/azure-openai) · [Agent Framework: storage](https://learn.microsoft.com/agent-framework/concepts/agents/conversations/storage)
- [Model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router) · [Navigate from classic](https://learn.microsoft.com/azure/foundry/how-to/navigate-from-classic) · [Supported languages](https://learn.microsoft.com/azure/foundry/openai/supported-languages)
- [OpenAI GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model) · [OpenAI: GPT-4.x → GPT-6 Luna](https://help.openai.com/en/articles/20001600-migrating-from-gpt-4x-to-gpt-6-luna)
