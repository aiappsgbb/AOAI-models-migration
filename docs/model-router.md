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

> **📝 Note:** [Learn](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router) lists Responses as supported for model router; the [Ignite 2026 devblog](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) calls it preview — test before relying on it.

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

---

## Design-Time Model Selection (Approved Pool)

Enterprise customers commonly reject dynamic real-time routing to untested models in production. The concern is valid for a deployment on the **full pool**: new models join version 2025-11-18 without a version change, and Azure Policy doesn't stop that at request time. "Policy doesn't filter which models a deployment or Auto routes to at request time. To keep routing inside approved models, use a model subset" ([Govern model router with Azure Policy](https://learn.microsoft.com/azure/foundry/how-to/model-router-policy)).

The pattern that answers it: **decide the pool at design time, and test exactly what you ship.**

1. **Choose a restricted, approved subset.** Pick the models your organization has approved and evaluated (at least two, so the router can fail over) and set them in `properties.routing.models` with a fixed routing mode ([configure model router](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-configure)).
2. **Enforce approval with Azure Policy.** The built-in policy "Foundry model deployments should only use approved models" also governs router deployments: it's checked on create and update in the portal, REST, CLI and ARM, unapproved models can't be selected, Deny blocks new noncompliant deployments and Audit only logs ([Azure Policy for model router](https://learn.microsoft.com/azure/foundry/how-to/model-router-policy)).
3. **Develop, evaluate and go to production on the same configuration.** Deploy the same router version, routing mode and subset in every environment from one template (REST or Bicep; see [configure model router](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-configure)). Evaluate that router deployment as the target, with a fixed non-router judge ([Evaluating the Router](#evaluating-the-router-against-a-fixed-model)).
4. **Treat a pool change as a release.** New models aren't added to a subset automatically, and "When a model in your subset retires, it leaves the pool" ([configure model router](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-configure)). Adding, removing or replacing a model, changing the mode, or moving to a new router version means re-running the evaluation before promotion. A subset or mode change takes up to five minutes to apply.
5. **Constrain Auto too, or turn it off.** Auto uses the region's full pool unless an admin configures it; admins can limit Auto to approved models or turn it off per resource ([Azure Policy for model router](https://learn.microsoft.com/azure/foundry/how-to/model-router-policy)).
6. **Log the selected model.** Inside the approved subset the router still chooses per request. Log `response.model`; consider session affinity (preview) so a conversation stays on one model, since otherwise "a later turn can then go to a different model, which can't reuse the earlier model's prompt cache and might answer in a different style" ([session affinity](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-session-affinity)).

```mermaid
flowchart LR
    A["Approve models<br/>(Azure Policy)"] --> S["Define subset + mode<br/>in one template"]
    S --> E["Evaluate router deployment<br/>vs fixed baseline"]
    E -->|pass| P["Promote the same<br/>config to production"]
    P --> M["Monitor response.model<br/>+ continuous evaluation"]
    M --> C{"Pool change?<br/>new model, retirement,<br/>mode or version"}
    C -->|yes| S
```

> **📝 Note:** Per-request `routing_config.models` (preview) can narrow the models for one call ([routing controls](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-routing-controls)), but it lives in application code. For governance, keep the approved pool on the deployment and in policy.

> **📝 Note:** Whether the routing model's own ranking changes within a version, with the subset unchanged, isn't documented. A recurring evaluation on the same dataset covers that risk.

## Decouple the App from the Deployment (Gateway Aliasing)

The second half of the pattern is a stable name between the app and the physical deployment, so a router deployment, a pinned model or a new version can be swapped by the platform team without an app release.

- **AI Gateway model aliases.** [AI Gateway](https://learn.microsoft.com/azure/ai-gateway/overview) registers existing Foundry deployments under a model provider and exposes a **model alias**, "a stable callable name that applications use while the platform team manages the backend model mapping". "Changing the backend still requires checking that the replacement supports the application's API and behavior" ([AI Gateway concepts](https://learn.microsoft.com/azure/ai-gateway/concepts)). An alias "can expose only API formats shared by its backend models, and the gateway doesn't translate between formats" ([gateway guide](https://learn.microsoft.com/azure/architecture/ai-ml/guide/generative-ai-gateway-multiple-models)).
- **API Management backend pools.** The AI gateway in API Management load-balances over backend pools (round-robin, weighted, priority-based, session-aware). Weighted pools are "Useful for scenarios such as blue-green deployments", and session awareness keeps one user's session on one backend ([APIM backends](https://learn.microsoft.com/azure/api-management/backends), [AI gateway in API Management](https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities)).
- **Don't mix versions in failover or round-robin.** "For example, don't fail over from version X to version X+1 or load balance between them. This version change can cause unexpected behavior in the clients" ([gateway guide](https://learn.microsoft.com/azure/architecture/ai-ml/guide/generative-ai-gateway-multiple-models)). Use weights for a deliberate canary (with session affinity), and keep failover pools on one model version.

> **💡 Tip:** If the alias points at a GPT-6.x model and your app calls tools, the gateway must expose the Responses path (`/openai/v1/responses`); see [Responses API Migration](responses-api-migration.md#behind-an-ai-gateway-apim). For quota and chargeback behind a shared gateway, see [Quota and Capacity Planning](quota-capacity-planning.md).

## Next Steps

- **[Upgrade Paths](migration-paths.md)**: router as one of the upgrade options
- **[Responses API Migration](responses-api-migration.md)**
- **[Evaluation Guide](evaluation-guide.md)**: compare router vs fixed model
- **[Retirement Timeline](retirement-timeline.md)**: router version dates
- **[Quota and Capacity Planning](quota-capacity-planning.md)**: quota for router and pinned deployments, shared gateways
