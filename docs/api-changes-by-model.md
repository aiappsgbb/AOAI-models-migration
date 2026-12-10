# Key API Changes by Model Family

> Last verified: December 2026

> **⚠️ Important:** Parameters and model support change with each release. The authoritative references are **[Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)** (2026-12-03), **[API version lifecycle (v1)](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle)** and **[Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)**. Retirement dates are in the [Retirement Timeline](retirement-timeline.md).

This page covers the code-level differences you need to handle when you upgrade between Azure OpenAI model families. To choose a target, see [Upgrade Paths](migration-paths.md). To move from Chat Completions to the Responses API, see [Responses API Migration](responses-api-migration.md).

---

## Client Configuration

With the **v1 GA API** you use the standard `OpenAI()` client with a `base_url` ending in `/openai/v1/`. "api-version is no longer a required parameter with the v1 GA API" ([API version lifecycle](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle)).

**Before (versioned API, legacy):**

```python
from openai import AzureOpenAI

client = AzureOpenAI(
    azure_ad_token_provider=token_provider,
    api_version="2024-10-21",
    azure_endpoint=AZURE_OPENAI_ENDPOINT,
)
```

**After (v1 API, official sample):**

```python
from openai import OpenAI
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

token_provider = get_bearer_token_provider(
    DefaultAzureCredential(), "https://ai.azure.com/.default"
)

client = OpenAI(  
  base_url = "https://YOUR-RESOURCE-NAME.openai.azure.com/openai/v1/",  
  api_key = token_provider  
)

response = client.responses.create(
    model="gpt-4.1-nano",
    input= "This is a test" 
)

print(response.model_dump_json(indent=2)) 
```

Source: [API version lifecycle](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle) (2026-05-13).

- **Token refresh:** "The v1 API removes this dependency, by adding automatic token refresh support to the OpenAI() client." Pass the token **provider** (the callable) as `api_key`, not a token string.
- **Preview features** are enabled with feature-specific preview headers instead of a preview `api-version`. `/openai/v1/evals` is no longer in preview.
- **Roles:** the v1 page lists **Cognitive Services OpenAI User** for Entra access; [model router](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router) requires **Foundry User** (previously named Azure AI User).

> **📝 Note:** Official samples use two different Entra scopes. `https://ai.azure.com/.default` appears in the [v1 lifecycle](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle), [supported languages](https://learn.microsoft.com/azure/foundry/openai/supported-languages), [reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) SDK samples and the [model router quickstart](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router). `https://cognitiveservices.azure.com/.default` still appears in the [navigate from classic](https://learn.microsoft.com/azure/foundry/how-to/navigate-from-classic) sample and the reasoning page's REST prerequisite. Sources disagree; test the scope against your resource and keep it configurable.

## Retired SDKs and APIs

| What | Retired | Move to | Source |
|---|---|---|---|
| `azure-ai-inference` package | 2026-08-26 | `openai` package | [Navigate from classic](https://learn.microsoft.com/azure/foundry/how-to/navigate-from-classic), [inference → OpenAI migration](https://learn.microsoft.com/azure/foundry/how-to/model-inference-to-openai-migration) |
| Assistants API | Sunset 2026-08-26 | Foundry Agents and the Responses API | [Navigate from classic](https://learn.microsoft.com/azure/foundry/how-to/navigate-from-classic) |
| Stored completions | 2026-10-15 | — | [Stored completions retirement](https://learn.microsoft.com/azure/foundry-classic/openai/how-to/stored-completions-retirement) |

For evaluation code: `azure-ai-projects` 2.x runs remote (cloud) evaluations and `azure-ai-evaluation` runs local ones; `azure-ai-projects` 1.x targets the classic portal ([navigate from classic](https://learn.microsoft.com/azure/foundry/how-to/navigate-from-classic)). See the [Evaluation Guide](evaluation-guide.md).

---

## Parameter Changes by Family

| Parameter | GPT-4o / GPT-4.1 | GPT-5 … GPT-5.5 | GPT-5.6 | GPT-6, 6.1, 6.2 |
|---|---|---|---|---|
| Output limit (Chat Completions) | `max_tokens` | `max_completion_tokens` | `max_completion_tokens` | `max_completion_tokens` |
| Output limit (Responses) | `max_output_tokens` | `max_output_tokens` | `max_output_tokens` | `max_output_tokens` |
| `reasoning_effort` | n/a | Yes (values per model below) | Yes, incl. `max` | Yes, incl. `max` |
| `reasoning.context` | n/a | GPT-5.4 and 5.5 | Yes, default `all_turns` | Yes, default `all_turns` |
| `reasoning.mode` (`standard` / `pro`) | n/a | n/a | Yes, Responses only | Conflicting (see below) |
| `phase` (`commentary` / `final_answer`) | n/a | Recommended for 5.4 and 5.5 on Responses | — | — |
| `temperature`, `top_p`, `logprobs` | Supported | Not supported | Not supported | **Conflicting** (see below) |
| Tools on Chat Completions | Yes | Yes | Yes (effort omitted or `none`) | **Breaking** (see below) |

Source: [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning): "Reasoning models will only work with the max_completion_tokens parameter when using the Chat Completions API. Use max_output_tokens with the Responses API."

### `reasoning_effort` by Model

| Model | Supported values | Default |
|---|---|---|
| `gpt-5`, `gpt-5-mini`, `gpt-5-nano` | `minimal`, `low`, `medium`, `high` | Not stated in the sources used here |
| `gpt-5-pro` | `high` only | `high` |
| `gpt-5.1` | `none`, `low`, `medium`, `high` | `none` |
| `gpt-5.1-codex`, `gpt-5.1-codex-mini` | `none`, `low`, `medium`, `high` | Not stated |
| `gpt-5.1-codex-max` | `none`, `low`, `medium`, `high`, `xhigh` | Not stated |
| `gpt-5.2` | `none`, `low`, `medium`, `high` | Not stated |
| `gpt-5.4` | `none`, `low`, `medium`, `high`, `xhigh` | Not stated |
| `gpt-5.5` | `none`, `low`, `medium`, `high`, `xhigh` | `medium` ¹ |
| `gpt-5.6-sol`, `-terra`, `-luna` | `none`, `low`, `medium`, `high`, `xhigh`, `max` ² | `medium` ¹ |
| `gpt-6-sol`, `gpt-6-luna` | `none`, `low`, `medium`, `high`, `xhigh`, `max` ² | `medium` |
| `gpt-6-astra` | `low`, `medium`, `high`, `xhigh`, `max` ² (**no `none`**) | Not stated |
| `gpt-6.1-sol` | `low` … `max` ² ³ (**no `none`**) | `medium` |
| `gpt-6.1-terra` | `none`, `low` … `max` ² ³ | Not stated |
| `gpt-6.2-astra`, `gpt-6.2-sol` | `low` … `max` ² ³ (**no `none`**) | Not stated; OpenAI recommends starting at `medium` ⁴ |
| `gpt-chat-latest` | Fixed; can't be set | Fixed nonzero level |

Sources: [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning), [Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure) (gpt-chat-latest).

- `minimal` "doesn't work with gpt-5.1 or greater"; it's for the original GPT-5 models only.
- ¹ From the [OpenAI reasoning guide](https://developers.openai.com/api/docs/guides/reasoning): "If you omit reasoning.effort, GPT-5.6 defaults to medium … gpt-5.5 defaults to medium."
- ² "max works only with GPT-6 or GPT-5.6 models and the Responses API." `xhigh` works on GPT-6, 5.6, 5.5, 5.4 and gpt-5.1-codex-max.
- ³ The reasoning page names "GPT-6" models for `xhigh` and `max` and doesn't list GPT-6.1 and GPT-6.2 separately. Verify on your deployment.
- ⁴ [OpenAI GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model): "If you currently use none or minimal, use low instead."
- For GPT-4.x workloads moving to gpt-6-luna, OpenAI says: "Start with reasoning effort set to none" ([OpenAI Luna guide](https://help.openai.com/en/articles/20001600-migrating-from-gpt-4x-to-gpt-6-luna)).

> **💡 Tip:** "Treat reasoning_effort as a tuning knob rather than the first thing you reach for when quality drops." State the goal, constraints and output contract in the prompt first ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).

---

## ⚠️ Breaking: Tools on Chat Completions with GPT-5.6 and GPT-6.x

From [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) (2026-12-03): "For the GPT-6 models, the request fails even when you don't send reasoning_effort, because these models don't default to none. Sending tools is enough to trigger the error."

| Model | Chat Completions request with `tools` |
|---|---|
| `gpt-5.6-sol`, `-terra`, `-luna` | Works when `reasoning_effort` is omitted or `none` |
| `gpt-6-sol`, `gpt-6-luna`, `gpt-6.1-terra` | Works **only** with `reasoning_effort: "none"`; omitting it fails |
| `gpt-6-astra`, `gpt-6.1-sol`, `gpt-6.2-astra`, `gpt-6.2-sol` | **Always fails** (these models don't support `none`) |

**Fix:** send tool-calling requests to the **Responses API**. "For gpt-6-astra, gpt-6.1-sol, gpt-6.2-astra, and gpt-6.2-sol, it's the only way to use function tools." See [Responses API Migration](responses-api-migration.md).

> **📝 Note:** [Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure) lists gpt-6-astra with plain "Functions, tools, and parallel tool calling", without "(Responses API only)", while [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) says Responses only. Sources disagree; follow the stricter rule.

---

## Sampling Parameters on GPT-6 (Conflict)

> **📝 Note:** Sources disagree on `temperature`, `top_p` and `logprobs` for GPT-6:
> - The GPT-6 feature table in [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) marks them ✅ for every GPT-6 model.
> - The "Unsupported parameters" section of the **same page** says: "Reasoning models other than GPT-6 Astra don't support the following parameters: temperature, top_p, presence_penalty, frequency_penalty, logprobs, top_logprobs, logit_bias, max_tokens".
> - The [OpenAI GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model) says to "omit temperature, top_p, logprobs, and top_logprobs".
>
> Until the pages agree, **omit them** on all reasoning models and test any exception on your deployment. [Model router](model-router.md) silently drops unsupported optional parameters such as `temperature` on a reasoning model, unless `routing_config.require_parameters` is set ([model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router)).

---

## New Reasoning Controls (GPT-5.4 and Later)

All from [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) unless noted.

| Control | Values | Applies to | What to know |
|---|---|---|---|
| `reasoning.context` | `auto`, `current_turn`, `all_turns` | `all_turns` on GPT-5.4, 5.5, 5.6 and 6; **default** on 5.6 and 6 | "If you upgrade an existing workload to a GPT-5.6 model, expect higher token consumption on multi-turn conversations even when your code doesn't change." Set `current_turn` to keep the earlier behavior. |
| `reasoning.mode` | `standard` (default on Azure), `pro` | Responses API only | The feature table says GPT-6 and GPT-5.6; the "Reasoning mode" section mentions only gpt-5.6. Treat GPT-6 support as unconfirmed. |
| `verbosity` | `low`, `medium`, `high` | Reasoning models (check the per-model feature tables on the page) | Controls how much the model writes. |
| `phase` | `commentary`, `final_answer` | Recommended for gpt-5.5 and gpt-5.4 on Responses | "omitting it can cause the model to treat a preamble as the final answer and stop early". |
| `configuration_update` | — | OpenAI API | Raises reasoning effort mid-conversation and "preserves the original prompt prefix for prompt caching" ([OpenAI reasoning guide](https://developers.openai.com/api/docs/guides/reasoning)). Not confirmed on Azure in the sources used here. |
| `prompt_cache_options.ttl` | `"30m"` (default), `"12h"` | GPT-5.6 and later, on supported Responses and Decisions API deployments ([prompt caching](https://learn.microsoft.com/azure/foundry/openai/how-to/prompt-caching)) | Opt-in 12-hour cache writes ([GPT-6.2 announcement](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/gpt-6-2-astra-and-gpt-6-2-sol-now-generally-available-in-microsoft-foundry/4574122)); replaces `prompt_cache_retention` ([OpenAI GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model)). |

## Context Windows and Token Budgets

- GPT-5.5 and later (5.6, 6, 6.1, 6.2): **1,050,000-token** context, **922,000** input, **128,000** output ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).
- On the GPT-5.5 Responses API, "the effective combined prompt and generation budget is approximately 922,000 tokens" ([models page](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)).
- `gpt-chat-latest`: 128,000-token context.
- "reserve at least 25,000 tokens for reasoning and output", and check `status` on every response for `incomplete` ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).
- gpt-4.1 known issue: "Large tool or function call definitions that exceed 300,000 tokens cause failures" ([models page](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)).

## System and Developer Messages

Developer messages work the same as system messages on reasoning models. "You should not use both a developer message and a system message in the same API request" ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). For GPT-6.2, OpenAI recommends stable instructions in a `developer` message at the start of `input`, and notes that "Models starting with GPT-6.2 append top-level instructions after input in the Responses API" ([OpenAI GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model)).

## Structured Outputs

On Chat Completions you keep `response_format`. On the Responses API it moves to `text.format` ([Chat Completions → Responses](https://learn.microsoft.com/azure/developer/ai/how-to/azure-openai-to-responses)). Re-test your JSON schemas on the new model: the API shape is compatible, but model behavior can differ.

---

## How This Repo Handles It

`call_model()` in [`src/clients.py`](../src/clients.py) reads the model's capabilities from [`src/config.py`](../src/config.py) (`get_model_info()`, `needs_responses_api()`) and:

- builds the v1 `OpenAI` client with Entra token refresh (API key only as fallback);
- renames `max_tokens` for the target API, drops unsupported sampling parameters and maps `system` / `developer` roles;
- **routes requests to the Responses API automatically** when the model requires it (for example tools on gpt-6-astra, gpt-6.1-sol or gpt-6.2), so the same call works across families.

> **💡 Tip:** Check the function docstrings in `src/` for the exact behavior and the model list the code knows about. When a new model ships, update the model table in `src/config.py` from the official pages above.

## Other SDKs (C#, JavaScript, Java)

The same concepts (v1 base URL, Responses API, parameter changes) apply to every SDK. See [Azure OpenAI supported programming languages](https://learn.microsoft.com/azure/foundry/openai/supported-languages) for SDK-specific setup.

## Next Steps

- **[Responses API Migration](responses-api-migration.md)**: parameter mapping, tools, conversation state
- **[Upgrade Paths](migration-paths.md)**: choose a target model
- **[Model Router](model-router.md)**: route requests instead of pinning a model
- **[Evaluation Guide](evaluation-guide.md)**: validate the change before rollout
