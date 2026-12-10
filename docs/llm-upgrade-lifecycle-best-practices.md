# LLM Upgrade Lifecycle Best Practices — Azure OpenAI & Microsoft Foundry

> **Last verified:** December 2026 · **Audience:** Platform teams, architects, and engineering leads building on Azure OpenAI / Microsoft Foundry who need to move *any* model to a newer one, repeatedly.

> **⚠️ Important: retirement dates and model availability change frequently.**
> Always verify against the official **[Model retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)** and **[Model deprecations and retirements policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)**. This repo's [Retirement Timeline](retirement-timeline.md) summarizes the current dates.

---

## 1. Why This Matters

Azure OpenAI models are **continually refreshed** with newer, more capable versions. Older models go through a formal lifecycle that ends in retirement. A retired model "Removed from service. All inference requests return 410 Gone." ([Retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)). Retirement dates "aren't extendable".

The pace is fast. The standard lifecycle for a GA Azure OpenAI model is **18 months**: deprecated at 12 months, retired at 18. Some models are shorter: Anthropic, DeepSeek, Fireworks and Mistral GA models have a **12-month** lifecycle, Grok models from 4.7 on a minimum of **6 months**, and a few Azure OpenAI versions have 12-month windows (for example gpt-6.1-terra 2026-10-26 retires 2027-10-26, per the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)). Preview models get at least 30 days' notice, are force-upgraded to a newer version, and "There's no option to remain on a retiring preview model." Treating LLMs as permanent infrastructure is a recipe for production incidents.

> **📝 Note:** This guide is model-agnostic. The same lifecycle applies whether you move GPT-4o to GPT-5.1, GPT-5.x to GPT-6.x, or a fixed deployment to [model router](model-router.md).

---

### Priority Legend

| Severity | Meaning |
|----------|---------|
| 🔴 **HIGH** | Will cause production failures if ignored — address immediately |
| 🟡 **MEDIUM** | Affects quality, cost, or performance — address during planning |
| 🟢 **LOW** | Process improvements — address when capacity allows |

---

## 2. Key Terminology

Lifecycle stages, per the [retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements):

| Term | Meaning |
|---|---|
| **Preview** | Early access. Shorter notice (at least 30 days); force-upgraded at retirement. |
| **Generally available (GA)** | Production-supported version. |
| **Legacy** (optional) | A stage some GA versions enter before deprecation (for example gpt-4o 2024-11-20). |
| **Deprecated** | Existing customers only, judged **per subscription**: "A new subscription under the same tenant doesn't inherit access." |
| **Retired** | Removed from service; requests return `410 Gone`. |

Update policies (`versionUpgradeOption` on the deployment):

| Value | Portal name | Behavior |
|---|---|---|
| `OnceNewDefaultVersionAvailable` | Auto-update to default | Moves to the new default version when one is published. |
| `OnceCurrentVersionExpired` | Upgrade when expired | Upgrades only when the current version reaches retirement. |
| `NoAutoUpgrade` | No auto upgrade | Deployment **stops working** at retirement — you must migrate manually. |

Provisioned deployments are **never** auto-upgraded; Priority Processing follows Standard; Batch is side-by-side ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)).

> **⚠️ Important — the Models API uses different words.** In the Models API, `lifecycleStatus: "Deprecating"` means *Deprecated*, and `"Deprecated"` means *Retired*: "The API value "Deprecated" means the model is retired and no longer serves inference." Map the values carefully in inventory scripts.

---

## 3. Understanding the Model Lifecycle Timeline

```mermaid
graph TD
    GA["<b>Model launch (GA)</b>"]
    GA -->|"12 months"| DEP["<b>Deprecated</b><br/>Existing customers only<br/>(per subscription)"]
    GA -->|"18 months"| RET["<b>Retired</b><br/>410 Gone"]
    DEC["<b>Replacement declared</b><br/>~90–120 days before retirement"] --> RET
    AVAIL["<b>Replacement available</b><br/>~90 days before (Global Standard)<br/>~30 days before (provisioned regions)"] --> RET
    NOTE["<b>Notices</b><br/>≥ 60 days (GA) · ≥ 30 days (preview)<br/>email + Azure Service Health"] -.- RET
```

Source: [Retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements) (2026-07-24). No change to the lifecycle or auto-upgrade policy was announced at Ignite 2026.

> **⚠️ Important — auto-upgrade is a safety net, not a plan.** "Auto-upgrade is only a safety net for pay-as-you-go deployments, not a migration plan." ([Model migration](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration)). It moves you to whatever the replacement is, on the replacement's timing, without your evaluation.

### Current Lifecycle Examples (December 2026)

Selected rows from the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) (page updated 2026-11-24). For the full list, see [Retirement Timeline](retirement-timeline.md).

| Model | Version | Status | Retirement | Replacement listed |
|---|---|---|---|---|
| `gpt-4o` | 2024-05-13 | Deprecated | 2027-01-14 | `gpt-5.1` |
| `gpt-4o` | 2024-08-06 / 2024-11-20 (Legacy) | Deprecated / Legacy | 2027-04-14 | `gpt-5.1` |
| `gpt-4o-mini` | 2024-07-18 | Deprecated | 2027-04-14 | — |
| `gpt-4.1`, `-mini`, `-nano` | 2025-04-14 | Deprecated | 2027-04-14 | — |
| `gpt-5`, `gpt-5-nano` | 2025-08-07 | GA | 2027-02-09 | — |
| `gpt-5.1` | 2025-11-13 | GA | 2027-07-13 | — |
| `gpt-5.5` | 2026-04-24 | GA | 2027-10-26 | — |
| `gpt-5.6-sol` / `-terra` / `-luna` | 2026-07-09 | GA | 2028-01-11 | — |
| `gpt-6-sol`, `gpt-6-luna` | 2026-09-22 | GA | 2028-03-11 | — |
| `gpt-6.1-terra` | 2026-10-26 | GA | 2027-10-26 | — |
| `gpt-6.2-astra`, `gpt-6.2-sol` | 2026-11-17 | GA (per [announcement](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/gpt-6-2-astra-and-gpt-6-2-sol-now-generally-available-in-microsoft-foundry/4574122)) | **Not listed** in the schedule | — |
| `o1`, `o3`, `o3-pro`, … / `o3-mini`, `o4-mini` | various | Deprecated | 2026-11-19 | `gpt-5.6-sol` / `gpt-5.6-terra` |
| `model-router` | 2025-11-18 | GA | 2027-05-20 (the version; "Model router itself isn't retiring") | — |
| `Microsoft-Decision-1` | 1 | Preview | 2027-02-04 | — |
| `text-embedding-3-large` / `-small` / `ada-002` | — | GA | 2028-02-09 | — |

> **⚠️ Important — o-series status is not confirmed.** The schedule still shows the o-series as "Deprecated" with a past date (2026-11-19), the Retired models page hasn't been updated since July 2026, and other pages still list them as available. Whether they have actually stopped serving isn't documented. Don't plan new work on them either way.

> 📌 **Note:** ChatGPT (consumer) and Microsoft Foundry (enterprise) have **independent** retirement schedules. Don't rely on ChatGPT announcements for Azure dates.

---

## 4. How to Migrate to a Newer Model (Tactical Playbook)

<a id="2-monitor-notifications"></a>

### 4.1 🔴 HIGH: Set Up Notifications Early

Azure notifies via **Azure Service Health** and **email**, at least **60 days** before retirement for GA models and **30 days** for preview models ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)).

**Recommended configuration:**
- Go to **Azure Service Health → Health Alerts**
- Service: `Azure OpenAI Service`
- Event types: `Health advisories` (covers upgrade, deprecation & retirement notifications)
- Create an **Action Group** with email + SMS for your on-call team

> Anyone with *reader* permissions can configure personalized alerts. Don't rely solely on subscription-owner emails.

### 4.2 🔴 HIGH: Inventory Your Deployments

Maintain a **live inventory** of every deployment across all subscriptions:

| Subscription | Resource Group | Resource | Deployment Name | Model | Version | Update Policy | Region |
|---|---|---|---|---|---|---|---|
| Prod-Sub-01 | rg-ai-prod | aoai-eastus | chat-prod | gpt-4o | 2024-08-06 | OnceCurrentVersionExpired | East US |
| … | … | … | … | … | … | … | … |

Automate this via the **Control Plane API** or **Azure Resource Graph** queries. Review quarterly at minimum.

**Azure Resource Graph query example** (run in Azure Portal → Resource Graph Explorer or via `az graph query`):

```kusto
resources
| where type == "microsoft.cognitiveservices/accounts/deployments"
| extend deployment = properties.name,
         model = properties.model.name,
         version = properties.model.version,
         updatePolicy = properties.versionUpgradeOption
| project subscriptionId, resourceGroup, name, deployment, model, version, updatePolicy, location
| order by model asc, version asc
```

> This gives you a live, cross-subscription view of every Azure OpenAI deployment and its update policy.

### 4.3 🔴 HIGH: Deploy the Replacement Model Side-by-Side

The replacement model is available on Global Standard about 90 days before the retiring model's retirement date, and in provisioned regions about 30 days before ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)). Don't wait for that window: any newer GA model you can deploy today can be evaluated now. Use the overlap to:

1. **Secure quota on the new model first.** Quota is assigned "on a per-region, per-model, per-deployment-type basis" ([quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota)), so on Standard deployments the old model's TPM doesn't cover the new one, and both deployments consume quota while you compare them. PTU quota is model-independent, but capacity isn't guaranteed. See [Quota and Capacity Planning](quota-capacity-planning.md).
2. **Deploy the new model** in a non-production slot or a parallel deployment.
3. **Run your evaluation suite** against both (see Section 5).
4. **Compare** latency, token costs, output quality, and behavioral differences.

### 4.4 🔴 HIGH: Run Evaluations

Compare model versions systematically on **your** data before switching:

- Build an evaluation dataset from real production prompts: application logs of Responses / Chat Completions calls, APIM gateway logs, or agent traces. (Stored completions retired on 2026-10-15 and can no longer be used; see [Building Golden Datasets](building-golden-datasets.md).)
- Use **LLM-as-judge** evaluators (coherence, relevance, groundedness, task adherence) plus a [rubric evaluator](rubric-evaluation.md) for your own business rules. Similarity metrics (BLEU/ROUGE) are supplementary only: they show that output *changed*, not whether it got worse.
- Keep the judge, dataset and system prompt fixed, and run the same eval definition against the old and the new model ([Cloud Eval Tracking](cloud-eval-tracking-across-models.md)).
- Use the **compare** view in the Foundry portal to identify regressions.

> **💡 Tip:** The Foundry [model migration process](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration) runs Discover → Assess → Adapt → Validate → Roll out → Retire. Its Adapt phase uses Prompt Optimizer and Agent optimization; Validate uses the Azure AI Evaluation SDK and portal evaluation. See [Agent Optimizer](agent-optimizer.md).

### 4.5 🔴 HIGH: Update Prompts & Parameters

Newer models often have different:
- **Default behaviors** (e.g., verbosity, formatting, tool-calling conventions)
- **Supported parameters** (for example `reasoning_effort` values differ per model, and GPT-6.x tool calls need the Responses API; see [API Changes by Model](api-changes-by-model.md))
- **Token behavior** — for example, on GPT-5.6 and GPT-6 `reasoning.context` defaults to `all_turns`, so "expect higher token consumption on multi-turn conversations even when your code doesn't change" ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning))
- **Pricing terms** — a deployment pricing policy took effect on 2026-09-01; its Standard premiums apply only to models launched on or after that date ([September 2026 update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-september-2026)). Check the [Azure OpenAI pricing page](https://azure.microsoft.com/pricing/details/cognitive-services/openai-service/) for the target model before you commit.

Prompting guidance for reasoning models: state the goal, constraints and output contract, and "Treat reasoning_effort as a tuning knob rather than the first thing you reach for when quality drops" ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). To automate re-tuning, use [Agent Optimizer or Prompt Optimizer](agent-optimizer.md), then re-validate.

### 4.6 🔴 HIGH: Migrate Production Traffic

Choose your strategy based on risk tolerance:

| Strategy | Description | Best For |
|---|---|---|
| **Blue-green** | Deploy new model in parallel, switch traffic at once after validation. | Low-traffic or batch workloads |
| **Canary / progressive rollout** | Route a small % of traffic to the new model; increase over days. | High-traffic, latency-sensitive workloads |
| **In-place migration** (Provisioned only) | Update the existing deployment's model version; Azure migrates traffic over 20–30 min. | Provisioned deployments where you want to keep the same deployment name/endpoint |

For **Standard** deployments, create a new deployment with the target model and update your application config. If you choose [model router](model-router.md) instead of a single model, treat the switch the same way: evaluate it against your current model first (see [Section 6.5.1](#651--low-consider-model-router-as-a-lifecycle-option)).

For **Provisioned** deployments, you can use:
- **In-place migration:** Same deployment name, Azure handles traffic cut-over (~20–30 min).
- **Multi-deployment migration:** Create a second provisioned deployment with the new model, shift traffic, then delete the old one. Requires sufficient quota for both simultaneously, and regional capacity: "Having PTU quota doesn't guarantee that capacity is available" ([provisioned throughput](https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput)). Don't delete the old deployment until the new one serves.

### 4.7 🟢 LOW: Clean Up

After migration:
- Delete old deployments to free quota (and rebalance it to the deployments that need it; see [Quota and Capacity Planning](quota-capacity-planning.md)).
- Remove stale serverless API connections from projects.
- Update documentation and runbooks.

---

## 5. Defining and Running Evaluations — A Deep Dive

Evaluation is the **gate** between "we have a new model" and "we can ship it." This section provides concrete guidance on building evaluations that give you confidence during model upgrades.

### 5.1 🟡 MEDIUM: Choose the Right Evaluators

The `azure-ai-evaluation` SDK provides a rich set of built-in evaluators. Pick the ones that matter for your use case:

| Category | Evaluators | When to Use |
|---|---|---|
| **General quality** | `CoherenceEvaluator`, `FluencyEvaluator`, `QAEvaluator` | Every model upgrade — baseline quality |
| **RAG / grounding** | `GroundednessEvaluator`, `GroundednessProEvaluator`, `RelevanceEvaluator`, `RetrievalEvaluator`, `ResponseCompletenessEvaluator` | Apps using retrieval-augmented generation |
| **Textual similarity** *(supplementary only)* | `SimilarityEvaluator`, `F1ScoreEvaluator`, `BleuScoreEvaluator`, `RougeScoreEvaluator`, `MeteorScoreEvaluator` | Spotting *that* output changed; never as the release gate |
| **Rubric** (cloud, preview) | Quality, safety and task-level rubric evaluators | Your business rules, policies and per-case regressions — see [Rubric Evaluation](rubric-evaluation.md) |
| **Safety** | `ViolenceEvaluator`, `SexualEvaluator`, `SelfHarmEvaluator`, `HateUnfairnessEvaluator`, `ContentSafetyEvaluator`, `IndirectAttackEvaluator` | Every model upgrade — compliance |
| **Agentic** | `IntentResolutionEvaluator`, `ToolCallAccuracyEvaluator`, `TaskAdherenceEvaluator` | If your app uses function calling / agents |
| **Azure OpenAI Graders** | `AzureOpenAILabelGrader`, `AzureOpenAIStringCheckGrader`, `AzureOpenAIGrader` | Custom classification or structured-output checks |

> **📝 Note — judge choice.** AI-assisted evaluators need a judge deployment; this repo defaults to `gpt-6-luna`. Some features document narrower judge lists, and Microsoft-Decision-1 (preview) can act as a judge for a subset of evaluators. See [Choosing the judge model](evaluation-guide.md#choosing-the-judge-model).

**Composite evaluators** for convenience:
- `QAEvaluator` = groundedness + relevance + coherence + fluency + similarity + F1 in one call.
- `ContentSafetyEvaluator` = violence + sexual + self-harm + hate/unfairness in one call.

### 5.2 🔴 HIGH: Prepare Your Evaluation Dataset

Your evaluation dataset is the most important asset. Format it as **JSONL** with one record per line:

```jsonl
{"query": "What is our refund policy?", "response": "You can request a refund within 30 days.", "context": "Our refund policy allows returns within 30 days of purchase.", "ground_truth": "Refunds are available within 30 days."}
{"query": "How do I reset MFA?", "response": "Go to Settings > Security > Reset MFA.", "context": "MFA can be reset from the Security settings page.", "ground_truth": "Navigate to Settings, then Security, then Reset MFA."}
```

**Key fields** (not all evaluators need all fields):

| Field | Description | Required By |
|---|---|---|
| `query` | The user's question/prompt | Most evaluators |
| `response` | The model's output | All evaluators |
| `context` | Grounding documents / retrieved context | Groundedness, Retrieval |
| `ground_truth` | Human-verified correct answer | Similarity, F1, BLEU, ROUGE |

**Dataset sizing guidance:**
- **Smoke test:** 10–20 rows covering core scenarios — run during development.
- **Pre-production gate:** 100–500 rows with diverse intents, edge cases, adversarial inputs.
- **Full regression:** 500+ rows, ideally sampled from real production traffic (application logs, APIM logs or agent traces; stored completions retired on 2026-10-15).

### 5.3 🟡 MEDIUM: Local Evaluation with `azure-ai-evaluation` SDK

This approach runs evaluations on your dev machine. Good for fast iteration during prompt tuning.

**Install:**

```bash
pip install "azure-ai-evaluation>=1.18.12"   # current version per the package readme
```

**Single-row spot check:**

```python
import os
from azure.ai.evaluation import RelevanceEvaluator

model_config = {
    "azure_endpoint": os.environ["AZURE_OPENAI_ENDPOINT"],
    "api_key": os.environ["AZURE_OPENAI_API_KEY"],
    "azure_deployment": os.environ["AZURE_OPENAI_DEPLOYMENT"],  # judge model
}

relevance_eval = RelevanceEvaluator(model_config)
result = relevance_eval(
    query="What is the capital of France?",
    response="Paris is the capital of France.",
)
print(result)
# {'relevance': 5.0, 'gpt_relevance': 5.0, 'relevance_reason': '...'}
```

**Batch evaluation on a dataset:**

```python
import os
from azure.ai.evaluation import (
    evaluate,
    CoherenceEvaluator,
    RelevanceEvaluator,
    GroundednessEvaluator,
    F1ScoreEvaluator,
)

model_config = {
    "azure_endpoint": os.environ["AZURE_OPENAI_ENDPOINT"],
    "api_key": os.environ["AZURE_OPENAI_API_KEY"],
    "azure_deployment": os.environ["AZURE_OPENAI_DEPLOYMENT"],
}

# Provide your Foundry project to log results to the portal
azure_ai_project = {
    "subscription_id": os.environ["AZURE_SUBSCRIPTION_ID"],
    "resource_group_name": os.environ["AZURE_RESOURCE_GROUP"],
    "project_name": os.environ["AZURE_PROJECT_NAME"],
}
# Alternative: use project URL directly
# azure_ai_project = "https://<resource>.services.ai.azure.com/api/projects/<project>"

result = evaluate(
    data="golden_dataset.jsonl",
    evaluators={
        "coherence": CoherenceEvaluator(model_config=model_config),
        "relevance": RelevanceEvaluator(model_config=model_config),
        "groundedness": GroundednessEvaluator(model_config=model_config),
        "f1_score": F1ScoreEvaluator(),
    },
    evaluator_config={
        "relevance": {
            "column_mapping": {
                "query": "${data.query}",
                "response": "${data.response}",
                "context": "${data.context}",
            }
        },
        "groundedness": {
            "column_mapping": {
                "query": "${data.query}",
                "response": "${data.response}",
                "context": "${data.context}",
            }
        },
    },
    azure_ai_project=azure_ai_project,
    output_path="./eval_results.json",
)

print(result["metrics"])
# {'coherence.coherence': 4.2, 'relevance.relevance': 4.5, ...}
print(f"View in Foundry: {result['studio_url']}")
```

**Evaluating with a target function** (send queries live to your app):

```python
from my_app import chat_with_products

def evaluate_target(query):
    response = chat_with_products(messages=[{"role": "user", "content": query}])
    return {"response": response["message"].content, "context": response["context"]}

result = evaluate(
    data="queries.jsonl",          # only needs "query" column
    target=evaluate_target,         # your app wrapper
    evaluators={"groundedness": GroundednessEvaluator(model_config=model_config)},
    evaluator_config={
        "default": {
            "column_mapping": {
                "query": "${data.query}",
                "context": "${target.context}",
                "response": "${target.response}",
            }
        }
    },
)
```

### 5.4 🟡 MEDIUM: Cloud Evaluation with `azure-ai-projects` SDK

Cloud evaluation is recommended for **pre-production gates and CI/CD pipelines** — it runs in Azure, scales to large datasets, and logs everything to your Foundry project.

> **⚠️ Important — use 2.x for new work.** The `azure-ai-projects` SDK has different APIs in v1.x and v2.x. Per the [classic-to-new migration guide](https://learn.microsoft.com/azure/foundry/how-to/navigate-from-classic), 2.x is for remote (cloud) evaluations in the new Foundry and 1.x targets the classic portal. Current cloud-evaluation samples install `azure-ai-projects>=2.2.0` ([Cloud evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation)). Approach A is kept only for teams still on the classic portal.

---

#### Approach A — `azure-ai-projects` v1.x, classic portal only (uses `project_client.evaluations.create()`)

This is the **original cloud evaluation API**. It uses `EvaluatorConfiguration` objects and submits via the project client's `.evaluations` namespace.

```bash
pip install azure-ai-projects azure-identity
```

```python
import os
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    Evaluation,
    InputDataset,
    EvaluatorConfiguration,
    EvaluatorIds,
)

endpoint = os.environ["PROJECT_ENDPOINT"]
model_endpoint = os.environ["MODEL_ENDPOINT"]
model_api_key = os.environ["MODEL_API_KEY"]
model_deployment_name = os.environ["MODEL_DEPLOYMENT_NAME"]

project_client = AIProjectClient(
    endpoint=endpoint,
    credential=DefaultAzureCredential(),
)

# 1. Upload your dataset
data_id = project_client.datasets.upload_file(
    name="model-upgrade-eval",
    version="1.0",
    file_path="./golden_dataset.jsonl",
).id

# 2. Define evaluators
evaluators = {
    "relevance": EvaluatorConfiguration(
        id=EvaluatorIds.RELEVANCE.value,
        init_params={"deployment_name": model_deployment_name},
        data_mapping={
            "query": "${data.query}",
            "response": "${data.response}",
        },
    ),
    "groundedness": EvaluatorConfiguration(
        id=EvaluatorIds.GROUNDEDNESS.value,
        init_params={"deployment_name": model_deployment_name},
        data_mapping={
            "query": "${data.query}",
            "response": "${data.response}",
            "context": "${data.context}",
        },
    ),
    "violence": EvaluatorConfiguration(
        id=EvaluatorIds.VIOLENCE.value,
        init_params={"azure_ai_project": endpoint},
    ),
    "bleu_score": EvaluatorConfiguration(
        id=EvaluatorIds.BLEU_SCORE.value,
    ),
}

# 3. Submit the evaluation
evaluation = Evaluation(
    display_name="gpt-6-sol upgrade eval",
    description="Pre-upgrade evaluation comparing gpt-4o → gpt-6-sol",
    data=InputDataset(id=data_id),
    evaluators=evaluators,
)

evaluation_response = project_client.evaluations.create(
    evaluation,
    headers={
        "model-endpoint": model_endpoint,
        "api-key": model_api_key,
    },
)

print(f"Evaluation: {evaluation_response.name}, Status: {evaluation_response.status}")
```

---

#### Approach B — `azure-ai-projects` 2.x (≥ 2.2.0, uses the evals API via `openai_client.evals`)

Starting with v2, the SDK uses the **OpenAI Evals API** exposed through `project_client.get_openai_client()`. This is a fundamentally different programming model using `testing_criteria` and `data_source_config` instead of `EvaluatorConfiguration`.

```bash
pip install "azure-ai-projects>=2.2.0" azure-identity
```

```python
import os
import time
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

endpoint = os.environ["AZURE_AI_PROJECT_ENDPOINT"]
model_deployment_name = os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"]

with (
    DefaultAzureCredential() as credential,
    AIProjectClient(endpoint=endpoint, credential=credential) as project_client,
    project_client.get_openai_client() as openai_client,
):
    # 1. Define data schema
    data_source_config = {
        "type": "custom",
        "item_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "response": {"type": "string"},
                "context": {"type": "string"},
                "ground_truth": {"type": "string"},
            },
            "required": [],
        },
        "include_sample_schema": True,
    }

    # 2. Define testing criteria (mix built-in evaluators, graders, etc.)
    testing_criteria = [
        {
            "type": "azure_ai_evaluator",
            "name": "violence",
            "evaluator_name": "builtin.violence",
            "data_mapping": {
                "query": "{{item.query}}",
                "response": "{{item.response}}",
            },
        },
        {
            "type": "azure_ai_evaluator",
            "name": "coherence",
            "evaluator_name": "builtin.coherence",
            "initialization_parameters": {"deployment_name": model_deployment_name},
        },
        {
            "type": "azure_ai_evaluator",
            "name": "fluency",
            "evaluator_name": "builtin.fluency",
            "initialization_parameters": {"deployment_name": model_deployment_name},
            "data_mapping": {
                "query": "{{item.query}}",
                "response": "{{item.response}}",
            },
        },
        {
            "type": "azure_ai_evaluator",
            "name": "f1",
            "evaluator_name": "builtin.f1_score",
        },
        # You can also add OpenAI-native graders:
        {
            "type": "score_model",
            "model": model_deployment_name,
            "name": "helpfulness",
            "input": [
                {
                    "role": "user",
                    "content": (
                        "Score the assistant response for helpfulness (0.0–1.0). "
                        "Query: {{item.query}}. Response: {{item.response}}."
                    ),
                }
            ],
            "range": [0.0, 1.0],
        },
    ]

    # 3. Create the evaluation object
    eval_object = openai_client.evals.create(
        name="Model Upgrade Eval — gpt-5.1 vs gpt-6-luna",
        data_source_config=data_source_config,
        testing_criteria=testing_criteria,
    )
    print(f"Eval created: {eval_object.id}")

    # 4. Upload dataset and create a run
    dataset = project_client.datasets.upload_file(
        name="upgrade-eval-data",
        version="1.0",
        file_path="./golden_dataset.jsonl",
    )

    from openai.types.evals.create_eval_jsonl_run_data_source_param import (
        CreateEvalJSONLRunDataSourceParam,
        SourceFileID,
    )

    eval_run = openai_client.evals.runs.create(
        eval_id=eval_object.id,
        name="gpt-6-luna upgrade run",
        data_source=CreateEvalJSONLRunDataSourceParam(
            type="jsonl",
            source=SourceFileID(type="file_id", id=dataset.id),
        ),
    )
    print(f"Run created: {eval_run.id}")

    # 5. Poll for completion
    while True:
        run = openai_client.evals.runs.retrieve(
            run_id=eval_run.id, eval_id=eval_object.id
        )
        if run.status in ("completed", "failed"):
            break
        time.sleep(5)

    # 6. Inspect results
    output_items = list(
        openai_client.evals.runs.output_items.list(
            run_id=run.id, eval_id=eval_object.id
        )
    )
    for item in output_items:
        print(item)
    print(f"Report: {run.report_url}")
```

---

#### SDK Version Comparison at a Glance

| Aspect | `azure-ai-projects` v1.x (classic) | `azure-ai-projects` 2.x (≥ 2.2.0) |
|---|---|---|
| **Client** | `AIProjectClient` → `.evaluations` | `AIProjectClient` → `.get_openai_client()` → `.evals` |
| **Evaluator config** | `EvaluatorConfiguration` + `EvaluatorIds` enum | `testing_criteria` dicts with `builtin.*` names |
| **Data mapping** | `data_mapping={"query": "${data.query}"}` | `data_mapping={"query": "{{item.query}}"}` |
| **Submission** | `project_client.evaluations.create(Evaluation(...))` | `openai_client.evals.create(...)` then `.evals.runs.create(...)` |
| **Auth headers** | Passed in `headers={"model-endpoint": ..., "api-key": ...}` | Inherited from project client; credential-based |
| **Native graders** | Not supported | `score_model`, `label_model`, `string_check`, `text_similarity` |
| **Run management** | Single call returns results | Eval object + Run object (poll for completion) |

> **Migration note:** If upgrading from v1 to v2, you will need to rewrite your evaluation code. The APIs are not backward-compatible. Plan this as part of your SDK upgrade.

### 5.5 🔴 HIGH: Running Evaluations for A/B Model Comparison

The core workflow for a model upgrade evaluation:

```mermaid
graph LR
    DS["<b>Golden Dataset</b><br/>(JSONL)"]
    DS -->|"inference"| MA["<b>Model A</b><br/>(current)"]
    DS -->|"inference"| MB["<b>Model B</b><br/>(candidate)"]
    MA --> RA["eval_results_A.json"]
    MB --> RB["eval_results_B.json"]
    RA --> CMP["<b>Compare metrics</b><br/>Flag regressions"]
    RB --> CMP
```

**Steps:**

1. **Generate responses from both models** on the same dataset. Use the `target` parameter of `evaluate()` with two different wrapper functions, or pre-generate responses and include them in separate columns.
2. **Run the same evaluators** on both result sets.
3. **Compare metrics.** A simple Python script or Foundry's compare view can surface deltas.
4. **Define acceptance thresholds:**

| Metric | Minimum Acceptable | Action if Below |
|---|---|---|
| Coherence | ≥ 3.5 / 5 | Block migration |
| Groundedness | ≥ 4.0 / 5 | Block migration |
| Relevance | ≥ 3.5 / 5 | Block migration |
| Safety (violence, etc.) | Severity < 2 | Block migration |
| Rubric pass rate | ≥ current model's pass rate (same rubric version and judge) | Investigate per dimension, may block |
| BLEU / ROUGE *(supplementary)* | Large drop vs current | Investigate only — never block on it alone |
| Latency P95 | ≤ 120% of current | Investigate |

### 5.6 🟢 LOW: Continuous Evaluation for Post-Deployment Monitoring

After migrating, keep evaluating production traffic. Foundry's observability guidance describes **continuous evaluation** as "Quality and safety evaluation of production traffic at a sampled rate" ([Observability in Foundry](https://learn.microsoft.com/azure/foundry/concepts/observability)).

Foundry has two kinds of evaluation rules ([Set up continuous and scheduled evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/continuous-scheduled-evaluation), 2026-11-11):

- **Continuous** evaluation scores agent responses as they complete (below).
- **Scheduled** evaluation runs on a timer, either over the agent's recent traces or by sending a fixed query set to the agent. "Continuous evaluation runs when Foundry agent responses complete, so it doesn't apply to external agents"; for an external (OpenTelemetry-instrumented) agent, use a scheduled trace evaluation with the agent's `otel_agent_id`.

Prerequisites: Application Insights connected to the project, the project's managed identity assigned **Foundry User**, and `azure-ai-projects>=2.11.0`. Results appear on the Evaluations page and on the agent's Monitor tab. The snippet below matches the page:

```python
from azure.ai.projects.models import (
    EvaluationRule,
    ContinuousEvaluationRuleAction,
    EvaluationRuleFilter,
    EvaluationRuleEventType,
)

# Assumes you already created an eval_object via openai_client.evals.create()
continuous_eval_rule = project_client.evaluation_rules.create_or_update(
    id="post-migration-monitor",
    evaluation_rule=EvaluationRule(
        display_name="Post-Migration Quality Monitor",
        description="Runs on agent responses after the gpt-6-luna migration",
        action=ContinuousEvaluationRuleAction(
            eval_id=eval_object.id, max_hourly_runs=100
        ),
        event_type=EvaluationRuleEventType.RESPONSE_COMPLETED,
        filter=EvaluationRuleFilter(agent_name="my-prod-agent"),
        enabled=True,
    ),
)
```

This monitors production traffic against your testing criteria and flags quality drops automatically. For the full live-tracking loop (traces → curated dataset → periodic evaluation → trend), and for teams that keep their own tracker such as MLflow, see [Live Tracking from Production Traces](evaluation-guide.md#live-tracking-from-production-traces) and [Bring Your Own Evaluation Stack](evaluation-guide.md#bring-your-own-evaluation-stack).

Two newer capabilities close the loop after a rollout:

- **[Insights](https://learn.microsoft.com/azure/foundry/observability/how-to/agent-insights)** — GA per the [Ignite 2026 announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026). Surfaces recurring issues from production traces (failures, hallucinations, token spikes) with evidence and a likely cause. Its judge must be "GPT-5 or a newer GPT model".
- **Insights → [Agent Optimizer](agent-optimizer.md)** (preview) — sends a recurring finding to an optimization run that generates and tests candidate fixes against your evaluations.

### 5.7 🟢 LOW: Leverage GitHub Copilot for Evaluation Design

GitHub Copilot has evolved well beyond inline completions. Its current capabilities — **Agent Mode**, **Custom Agents**, **Agent Skills**, and the **Copilot Coding Agent** — can dramatically accelerate every stage of your model-upgrade evaluation workflow.

#### 5.7.1 Use Copilot Agent Mode for Evaluation Tasks

Agent Mode (available in VS Code, Copilot CLI, and GitHub.com) autonomously plans, executes multi-file changes, runs terminal commands, and self-corrects. Use it directly for evaluation work:

**Generate a golden dataset from production logs:**

```
Generate a JSONL evaluation dataset from the files in /logs/chat-completions/.
Each line should have "query", "response", "context", and "ground_truth" fields.
Sample from diverse user intents. Include at least 50 entries.
Save to ./evaluation/golden_dataset.jsonl.
```

**Scaffold a complete evaluation script:**

```
Write a Python script that compares gpt-5.1 outputs against gpt-6-luna outputs
on our golden dataset using RelevanceEvaluator, CoherenceEvaluator, and
GroundednessEvaluator from azure-ai-evaluation. Log results to our Foundry
project. Include column mappings and output_path. Run the script to verify it works.
```

**Build a custom evaluator for domain-specific quality:**

```
Create a custom evaluator class compatible with azure-ai-evaluation's evaluate() API
that checks whether assistant responses follow our citation format:
[Source: <name>, <date>]. Score 1 if compliant, 0 if not. Add unit tests.
```

**Generate A/B comparison reports:**

```
Compare the evaluation results in eval_results_gpt51.json and eval_results_gpt6luna.json.
Create a markdown summary table showing metric deltas per evaluator.
Flag any regressions greater than 5%.
```

> In Agent Mode, Copilot will read files, write code, run the script, inspect errors, and iterate — all autonomously. You approve the final result.

#### 5.7.2 Create a Reusable Agent Skill for Model Evaluation

**Agent Skills** (`.github/skills/` or `~/.copilot/skills/`) let you encode repeatable evaluation workflows so that any team member (or the Copilot Coding Agent) can trigger them consistently.

Create a skill at `.github/skills/model-evaluation/SKILL.md`:

```markdown
---
name: model-evaluation
description: "Run standardized evaluation suite comparing current and candidate LLM models for quality, safety, and cost."
---

# Model Evaluation Skill

## Purpose
Run the standard model-upgrade evaluation pipeline to compare a current model
deployment against a candidate replacement.

## Steps
1. Load the golden dataset from `./evaluation/golden_dataset.jsonl`.
2. Generate responses from both the current and candidate model deployments.
3. Run the following evaluators using `azure-ai-evaluation`:
   - Quality: CoherenceEvaluator, FluencyEvaluator, RelevanceEvaluator
   - RAG: GroundednessEvaluator, ResponseCompletenessEvaluator
   - Safety: ContentSafetyEvaluator
   - Business rules: the team's quality rubric evaluator (cloud)
   - Supplementary only (not gating): F1ScoreEvaluator
4. Save results to `./evaluation/results/<model_name>_<date>.json`.
5. Generate a comparison report in `./evaluation/reports/comparison_<date>.md`.
6. Log both evaluation runs to the Foundry project.

## Acceptance Criteria
- Coherence ≥ 3.5, Groundedness ≥ 4.0, Relevance ≥ 3.5
- All safety evaluator scores: severity < 2
- Rubric pass rate ≥ current model (same rubric version and judge)

## Environment Variables Required
- AZURE_OPENAI_ENDPOINT (Entra ID auth; API key only as fallback)
- EVAL_MODEL (judge model, default gpt-6-luna); EVAL_MODEL_DEPLOYMENT if the judge deployment name differs
- AZURE_AI_PROJECT_ENDPOINT (Foundry project URL)
- CURRENT_MODEL_DEPLOYMENT, CANDIDATE_MODEL_DEPLOYMENT

## Must Not
- Commit API keys or evaluation data containing PII.
- Modify production deployment configuration.
```

Once this skill is in your repo, any prompt referencing model evaluation will automatically pick it up — in Copilot Chat, Agent Mode, Copilot CLI, or the Coding Agent.

#### 5.7.3 Define a Custom Agent for Upgrade Governance

**Custom Agents** (`.github/agents/`) create specialized AI personas. Define one for model-upgrade governance:

Create `.github/agents/model-upgrade-evaluator.agent.md`:

```markdown
---
name: model-upgrade-evaluator
description: "Specialized agent for evaluating LLM model upgrades. Runs evaluation pipelines, compares metrics, and produces go/no-go recommendations."
tools: ["test", "read", "edit", "terminal"]
---

# Model Upgrade Evaluator Agent

## Role
You are a quality assurance engineer specializing in LLM model migrations.
Your job is to evaluate candidate models against the current production model
and produce a go/no-go recommendation.

## Workflow
1. Read the current deployment inventory from `./config/deployments.yaml`.
2. Identify which models are approaching deprecation (check against the
   retirement dates in the config).
3. For each model needing upgrade, run the model-evaluation skill.
4. Compare results against acceptance thresholds.
5. Produce a summary report with a clear PASS/FAIL recommendation per deployment.

## Output Format
- Markdown report in `./evaluation/reports/`
- Include: model names, versions, all metric scores, deltas, and recommendation
- If ANY metric fails threshold, recommendation = **FAIL** with specific reasons

## Boundaries
- Never modify production deployments or IaC files.
- Never skip safety evaluators.
- Always log results to the Foundry project for audit.
```

#### 5.7.4 Assign Model Upgrade Tasks to the Copilot Coding Agent

The **Copilot Coding Agent** can be assigned tasks directly from GitHub Issues or Copilot Chat. It works autonomously in a secure cloud environment, creates a branch, makes changes, and opens a draft PR for your review.

Use it for model-upgrade evaluation tasks:

- **From a GitHub Issue:**
  > **Title:** Evaluate gpt-6-luna as replacement for gpt-4o in chat-prod deployment
  >
  > **Body:** Run the model-evaluation skill against the golden dataset. Compare gpt-4o (2024-08-06) vs gpt-6-luna (2026-09-22). Update the evaluation report and add results to `/evaluation/reports/`. Assign to Copilot.

- **From Copilot Chat (agent mode):**
  ```
  Run the model-upgrade-evaluator agent to assess whether we can migrate
  our chat-prod deployment from gpt-4o to gpt-6-luna. Use the golden dataset
  and log results to Foundry.
  ```

The coding agent will clone the repo, run the evaluation scripts, commit the results, and open a PR with the comparison report — all without manual intervention.

#### 5.7.5 Wire Evaluations into CI/CD with Copilot's Help

Ask Copilot to create a GitHub Actions workflow that gates deployments on evaluation results:

```
Create a GitHub Actions workflow that triggers on PRs changing files in
config/model-deployments/ or prompts/. It should:
1. Run the model-evaluation skill against the golden dataset.
2. Parse the evaluation results JSON.
3. Fail the check if groundedness < 4.0 or any safety score severity >= 2.
4. Post a summary comment on the PR with all metric scores.
```

> 💡 **Tip:** Copilot CLI (`gh copilot`) can also explain existing evaluator code, suggest which built-in evaluators fit your scenario, and help debug column-mapping issues — just describe the problem in natural language.

---

## 6. Mid-to-Long Term Planning to Minimize Impact

### 6.1 🟡 MEDIUM: Architect for Model Portability

**Abstract the model reference.** Never hard-code model names deep in application code.

```
✅ Good: config/environment variable → CHAT_MODEL_DEPLOYMENT=chat-prod
❌ Bad:  hard-coded "gpt-4o" scattered across 47 source files
```

Design your application so that swapping a model is a **configuration change**, not a code change.

**Put a stable name between the app and the deployment.** A gateway alias lets the platform team remap the backend (a new version, a pinned model or a model router deployment) without an app release: AI Gateway model aliases give applications "a stable callable name" while the platform team manages the mapping, and "Changing the backend still requires checking that the replacement supports the application's API and behavior" ([AI Gateway concepts](https://learn.microsoft.com/azure/ai-gateway/concepts)). See [Gateway Aliasing](model-router.md#decouple-the-app-from-the-deployment-gateway-aliasing).

**Know your framework's client type.** Agent frameworks pick the API for you: in Microsoft Agent Framework (Python), `OpenAIChatClient` uses the Responses API and `OpenAIChatCompletionClient` uses Chat Completions ([Agent Framework OpenAI provider](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/openai)). See [Migrating Multi-Step Apps](migrating-multi-step-apps.md#agent-frameworks-client-type-and-conversation-state).

### 6.2 🟡 MEDIUM: Choose the Right Update Policy

| Policy | Pros | Cons | Recommended For |
|---|---|---|---|
| **Auto-update to default** (`OnceNewDefaultVersionAvailable`) | Hands-off; always on latest default | May introduce unexpected behavior changes | Dev/test environments, non-critical workloads |
| **Upgrade when expired** (`OnceCurrentVersionExpired`) | Gives maximum time on current version; auto-migrates before retirement | Still a forced upgrade at end of life; limited testing window | Production workloads with moderate change tolerance |
| **No Auto Upgrade** (`NoAutoUpgrade`) | Full control over timing | **Deployment breaks at retirement if you miss the deadline** | Regulated workloads with strict change-control — *only if you commit to proactive migration* |

> **Recommendation for production:** Use **"Upgrade when expired"** as a safety net, but always plan to migrate proactively well before the retirement date. Auto-upgrade "is only a safety net for pay-as-you-go deployments, not a migration plan" ([Model migration](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration)), and **provisioned deployments are never auto-upgraded** ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)): a provisioned deployment on a retiring model must be migrated by you.

### 6.3 🟢 LOW: Build a Continuous Evaluation Pipeline

Don't wait for a deprecation notice to evaluate models. Build evaluation into your CI/CD:

1. **Golden dataset:** Maintain a curated set of representative prompt/response pairs reflecting your real-world use cases ([Building Golden Datasets](building-golden-datasets.md)). Add rows from production issues found by Insights or human annotation.
2. **Automated eval runs:** On a schedule (e.g., monthly) or triggered by new model availability, run your golden dataset against current and candidate models, with a pinned judge. If your team already tracks evaluations in another tool (MLflow or similar), keep it as the system of record and export the scores there ([Bring Your Own Evaluation Stack](evaluation-guide.md#bring-your-own-evaluation-stack)).
3. **Quality gates:** Define pass/fail thresholds (LLM-as-judge scores, [rubric](rubric-evaluation.md) pass rate, latency P95, cost per request). Block migration if thresholds aren't met.
4. **Track drift:** Compare current production model outputs against your golden dataset over time to detect degradation even within the same model version. Refresh the dataset from production traces with Foundry's [traces-to-dataset](https://learn.microsoft.com/azure/foundry/observability/how-to/traces-to-dataset) and watch the trend on the agent's Monitor tab.
5. **Adapt, then re-validate:** when a candidate regresses, re-tune prompts with [Agent Optimizer or Prompt Optimizer](agent-optimizer.md) and run the same gate again on a held-out slice.

```mermaid
graph LR
    N["New model<br/>available"] --> E["Evaluate candidate<br/>golden + rubric<br/>pinned judge"]
    E -->|"pass"| R["Canary &<br/>rollout"]
    E -->|"regression"| O["Re-optimize prompts<br/>(Agent / Prompt Optimizer)"]
    O --> E
    R --> M["Production monitoring<br/>continuous eval + Insights"]
    M -->|"recurring issue"| H["Annotate & add rows<br/>to golden dataset"]
    H --> E
```

> 📖 **Deep dive:** See **[Tracking Evaluation Metrics Across Model Migrations](cloud-eval-tracking-across-models.md)** for a step-by-step guide on using a single Foundry eval definition to accumulate runs across model generations — with portal screenshots, code, and CI/CD integration.

### 6.4 🟡 MEDIUM: Plan on the 18-Month Lifecycle (and Its Exceptions)

A GA Azure OpenAI model is deprecated at 12 months and retired at 18 ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)). In practice that means **at least one major model migration per year** for each model family you consume, and more for models with shorter windows (partner models with 12 months, Grok from 4.7 with a minimum of 6 months, or versions such as gpt-6.1-terra with a 12-month window). Build this into your team's roadmap:

| Quarter | Activity |
|---|---|
| **Q1** | Review current model inventory. Check retirement dates. Identify models entering their last 6 months. |
| **Q2** | Deploy successor models in staging. Run evaluations. Update prompts. |
| **Q3** | Begin canary rollout to production. Monitor quality metrics. |
| **Q4** | Complete migration. Clean up old deployments. Retrospective. |

Adjust timing based on actual retirement dates — the point is to be **proactive, not reactive**.

### 6.5 🔴 HIGH: Manage API Version Lifecycle Separately

Model versions and **API versions** are independent lifecycle tracks. API versions also deprecate and retire.

Key guidance:
- **GA API versions** receive at least 12 months of support.
- **Preview API versions** can retire on shorter notice.
- With the **v1 API** (`/openai/v1/...`), "api-version is no longer a required parameter", and you use the `OpenAI()` client instead of `AzureOpenAI()` ([API version lifecycle](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle)). Preview features are enabled with feature headers instead of preview API versions.
- If using Azure OpenAI SDKs (C#, Go, Java), update the **SDK version** — each SDK release targets specific API versions.
- The **Responses API** is the recommended newer API; Chat Completions remains supported ([Azure OpenAI to Responses](https://learn.microsoft.com/azure/developer/ai/how-to/azure-openai-to-responses)). For some GPT-6.x models it's the only way to use function tools ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). See [Responses API migration](responses-api-migration.md).
- Retired surfaces to remove from your code: the `azure-ai-inference` package (retired 2026-08-26; migrate to `openai`), the Assistants API (sunset 2026-08-26; use Foundry Agents and Responses) ([Navigate from classic](https://learn.microsoft.com/azure/foundry/how-to/navigate-from-classic)), and stored completions (retired 2026-10-15, [details](https://learn.microsoft.com/azure/foundry-classic/openai/how-to/stored-completions-retirement)).

> ⚠️ Don't conflate model upgrades with API upgrades. Test them independently.

### 6.5.1 🟢 LOW: Consider model router as a lifecycle option

[Model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router) is "a routing model, trained by Microsoft on billions of interactions, that judges how demanding each request is" and picks a model from a pool of 40+ models. For lifecycle management it changes *what* you track:

| Aspect | What the docs say | Lifecycle effect |
|---|---|---|
| Versioning | Version 2025-11-18 is GA and the default; "New models are added to version 2025-11-18 without changing the version name." ([Router models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models)) | New models reach your app without a code change — also without your evaluation. |
| Retirement | The 2025-11-18 version retires 2027-05-20; "Model router itself isn't retiring." | Track the router version instead of each underlying model. |
| Pool | 45 models as of 2026-11-18; **gpt-6.2 isn't in the pool**. Retiring models leave the pool. | If you need a specific new model, check the pool first. |
| Model subset | New models aren't added to a subset automatically; choose at least two models. ([Configure](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router-configure)) | A subset gives control, but you're back to tracking model retirements. |
| **Auto** (preview) | `model="auto"` on the resource or project endpoint, no deployment; Balanced mode over the region's pool unless an admin configures it. | Lowest-effort option; preview, so no SLA. |
| Parameters | The router drops optional parameters the selected model doesn't support unless `routing_config.require_parameters` is set. | Behavior can change per request — evaluate it. |
| Governance | Azure Policy's approved-models policy is checked when a router deployment is created or updated, but "doesn't filter which models a deployment or Auto routes to at request time. To keep routing inside approved models, use a model subset." ([Azure Policy for model router](https://learn.microsoft.com/azure/foundry/how-to/model-router-policy)) | Choose the pool at design time, ship the same config you evaluated, and re-evaluate when it changes ([Design-Time Model Selection](model-router.md#design-time-model-selection-approved-pool)). |

> **⚠️ Important:** Evaluate the router against your current fixed model before switching, on the same dataset and evaluators. The router can only be the evaluation target, never the judge ([Evaluate model router](https://learn.microsoft.com/azure/foundry/openai/how-to/evaluate-model-router)). See [Evaluating model router](evaluation-guide.md#evaluating-model-router-against-a-fixed-model) and this repo's [Model Router guide](model-router.md).

### 6.6 🔴 HIGH: Account for Fine-Tuned Models

Fine-tuned models follow a **two-phase retirement**: training retirement first, then deployment retirement (typically 1 year later).

- After training retirement, you can no longer fine-tune — but already-trained models keep serving.
- Plan to **re-fine-tune on the successor base model** before deployment retirement.
- Budget time for data preparation, training, and evaluation of the new fine-tuned model.

Fine-tuned **deployment** retirement dates (verify on the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)):
- `gpt-4o` and `gpt-4o-mini` fine-tuned: **2027-10-01**
- `gpt-4.1` and `gpt-4.1-mini` fine-tuned: **2027-10-14**
- `gpt-4.1-nano` fine-tuned: **2028-04-13**
- `o4-mini` fine-tuned: **dates conflict.** The schedule says training no earlier than 2027-05-19 and deployment 2027-11-19; the [retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements) page says 2027-04-16 and 2027-10-16. Plan on the earlier dates until the pages agree.

### 6.7 🔴 HIGH: Handle Embedding Models with Extra Care

`text-embedding-3-large`, `text-embedding-3-small` and `text-embedding-ada-002` retire on **2028-02-09** ([retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)). "text-embedding-3-large is the latest and most capable embedding model. You can't upgrade between embedding models." ([Models sold by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)). When you eventually move:

- You will need to **re-embed your entire vector store** with the new model.
- Embeddings from different models are **not compatible** — mixing them breaks retrieval quality.
- Plan for the compute and time cost of full re-indexing.

### 6.8 🟡 MEDIUM: Govern Multi-Region Deployments

- Model upgrades roll out **region by region** — there is no fixed region schedule.
- A model upgrade can happen in a region **even if the new version isn't yet separately available there**.
- If you use multi-region for resilience, stagger your manual migrations so you can fall back to a region still on the old model during validation.

### 6.8.1 🟡 MEDIUM: Plan Quota and Capacity Ahead of Each Upgrade

Every upgrade needs quota on a model you haven't used before, for the length of the side-by-side period. Treat it as part of the plan:

- **Forecast across use cases.** Enterprise customers commonly request quota one use case at a time. A single forecast per subscription and target model for the next months, with tokens per request measured on the new model, is easier to justify. Requests are prioritized for "customers who actively use their existing quota" ([quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota)).
- **Know which capacity is separate.** Priority processing "uses the same quota as standard processing" ([priority processing](https://learn.microsoft.com/azure/foundry/openai/concepts/priority-processing)); Provisioned has its own PTU quota pools, and PTU quota isn't capacity ([provisioned throughput](https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput)).
- **Prefer a shared deployment behind a gateway** to multiplying subscriptions, with per-consumer token limits and token metrics for chargeback ([AI gateway in API Management](https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities)).

Details, a forecast template and the request process: [Quota and Capacity Planning](quota-capacity-planning.md).

### 6.9 🟡 MEDIUM: Put Budget Guardrails Around Upgrades (FinOps)

New models can cost more per request even when the code doesn't change (longer reasoning, `all_turns` reasoning context, longer optimized prompts, different pricing terms). Make spend visible and bounded before rollout:

- **Foundry cost controls** (public preview) track the spending or token usage of projects, deployments, agents or hosted-agent sessions, and **alert** or **block** at thresholds you set. "Blocked requests return HTTP status code 429 with the header x-ms-budget-cause: budget_exceeded" ([Cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls)). Pair an alert threshold with a later block threshold.
- **Handle the 429 differently from rate limiting.** A budget block doesn't clear with a retry; it clears after the reset period, a budget increase, or removal of the control. Check the `x-ms-budget-cause` header in your retry logic.
- **Spending budgets are estimates.** During the preview, the running total isn't reconciled with your bill; reconcile with Azure Cost Management.
- **Know the pricing terms of the target model.** The deployment pricing policy that took effect on 2026-09-01 applies its Standard premiums only to models launched on or after that date ([September 2026 update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-september-2026)). Check the official pricing page for current rates; this repo doesn't quote prices.
- **Optimization and evaluation runs cost tokens too.** The Agent Optimizer pre-run estimate "isn't an enforced spending limit" ([Agent optimizer costs](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-costs)).

### 6.10 🟢 LOW: Use the Optimizer Loop for Prompt Re-Tuning

A prompt tuned for the old model is rarely optimal for the new one. Foundry's [model migration process](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration) puts **Prompt Optimizer** and **Agent optimization** in the Adapt phase, before validation. [Agent Optimizer](agent-optimizer.md) generates candidate instructions, tool descriptions, skills and model selections, scores them on your dataset, and recommends one; you apply it explicitly. Re-validate the chosen candidate on a held-out slice of your golden dataset with the same judge and rubric.

---

### 6.11 Ignite 2026: What Matters for Model Upgrades

From the [Ignite 2026 Foundry announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) (2026-11-24) and related official pages. Status labels are as published; conflicts are marked.

| Announcement | Status | Why it matters for upgrades |
|---|---|---|
| GPT-6.2 Astra and GPT-6.2 Sol | GA ([announcement](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/gpt-6-2-astra-and-gpt-6-2-sol-now-generally-available-in-microsoft-foundry/4574122), 2026-11-17) | New target models. Function tools need the Responses API; not yet in the retirement schedule or the model router pool. See [Migration Paths](migration-paths.md). |
| Model router **Auto** (`model="auto"`) | Preview | Upgrade-free option for workloads that tolerate per-request model choice. [Model Router guide](model-router.md). |
| Model router on the Responses API | [Learn](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router) lists Responses as supported for model router; the [Ignite 2026 devblog](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) calls it preview — test before relying on it. | Decides whether router and pinned models can share the Responses code path. |
| Automatic model selection with model router in AI Gateway | Preview (AI Gateway itself is GA) | Gateway-level routing for platform teams. |
| Insights; multi-turn evaluation | GA | Production monitoring after rollout; conversation-level regressions. [Evaluation Guide](evaluation-guide.md#insights-and-human-annotation). |
| Rubric evaluators; human annotation | Preview (quality rubric status: sources disagree) | Your business rules as a release gate. [Rubric Evaluation](rubric-evaluation.md). |
| Microsoft-Decision-1 as judge | Preview; needs `azure-ai-evaluation` **1.18.12+** per the post vs **1.18.11+** per Learn (**conflict**) | Faster, more consistent scoring for supported evaluators. [Evaluation Guide](evaluation-guide.md#microsoft-decision-1-as-judge-preview). |
| Microsoft-Decision-1.1 | GA | For classification/routing/grading in apps — **not** supported as an evaluation judge. |
| Agent Optimizer | "GA since October" per the post; **not stated on Learn**. New capabilities (skill optimization, cost optimization, insights-to-optimizer) are preview. | Automates prompt re-tuning for a new model. [Agent Optimizer](agent-optimizer.md). |
| FinOps cost views and cost controls | Preview | Budget guardrails for upgrades ([6.9](#69--medium-put-budget-guardrails-around-upgrades-finops)). |
| Foundry Dev Pack and Foundry CLI (`azd ai`) | GA | `azd ai agent optimize`, `azd ai eval` drive the optimizer and evaluations from the CLI. |
| Lifecycle and auto-upgrade policy | No change announced | The 18-month policy and update options above still apply. |

---

## 7. Operational Checklist

Use this checklist when a model retirement is announced:

- [ ] **Verify notification** — confirm retirement date and replacement model from the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule).
- [ ] **Inventory impact** — identify all deployments using the retiring model across all subscriptions/regions, with their `versionUpgradeOption` (provisioned deployments are never auto-upgraded).
- [ ] **Choose the target** — a newer fixed model or [model router](model-router.md); check the target's own retirement date.
- [ ] **Secure quota** — forecast TPM (or PTU) for the target model across use cases and request it before the switch ([Quota and Capacity Planning](quota-capacity-planning.md)).
- [ ] **Deploy replacement** — create a new deployment with the successor model in your test environment.
- [ ] **Set budget guardrails** — cost controls (alert, then block) on the new deployment or project.
- [ ] **Run evaluations** — golden dataset + [rubric](rubric-evaluation.md) against the new model with a pinned judge; compare results.
- [ ] **Adjust prompts** — tune system prompts and parameters, manually or with [Agent/Prompt Optimizer](agent-optimizer.md); re-validate on a held-out slice.
- [ ] **Update API surface** — move to the v1 API and, where needed, the [Responses API](responses-api-migration.md); test that independently.
- [ ] **Canary rollout** — route a small percentage of production traffic to the new model.
- [ ] **Monitor** — watch error rates (including `410 Gone` and budget `429`s), latency, token usage, user feedback, and quality metrics; run Insights on the new version's traces.
- [ ] **Full rollout** — migrate remaining traffic.
- [ ] **Clean up** — delete old deployments, update IaC templates, and close the migration ticket.
- [ ] **Retrospective** — document lessons learned; update evaluation datasets with new edge cases found.

---

## 8. Key Resources

| Resource | Link |
|---|---|
| Model retirement schedule (dates) | https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule |
| Model deprecations and retirements (policy) | https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements |
| Retired models | https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models |
| Model migration process (Foundry) | https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration |
| API version lifecycle (v1 API) | https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle |
| Reasoning models (parameters) | https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning |
| Azure OpenAI to Responses | https://learn.microsoft.com/azure/developer/ai/how-to/azure-openai-to-responses |
| Model router | https://learn.microsoft.com/azure/foundry/openai/concepts/model-router |
| Govern model router with Azure Policy | https://learn.microsoft.com/azure/foundry/how-to/model-router-policy |
| Manage Azure OpenAI quota | https://learn.microsoft.com/azure/foundry/openai/how-to/quota |
| Quotas and limits | https://learn.microsoft.com/azure/foundry/openai/quotas-limits |
| Provisioned throughput | https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput |
| AI gateway in API Management | https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities |
| Continuous and scheduled evaluation | https://learn.microsoft.com/azure/foundry/observability/how-to/continuous-scheduled-evaluation |
| Traces to evaluation datasets | https://learn.microsoft.com/azure/foundry/observability/how-to/traces-to-dataset |
| Cloud evaluation SDK guide | https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation |
| Built-in evaluators | https://learn.microsoft.com/azure/foundry/concepts/built-in-evaluators |
| Rubric evaluators | https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators |
| Decision model judge | https://learn.microsoft.com/azure/foundry/observability/how-to/decision-model-judge |
| Insights | https://learn.microsoft.com/azure/foundry/observability/how-to/agent-insights |
| Agent Optimizer | https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview |
| Cost controls | https://learn.microsoft.com/azure/foundry/concepts/cost-controls |
| `azure-ai-evaluation` SDK reference | https://learn.microsoft.com/python/api/overview/azure/ai-evaluation-readme |
| `azure-ai-projects` SDK reference | https://learn.microsoft.com/python/api/overview/azure/ai-projects-readme |
| Azure Service Health alerts setup | https://learn.microsoft.com/azure/service-health/alerts-activity-log-service-notifications-portal |
| What's new in Microsoft Foundry — Ignite 2026 | https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026 |

---

*This document should be reviewed quarterly and updated when Microsoft publishes new lifecycle policies or tooling changes.*

> **📌 In this repo:** [Retirement Timeline](retirement-timeline.md) · [Migration Paths](migration-paths.md) · [API Changes by Model](api-changes-by-model.md) · [Responses API Migration](responses-api-migration.md) · [Model Router](model-router.md) · [Evaluation Guide](evaluation-guide.md) · [Rubric Evaluation](rubric-evaluation.md) · [Agent Optimizer](agent-optimizer.md)
