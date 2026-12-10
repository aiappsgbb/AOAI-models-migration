# Getting Started

> Last verified: December 2026

This guide walks you through setting up the repository and running your first model upgrade evaluation: any current model (for example `gpt-4o`, `gpt-4.1` or an older GPT-5.x) against a newer one or [model router](model-router.md).

---

## Prerequisites

1. **Azure OpenAI / Microsoft Foundry resource** with deployments for your source and target models (for example `gpt-4o` and `gpt-6.2-sol`), plus a judge deployment (default `gpt-6-luna`)
2. **Python 3.10+**
3. **Azure CLI** installed and authenticated

---

## Setup

### 1. Clone the Repository

```bash
git clone https://github.com/aiappsgbb/AOAI-models-migration.git
cd AOAI-models-migration
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `openai` — the `OpenAI()` client for the v1 API (`/openai/v1/`) and `AzureOpenAI()` for legacy models
- `azure-identity` — Entra ID authentication
- `azure-ai-evaluation` — local evaluation SDK (1.18.12+ so Microsoft-Decision-1 can be used as a judge)
- `azure-ai-projects` (2.x) — Microsoft Foundry cloud evaluation, rubric evaluators, Agent Optimizer
- `python-dotenv`, `pyyaml`, `pandas`, `numpy`, `chainlit` — config, Prompty parsing, reports, the RAG sample
- `pytest` — offline unit tests in `tests/`

> **📝 Note:** The `azure-ai-inference` package retired on 2026-08-26; use the `openai` package instead ([migrate from Azure AI Inference](https://learn.microsoft.com/azure/foundry/how-to/model-inference-to-openai-migration)).

### 3. Configure Environment Variables

Copy the template and fill in your values (`.env_example` lists every supported variable):

```bash
cp .env.template .env
```

Minimal `.env`:

```env
# Required
AZURE_OPENAI_ENDPOINT=https://YOUR-RESOURCE.cognitiveservices.azure.com/

# Optional: behind an AI gateway (e.g. APIM), use this v1 base URL as-is
# plus AZURE_OPENAI_API_KEY (sent as both Bearer and api-key header)
# AZURE_OPENAI_BASE_URL=https://YOUR-GATEWAY.azure-api.net/models/

# LLM-as-judge (default gpt-6-luna; must differ from the target model)
EVAL_MODEL=gpt-6-luna
# EVAL_MODEL_DEPLOYMENT=judge-prod   # only if the judge deployment name differs

# Deployment names, only if they differ from the model names
# GPT4O_DEPLOYMENT=gpt-4o
# GPT62_SOL_DEPLOYMENT=gpt-6.2-sol
# MODEL_ROUTER_DEPLOYMENT=model-router

# Optional: Foundry project for cloud evaluation and portal dashboards
# AZURE_AI_PROJECT_ENDPOINT=https://YOUR-ACCOUNT.services.ai.azure.com/api/projects/YOUR-PROJECT
# FOUNDRY_JUDGE_DEPLOYMENT=gpt-6-luna
```

> **💡 Tip:** You only need deployments for the source and target models you're actually testing. No `api-version` is needed for v1 models: the v1 API uses `OpenAI()` with a `base_url` ending in `/openai/v1/` ([API version lifecycle](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle)).

### 4. Authenticate with Azure

```bash
az login
```

This repo uses **Microsoft Entra ID** token authentication by default; an API key is used only if you pass one explicitly. `create_client()` in `src/clients.py` picks the client and token scope per model:

| Model | Client | Default token scope |
|---|---|---|
| v1 models (gpt-4.1+, GPT-5.x, GPT-6.x, `model-router`, `auto`) | `OpenAI(base_url=<endpoint>/openai/v1/)`, refreshes tokens itself | `https://ai.azure.com/.default` |
| Legacy models (`gpt-4o`, `gpt-4o-mini`, embeddings) | `AzureOpenAI` with an api-version | `https://cognitiveservices.azure.com/.default` |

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

> **📝 Note:** Official samples use two scopes: `https://ai.azure.com/.default` (v1 API, model router samples) and `https://cognitiveservices.azure.com/.default` (classic migration sample, REST prerequisites). If token acquisition fails with one, set `AZURE_OPENAI_TOKEN_SCOPE` to the other.

---

## Quick Start: Your First Upgrade Test

### Option 1: Run a Pre-built Scenario

The fastest way to validate an upgrade is to run one of the pre-built evaluation scenarios:

```python
from src.evaluate.scenarios import create_rag_evaluator

# Compare gpt-4o (current) with gpt-6.2-sol (candidate) on RAG tasks
evaluator = create_rag_evaluator(
    source_model="gpt-4o",
    target_model="gpt-6.2-sol",
)
report = evaluator.run()
report.print_report()
```

This will:
1. Send 8 built-in RAG test cases to both models
2. Score each response with the LLM judge (`EVAL_MODEL`, default `gpt-6-luna`)
3. Print a comparison report with regressions flagged

### Option 2: Use the Notebooks

For an interactive, step-by-step experience:

1. **Technical migration** — start with [azure_openai_migration_technical.ipynb](../azure_openai_migration_technical.ipynb) to understand API changes and test client configuration.
2. **Evaluation** — then run [azure_openai_evaluation_guide.ipynb](../azure_openai_evaluation_guide.ipynb) to compare model quality.

```bash
jupyter notebook azure_openai_migration_technical.ipynb
```

### Option 3: Call Models Directly

Use the helper functions to call any model with automatic parameter and API adaptation:

```python
from src.clients import create_client, call_model

client = create_client("gpt-6.2-sol")  # Entra ID by default
response = call_model(
    client,
    "gpt-6.2-sol",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Explain quantum computing in one paragraph."},
    ],
    max_tokens=200,   # renamed, and raised to 25,000 on reasoning models unless effort is "none"
    temperature=0.7,  # dropped automatically if the model rejects it
)
print(response.choices[0].message.content)
```

`call_model()` automatically:
- Converts `max_tokens` → `max_completion_tokens` (Chat Completions) or `max_output_tokens` (Responses API)
- Drops sampling parameters (`temperature`, `top_p`, ...) that the model rejects
- Maps `reasoning_effort` to the closest value the model accepts (for example `none` → `low` on models that reject `none`)
- Swaps `system` → `developer` role where needed
- **Routes to the Responses API** when Chat Completions can't serve the request (`needs_responses_api()`), for example tools on gpt-6-astra, gpt-6.1-sol or gpt-6.2, and returns the same `choices[0].message` shape
- Adds model router routing controls when you pass `routing_config` (preview)

Force one API with `api="chat"` or `api="responses"`. See [Responses API Migration](responses-api-migration.md) and [API Changes](api-changes-by-model.md#how-this-repo-handles-it).

### Option 4: Run the Unit Tests

The offline tests in `tests/` check the capability registry, parameter adaptation and Responses routing without calling Azure:

```bash
pytest
```

---

## Project Structure

| Path | Description |
|------|-------------|
| `src/config.py` | Capability registry (`ModelInfo`, `get_model_info`), helpers (`is_v1`, `is_reasoning`, `is_router`, `needs_responses_api`), environment loading (`load_config`) |
| `src/clients.py` | Client factory (`create_client`), `call_model()` with parameter adaptation and Responses API auto-routing |
| `src/evaluate/core.py` | `MigrationEvaluator` class, LLM-as-Judge, comparison reports |
| `src/evaluate/local_eval.py` | Local SDK evaluation using `azure-ai-evaluation` |
| `src/evaluate/foundry.py` | Microsoft Foundry cloud evaluation (`FoundryEvalsClient`) |
| `src/evaluate/custom.py` | Custom evaluators (LLM-as-judge criteria, Prompty, code-based) |
| `src/evaluate/scenarios/` | Pre-built evaluation scenarios (RAG, tool calling, translation, classification) |
| `src/evaluate/prompts/` | System prompts in Prompty format (`.prompty` files) |
| `tests/` | Offline unit tests (`pytest`) |

---

## Troubleshooting

### "Model not found" or "DeploymentNotFound"

Your `.env` deployment names must match exactly what's in your resource. Check with:

```bash
az cognitiveservices account deployment list \
  --name YOUR_RESOURCE_NAME \
  --resource-group YOUR_RG \
  --query "[].{name:name, model:properties.model.name, version:properties.model.version}" \
  -o table
```

### "410 Gone"

The model is retired: "All inference requests return 410 Gone" ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)). Pick a replacement in [Migration Paths](migration-paths.md) and check dates in the [Retirement Timeline](retirement-timeline.md).

### "AuthenticationError" or "401"

Make sure you're logged in and have the right role:

```bash
az login
az account show
```

You need the **Cognitive Services OpenAI User** role on the resource ([API version lifecycle](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle)). Model router Auto needs **Foundry User** (previously named Azure AI User) ([model router quickstart](https://learn.microsoft.com/azure/foundry/openai/how-to/model-router)). If the token scope is rejected, see the scope note above.

### "Temperature is not supported" or tool calls fail on Chat Completions

Reasoning models reject sampling parameters, and gpt-6-astra, gpt-6.1-sol and gpt-6.2 fail on any Chat Completions request that includes tools ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). Use `call_model()`, which strips unsupported parameters and switches to the Responses API, or follow [Responses API Migration](responses-api-migration.md).

### "404" or "Route not found" behind an AI gateway (APIM)

`call_model()` sends tool calls for GPT-6.x models that need it to `/openai/v1/responses` (see [Responses API Migration](responses-api-migration.md#behind-an-ai-gateway-apim)). If the gateway exposes only `chat/completions`, those calls fail with 404. Expose the Responses path on the gateway, and set `AZURE_OPENAI_BASE_URL` to the gateway's v1 URL (used as-is). If you replay encrypted reasoning through API Management, "validate encrypted reasoning replay across your configured backends before relying on it" ([Responses API](https://learn.microsoft.com/azure/foundry/openai/how-to/responses)).

### Responses come back incomplete

Reasoning models need room for reasoning tokens: "reserve at least 25,000 tokens for reasoning and output" and check `status` on every response ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). `call_model()` raises small token caps to this floor unless the effort is `none`.

### Import errors

Run from the repository root with dependencies installed:

```bash
cd AOAI-models-migration
pip install -r requirements.txt
python -c "from src import get_model_info; print(get_model_info('gpt-6.2-sol'))"
```

---

## Next Steps

- **[Migration Paths](migration-paths.md)** — choose your target model
- **[API Changes](api-changes-by-model.md)** — understand the code changes needed
- **[Responses API Migration](responses-api-migration.md)** — move from Chat Completions
- **[Evaluation Guide](evaluation-guide.md)** — run a full evaluation before deploying
- **[Lifecycle Best Practices](llm-upgrade-lifecycle-best-practices.md)** — enterprise-grade upgrade lifecycle

## Upgrade Checklist

A step-by-step checklist for teams starting their first model upgrade:

1. **Align on methodology** — share the [Evaluation Guide](evaluation-guide.md) with stakeholders so everyone understands the hybrid (E2E + task-level) approach.
2. **Choose a data strategy** — decide between real production logs ([APIM / AI Gateway logs, App Insights traces](building-golden-datasets.md)) or synthetic generation. Both are supported. Stored completions retired on 2026-10-15 and are no longer a source.
3. **Pilot one use case** — pick a single production app, build a golden dataset (10–20 cases for a smoke test), and run [`test_e2e.py`](../samples/rag_pipeline/) against it.
4. **Encode your quality bar** — add a [rubric evaluator](rubric-evaluation.md) for business rules that built-in metrics don't cover.
5. **Re-tune prompts for the new model** — for Foundry agents, use [Agent Optimizer](agent-optimizer.md) to generate and score candidate instructions.
6. **Scale golden datasets** — extend to additional use cases. Enable [CI/CD automation](cloud-eval-tracking-across-models.md) for nightly regression detection.
7. **Set up dashboards** — upload evaluation results to [Microsoft Foundry](cloud-eval-tracking-across-models.md) for ongoing monitoring and cross-run comparison.
8. **Establish central visibility** — for organizations with many AI workloads, use one Foundry eval definition per agent or build a [Fabric + Power BI](cloud-eval-tracking-across-models.md) dashboard for cross-org quality tracking.
