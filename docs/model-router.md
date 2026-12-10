# Model Router

> Last verified: December 2026

> **⚠️ Important:** Model router changes often (pool, regions, preview features). The authoritative references are the Learn pages for [model router concepts](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router), [models in the pool](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models) and [what's new in model router](https://learn.microsoft.com/azure/foundry/foundry-models/whats-new-model-router) (all dated November 2026).

Model router lets you **stop pinning one model** and have Foundry pick a model per request. For an upgrade project it's an alternative target: instead of choosing gpt-5.6 *or* gpt-6.x, you route, evaluate the router against your current model, and let new models join the pool over time.

---

## What It Is

"It's a routing model, trained by Microsoft on billions of interactions, that judges how demanding each request is" and picks the best-suited model from 40+ models across several providers ([model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router)).

- **Only eligible models compete:** models in the pool (or your subset) that are available in the region and can serve the request ([how routing works](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-how-it-works)).
- **Ranking uses the full request:** "Model router analyzes the full request, including the system message, user messages, tool definitions, and conversation history" ([how routing works](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-how-it-works)).
- **Your deployments first (preview):** "Model router serves the selected model from your own deployments in the same Foundry resource first: provisioned throughput (PTU) for OpenAI models, and then pay-as-you-go." It fails over automatically on retryable errors ([model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router)).

```mermaid
flowchart LR
    App[Your app] -->|"model = deployment name or auto"| MR[Model router]
    MR --> Elig["Eligible models:<br/>pool or subset, in region,<br/>able to serve the request"]
    Elig --> Rank["Rank by routing mode<br/>Balanced / Quality / Cost"]
    Rank --> Own{"Own deployment of<br/>selected model?"}
    Own -- "PTU, then PAYG" --> Dep[Your deployment]
    Own -- No --> Pool["Otherwise served<br/>through model router"]
    Dep --> Resp[Response with selected model name]
    Pool --> Resp
```

## Versions and Lifecycle

| Version | Lifecycle | Retirement |
|---|---|---|
| 2025-05-19 | Preview | 2027-01-27 |
| 2025-08-07 | Preview | 2027-01-27 |
| **2025-11-18** | **GA**, default for new deployments | 2027-05-20 |

Sources: [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule), [model router models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models).

- "New models are added to version 2025-11-18 without changing the version name." The date above retires the version: "Model router itself isn't retiring."
- Retired models leave the pool. For example, the retired gpt-5-chat, gpt-5.2-chat and gpt-5.3-chat were removed ([July–August 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-july-august-2026)), and o4-mini "Retires November 19, 2026, and leaves the pool then" ([model router models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models)).

> **⚠️ Important:** Because the pool changes under the same version, the model that answers a given prompt can change without any change on your side. Keep a recurring evaluation (see [Evaluating the Router](#evaluating-the-router-against-a-fixed-model)).

## Models in the Pool

As of 2026-11-18, version 2025-11-18 "routes across these 45 models" from OpenAI, Anthropic, Microsoft AI, xAI, DeepSeek, Meta and Fireworks ([model router models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models)); it was 35 in October 2026 ([October 2026 update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-october-2026)). The OpenAI models include gpt-6.1-terra, gpt-6.1-sol, the gpt-6 and gpt-5.6 models, gpt-5.5, the gpt-5.4 models, gpt-5.2, gpt-5.1, the gpt-5 models, o4-mini (leaving), the gpt-4.1 models, gpt-4o 2024-11-20 and gpt-4o-mini. Check the page for the full list.

> **📝 Note:** **gpt-6.2-astra and gpt-6.2-sol aren't in the pool** as of that date. If you need GPT-6.2, deploy it directly.

## Routing Modes

| Mode | Behavior |
|---|---|
| **Balanced** (default) | "Considers models within a small quality range of the best model for the prompt (for example, 1–2%)" and picks the cheapest. |
| **Quality** | Picks the highest-quality model, ignoring cost. |
| **Cost** | Wider quality band (about 5–6%) to favor cheaper models. |

Sources: [model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router), [configure model router](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-configure). A mode change on a deployment takes up to 5 minutes to apply.

## Model Subset

You can restrict the router to a subset with `properties.routing.models` (exact format, name and version) ([configure model router](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-configure)):

- "Choose at least two models, so model router can fail over".
- New models **aren't** added to a subset automatically.
- The effective context window is the smallest in the subset.

> **💡 Tip:** A subset is a good fit for an upgrade: put your current model and one or two candidates in it, then watch which model the router chooses on your traffic.

## Auto (Preview)

"Set model to auto on your Foundry resource or project endpoint. There's nothing to deploy" ([model router quickstart](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router)). Auto is preview ([Ignite 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)).

- Uses **Balanced** across the region's pool unless an admin configures it; works in all 32 regions and always processes data as **Global Standard** ([model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router), [models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models)).
- **Admin controls:** mode, models and content filter, or turning Auto off, in the resource's `properties.instant` object with ARM API version `2026-01-15-preview` ([configure model router](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-configure)).
- **Quota:** in West US 3, Auto can use all unassigned Global Standard model router quota; "Outside West US 3, Auto's limit is 1% of your subscription's Global Standard model router quota that isn't assigned to deployments" ([quotas](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-quotas)).

> **⚠️ Important:** Auto always processes data as Global Standard. If you need data-zone processing, use a model router **deployment** with Data Zone Standard instead.

## Routing Controls (Preview)

Per-request controls need the header `Foundry-Features: ModelRouterControls=V1Preview` plus a `routing_config` body with `mode`, `models`, `require_parameters` and `session_affinity`. "Without the header, model router ignores routing_config" ([routing controls](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-routing-controls)).

- The header also turns on **adaptive session affinity** (preview), "even when you don't send routing_config", and returns `model_selection_details` (mode and routing trace).
- Unsupported optional parameters are dropped: "When the selected model doesn't support an optional parameter, such as temperature on a reasoning model, model router drops it." Set `require_parameters` to change that ([model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router)).

## Supported APIs

| API | Path | Endpoints | Notes |
|---|---|---|---|
| Responses | `/openai/v1/responses` | Resource and project | See status note |
| Chat Completions | `/openai/v1/chat/completions` | Resource and project | |
| Messages (preview) | `/anthropic/v1/messages` | Resource only | Answered by Claude models only |

Source: [model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router).

> **📝 Note:** Sources disagree on Responses API status: [model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router) and [what's new in model router](https://learn.microsoft.com/azure/foundry/foundry-models/whats-new-model-router) list it without a preview label ("supports the Responses API natively"), while the [Ignite 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) says "call the router through the Responses API (preview), Chat Completions, or the Messages API (preview)". Treat it as unconfirmed GA.

## Regions, Limits and Billing

- **Regions:** 32 for Global Standard, 23 of which also offer Data Zone Standard; not available in Azure Government ([model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router), [models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models)).
- **Quota:** a new deployment gets 10 units (10,000 TPM, 10 RPM) by default ([quotas](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-quotas)).
- **Limitations** ([model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router)):
  - Effective context window = the smallest in the pool or subset.
  - "Model router accepts text and image input, but it bases the routing decision on the text only. Audio input isn't supported."
  - Claude models need a Global Standard deployment of version 1 in the same resource; Fireworks models must be enabled.
- **Billing:** a routing fee per 1M input tokens plus the selected model's usage; PTU-served requests pay only the routing fee; no routing fee inside AI Gateway during the preview ([model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router)). For current rates see the [Azure OpenAI pricing page](https://azure.microsoft.com/pricing/details/cognitive-services/openai-service/).
- **AI Gateway:** AI Gateway is GA; "automatic model selection with model router inside it is in preview" ([Ignite 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)).
- **Access:** the caller needs the **Foundry User** role (previously Azure AI User) ([quickstart](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router)).

---

## How to Call It

All snippets below are from the [model router quickstart](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router) and [routing controls](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-routing-controls).

### Auto, no deployment (preview)

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=f"{os.environ['FOUNDRY_RESOURCE_ENDPOINT']}/openai/v1/",
    api_key=os.environ["FOUNDRY_API_KEY"],
)

response = client.responses.create(
    model="auto",
    input="Explain retrieval-augmented generation in two sentences.",
)

print(f"Model: {response.model}")
print(response.output_text)
```

Entra ID variant (the caller needs Foundry User):

```python
import os
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI

token_provider = get_bearer_token_provider(
    DefaultAzureCredential(), "https://ai.azure.com/.default"
)

client = OpenAI(
    base_url=f"{os.environ['FOUNDRY_RESOURCE_ENDPOINT']}/openai/v1/",
    api_key=token_provider,
)
```

### Deploy, then call by deployment name

```bash
az cognitiveservices account deployment create \
  --name <resource> \
  --resource-group <resource-group> \
  --deployment-name model-router \
  --model-format OpenAI \
  --model-name model-router \
  --model-version 2025-11-18 \
  --sku-name GlobalStandard \
  --sku-capacity 10
```

```python
response = client.responses.create(
    model=os.environ["MODEL_ROUTER_DEPLOYMENT"],
    input="Explain retrieval-augmented generation in two sentences.",
)
```

You can also deploy with the portal, REST (`api-version=2025-10-01-preview` with a `routing` block) or Bicep. A Python management-SDK sample isn't documented ([quickstart](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router), [configure](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-configure)).

### Per-request routing controls (preview)

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=f"{os.environ['FOUNDRY_RESOURCE_ENDPOINT']}/openai/v1/",
    api_key=os.environ["FOUNDRY_API_KEY"],
)

response = client.responses.create(
    model="auto",
    input="Summarize the benefits of unit tests in two sentences.",
    extra_headers={"Foundry-Features": "ModelRouterControls=V1Preview"},
    extra_body={"routing_config": {"mode": "cost"}},
)

details = (response.model_extra or {}).get("model_selection_details") or {}
print(f"Model: {response.model}")
print(f"Mode: {(details.get('model_router_details') or {}).get('mode')}")
```

> **💡 Tip:** Always log `response.model`. It tells you which underlying model answered, which you need for debugging and for evaluation.

> **📝 Note:** GitHub Copilot CLI can run on the router after a one-time setup: `copilot --model foundry/model-router` ([Ignite 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)).

---

## Evaluating the Router Against a Fixed Model

[Evaluate model router](https://learn.microsoft.com/azure/foundry/openai/how-to/evaluate-model-router) (2026-11-08) recommends comparing the router with a **single-model baseline on the same dataset and evaluators**, using the portal, the SDK, or the open-source Model Router Auto Evaluation toolkit.

SDK target fragment (official):

```python
import os

target = {
    "type": "azure_ai_model",
    "model": os.environ["MODEL_ROUTER_DEPLOYMENT"],  # Your model router deployment name
}
```

- "Model router can only be the evaluation target. It can't be the judge (grader), the synthetic data generator, or the simulator."
- Cost is estimated for Global Standard only.

How to run the comparison with this repo:

1. Use your golden dataset (see [Building Golden Datasets](building-golden-datasets.md)).
2. Run it against your current model and against the router deployment (or a subset) with the same evaluators and a **fixed, non-router judge**. See the [Evaluation Guide](evaluation-guide.md) and [Cloud Evaluation Tracking](cloud-eval-tracking-across-models.md).
3. Record which model answered each item (`response.model`) so you can explain regressions.
4. Repeat periodically: the pool changes under the same version.

---

## When to Use the Router vs Pin a Model

| Use model router when… | Pin a model when… |
|---|---|
| Requests vary a lot in difficulty | You need deterministic, reproducible model behavior (regulated or audited flows) |
| You want new models to arrive without redeploying | You need GPT-6.2 (not in the pool) |
| You can log and evaluate the selected model per request | You need audio input, or the full context window of a single large-context model |
| You already have PTU or PAYG deployments the router can use first | You rely on parameters the router may drop (unless you set `require_parameters`) |
| You want a cost/quality dial (`Balanced`, `Quality`, `Cost`) | You need data-zone processing and planned to use Auto (always Global Standard) |

> **💡 Tip:** A middle path is a **subset** with two or three models you've already evaluated. You keep the router's failover and per-request choice, but the set of possible behaviors stays known.

## Next Steps

- **[Upgrade Paths](migration-paths.md)**: router as one of the upgrade options
- **[Responses API Migration](responses-api-migration.md)**
- **[Evaluation Guide](evaluation-guide.md)**: compare router vs fixed model
- **[Retirement Timeline](retirement-timeline.md)**: router version dates
