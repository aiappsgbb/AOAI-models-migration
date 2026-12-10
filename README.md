# AOAI Models Migration — Azure OpenAI & Foundry Model Upgrade Guide

> Last verified: December 2026

**Move any Azure OpenAI / Microsoft Foundry workload to a newer model, safely and repeatedly.** GPT-4o or GPT-4.1 to GPT-5.x / GPT-6.x, older GPT-5.x to GPT-5.6 or GPT-6.x, o-series to GPT-5.6, or a pinned model to **model router**. The repo gives you upgrade guides, a client that adapts parameters and routes to the Responses API for you, an evaluation toolkit (LLM-as-judge, rubric evaluators, Foundry cloud evaluation), and ready-to-use golden datasets.

> **⚠️ Important:** Retirement dates and model availability change frequently. The authoritative sources are the official **[model retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)** and **[model retirements policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)**. This repo summarizes them in the [Retirement Timeline](docs/retirement-timeline.md).

> **📝 Note:** **Scope:** text generation models (GPT series, model router). For realtime, audio and embedding dates see the [Retirement Timeline](docs/retirement-timeline.md#realtime-and-audio) and the official schedule.

> **💡 Tip:** **Visual evaluation tool:** the [`model_migration_eval/`](model_migration_eval/) subfolder contains a web UI for comparing models side by side. Run it with `cd model_migration_eval && pip install -r requirements.txt && python app.py`.

> **💡 Tip:** **AI agent skills:** install our upgrade skills into your coding agent with `npx skills add aiappsgbb/AOAI-models-migration`, then ask *"How do I upgrade from GPT-4o to gpt-6-luna?"* See **[Using Skills](docs/using-copilot-skills.md)**.

## At a Glance (December 2026)

| What | Status | Source |
|---|---|---|
| **gpt-4o** 2024-05-13 | Retires **2027-01-14**; 2024-08-06 and 2024-11-20 retire 2027-04-14. Official replacement: gpt-5.1 | [Retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) |
| **⚠️ gpt-5.1 runway trap** | gpt-4o 2024-05-13 on Global Standard / Data Zone Standard auto-upgrades to gpt-5.1 on 2027-01-14, and **gpt-5.1 retires 2027-07-13**: a second migration about 6 months later (the Regional Standard suggestion for gpt-5.6 is also gpt-5.1). Prefer a target with a longer runway | [Migration Paths](docs/migration-paths.md#the-gpt-51-runway-trap) |
| **gpt-4o-mini, gpt-4.1, gpt-4.1-mini, gpt-4.1-nano** | Retire **2027-04-14**, no replacement listed | [Retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) |
| **o-series** (o1, o3, o3-mini, o4-mini, ...) | Retirement date 2026-11-19 has passed; replaced by gpt-5.6-sol / gpt-5.6-terra. Don't target them | [Retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) |
| **gpt-5.x-chat** | Retired 2026-06-29; replaced by gpt-chat-latest (Preview) | [Retired models](https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models) |
| **Current GA families** | GPT-5.5, GPT-5.6 (sol / terra / luna), GPT-6 (astra / sol / luna), GPT-6.1 (sol / terra), GPT-6.2 (astra / sol, GA 2026-11-17) | [Migration Paths](docs/migration-paths.md) |
| **Breaking change** | gpt-6-astra, gpt-6.1-sol and gpt-6.2-* **fail on any Chat Completions request with tools**; gpt-6-sol, gpt-6-luna and gpt-6.1-terra accept tools there only with `reasoning_effort: none`; use the Responses API | [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) |
| **Model router** | Version 2025-11-18 GA (45-model pool); Auto (`model="auto"`, no deployment) preview | [Model Router](docs/model-router.md) |
| **Ignite 2026 evaluation** | Multi-turn evaluation and Insights GA; rubric evaluators, human annotation, Microsoft-Decision-1 judge preview | [Ignite 2026 update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) |
| **Retired APIs** | `azure-ai-inference` package and Assistants API (2026-08-26), stored completions (2026-10-15) | [API Changes](docs/api-changes-by-model.md#retired-sdks-and-apis) |

## Upgrade in Seven Steps

1. **[Pick your target](docs/migration-paths.md)** — official replacements, decision matrix, or [model router](docs/model-router.md)
2. **[Assess feasibility](docs/migration-feasibility-assessment.md)** — quality, latency, cost, compatibility, capacity and runway; [plan quota](docs/quota-capacity-planning.md) on the target model
3. **[Check the timeline](docs/retirement-timeline.md)** — know when your current model retires
4. **[Update your code](docs/api-changes-by-model.md)** — v1 `OpenAI()` client, parameters, [Responses API](docs/responses-api-migration.md)
5. **[Build a golden dataset](docs/building-golden-datasets.md)** — from gateway logs or traces, or use our [pre-built test data](data/)
6. **[Evaluate before deploying](docs/evaluation-guide.md)** — LLM-as-judge, [rubrics](docs/rubric-evaluation.md), re-tune with [Agent Optimizer](docs/agent-optimizer.md)
7. **[Execute the rollout](docs/migration-execution-guide.md)** — phased pilot, gates and rollback

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/aiappsgbb/AOAI-models-migration.git
cd AOAI-models-migration
pip install -r requirements.txt

# 2. Configure: set AZURE_OPENAI_ENDPOINT (Entra ID auth via `az login`, no key needed)
cp .env.template .env

# 3. Run the offline unit tests (no Azure calls)
pytest
```

```python
# 4. Run an A/B evaluation with the pre-built golden dataset
from src.evaluate.core import MigrationEvaluator

evaluator = MigrationEvaluator(
    source_model="gpt-4o",
    target_model="gpt-6.2-sol",
    test_cases="data/golden_rag.jsonl",  # 10 RAG test cases included
    metrics=["coherence", "fluency", "relevance", "groundedness"],
)  # judge: EVAL_MODEL (default gpt-6-luna); EVAL_MODEL_DEPLOYMENT if the deployment name differs
report = evaluator.run()
report.print_report()
```

`call_model()` in [`src/clients.py`](src/clients.py) adapts parameters per model and **routes to the Responses API automatically** when Chat Completions can't serve the request. See [Getting Started](docs/getting-started.md).

> **📓 Prefer notebooks?** Open [`azure_openai_migration_technical.ipynb`](azure_openai_migration_technical.ipynb) for code changes, or [`azure_openai_evaluation_guide.ipynb`](azure_openai_evaluation_guide.ipynb) for evaluation scenarios.

## Guides

| Guide | Description |
|-------|-------------|
| 🚀 **[Getting Started](docs/getting-started.md)** | Prerequisites, setup, authentication, first evaluation, checklist |
| 📖 **[Migration Paths](docs/migration-paths.md)** | Official replacements, model families, decision matrix and tree |
| ✅ **[Migration Feasibility Assessment](docs/migration-feasibility-assessment.md)** | Six-dimension scorecard for whether an upgrade is practical |
| 📈 **[Quota and Capacity Planning](docs/quota-capacity-planning.md)** | Quota on the target model, side-by-side sizing, aggregated forecasts, PTU and Priority, quota requests |
| 📅 **[Retirement Timeline](docs/retirement-timeline.md)** | All retirement dates, lifecycle policy, auto-upgrade behavior |
| 🔧 **[API Changes by Model](docs/api-changes-by-model.md)** | v1 client, parameters, reasoning controls, tools on Chat Completions, other SDKs |
| 🔁 **[Responses API Migration](docs/responses-api-migration.md)** | Chat Completions → Responses: when you must move, parameter mapping, tools, state |
| 🧭 **[Model Router](docs/model-router.md)** | Routing modes, subsets, Auto (preview), design-time approved pool, gateway aliasing, evaluating the router |
| 🧪 **[Evaluation Guide](docs/evaluation-guide.md)** | Pre-built scenarios, LLM-as-judge, judge choice, local and cloud evaluation, existing eval stacks, live tracking |
| 📏 **[Rubric Evaluation](docs/rubric-evaluation.md)** | Quality, safety and task-level rubrics for your own quality bar |
| 🛠️ **[Agent Optimizer](docs/agent-optimizer.md)** | Re-tune agent instructions, tools and model choice for the new model |
| 📊 **[Building Golden Datasets](docs/building-golden-datasets.md)** | Test data from gateway logs, traces and synthetic generation |
| 🚦 **[Migration Execution Guide](docs/migration-execution-guide.md)** | Phased rollout, gates, pilot/shadow, rollback criteria |
| 🔗 **[Migrating Multi-Step Apps](docs/migrating-multi-step-apps.md)** | Hybrid evaluation for RAG pipelines and agent workflows; Agent Framework client type and state |
| ☁️ **[Cloud Eval Tracking](docs/cloud-eval-tracking-across-models.md)** | Reusable eval definitions in Foundry, cross-model comparison, CI/CD |
| 🔄 **[Lifecycle Best Practices](docs/llm-upgrade-lifecycle-best-practices.md)** | Inventory, notifications, update policies, fine-tuned models, multi-region |
| 🤖 **[Using AI Agent Skills](docs/using-copilot-skills.md)** | Install and use the built-in skills for guided upgrades |

## Sample: RAG Pipeline Migration

The [`samples/rag_pipeline/`](samples/rag_pipeline/) directory contains a **self-contained RAG application** that demonstrates how to evaluate and migrate multi-model pipelines:

```mermaid
flowchart LR
    Q[Query] --> R["Rephrase (LLM)"] --> E[Embed] --> V["Retrieve (vector search)"] --> G["Generate (LLM)"] --> A[Answer]
```

- **20 knowledge base documents** + **20 golden test cases**
- **Dual-layer evaluation**: end-to-end quality + task-level retrieval/generation scoring
- **A/B migration comparison**: swap one model, see per-step regression analysis
- **Zero infra dependencies**: in-memory vector store with numpy

See the [RAG Pipeline README](samples/rag_pipeline/README.md) for a full walkthrough.

## Repository Structure

```
├── docs/                                     # Deep-dive guides (see table above)
├── data/                                     # Golden test datasets (54 cases, 7 scenarios)
│   ├── golden_rag.jsonl                      #   RAG / grounded Q&A (10 cases)
│   ├── golden_classification.jsonl           #   Intent & sentiment classification (10 cases)
│   ├── golden_tool_calling.jsonl             #   Function calling & tool selection (8 cases)
│   ├── golden_translation.jsonl              #   EN→IT/DE/ES translation (6 cases)
│   ├── golden_summarization.jsonl            #   Meeting notes, emails, incidents (6 cases)
│   ├── golden_agent.jsonl                    #   Multi-step agent reasoning (8 cases)
│   └── golden_multiturn.jsonl                #   Multi-turn conversation context (6 cases)
├── samples/
│   └── rag_pipeline/                         # Multi-step RAG pipeline migration demo
│       ├── app.py                            #   Chainlit chat UI with live model swap
│       ├── pipeline.py                       #   RAG pipeline with 4 swappable steps
│       ├── knowledge_base.py                 #   In-memory vector store (numpy)
│       ├── evaluate_pipeline.py              #   Dual-layer evaluation (E2E + task-level)
│       ├── test_e2e.py                       #   End-to-end test runner with retry logic
│       ├── migrate_and_compare.py            #   A/B migration comparison
│       ├── upload_to_foundry.py              #   Upload results to Microsoft Foundry
│       ├── drift_analysis.py                 #   Cross-migration trend analysis
│       └── data/                             #   20 KB docs + 20 golden test cases
├── src/                                      # Reusable Python modules
│   ├── config.py                             #   Capability registry (get_model_info, needs_responses_api, is_router)
│   ├── clients.py                            #   create_client(), call_model() with Responses API auto-routing
│   ├── pii.py                                #   PII redaction for production-derived datasets
│   └── evaluate/                             #   Evaluation framework
│       ├── core.py                           #     MigrationEvaluator, TestCase, ComparisonReport
│       ├── local_eval.py                     #     Local SDK evaluation (quick_evaluate, compare_local)
│       ├── foundry.py                        #     Microsoft Foundry cloud evaluation
│       ├── custom.py                         #     Custom evaluators (criteria, Prompty, code)
│       ├── scenarios/                        #     Pre-built test scenarios (RAG, tools, etc.)
│       └── prompts/                          #     .prompty templates for LLM-as-Judge
├── tests/                                    # Offline unit tests (pytest): registry, adaptation, routing
├── model_migration_eval/                     # Web UI for visual model comparison
├── azure_openai_migration_technical.ipynb    # Interactive technical migration notebook
├── azure_openai_evaluation_guide.ipynb       # Interactive evaluation demo notebook
├── .github/
│   ├── copilot-instructions.md               # Repo conventions and safety rules
│   ├── workflows/eval-on-schedule.yml        # Scheduled CI/CD evaluation pipeline
│   └── skills/                               # AI Agent Skills (see below)
├── requirements.txt
├── .env.template                             # Minimal configuration template
└── .env_example                              # Every supported environment variable
```

## AI Agent Skills

This repo includes four **agent skills** that provide contextual upgrade guidance in any supported coding agent. Install them with one command:

```bash
npx skills add aiappsgbb/AOAI-models-migration
```

| Skill | What It Does |
|-------|--------------|
| **[aoai-model-migration](.github/skills/aoai-model-migration/SKILL.md)** | API changes, client configuration, parameter adaptation, Responses API |
| **[aoai-model-lifecycle](.github/skills/aoai-model-lifecycle/SKILL.md)** | Retirement timelines, governance, operational checklists |
| **[aoai-migration-plan](.github/skills/aoai-migration-plan/SKILL.md)** | Phased execution plans, rollout gates, rollback strategy, migration checklists |
| **[aoai-migration-evaluation](.github/skills/aoai-migration-evaluation/SKILL.md)** | A/B testing, LLM-as-Judge, rubric evaluators, SDK & Foundry evaluation |

> Works with [40+ coding agents](https://github.com/vercel-labs/skills#supported-agents). See **[Using Skills](docs/using-copilot-skills.md)** for full setup and usage instructions.

## Official Documentation

- **[Model retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)** and **[retirements policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)** — authoritative dates and lifecycle rules
- **[Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)** — capabilities and regional availability
- **[Model migration guidance](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration)** — Discover → Assess → Adapt → Validate → Roll out → Retire
- **[Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)** — `reasoning_effort`, tools on Chat Completions, GPT-6 parameters
- **[API version lifecycle (v1 API)](https://learn.microsoft.com/azure/foundry/openai/api-version-lifecycle)** and **[Responses API](https://learn.microsoft.com/azure/foundry/openai/how-to/responses)**
- **[Model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router)** — routing modes, Auto, pool
- **[Rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators)**, **[cloud evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation)** and **[Agent Optimizer](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview)**
- **[What's new in Microsoft Foundry (Ignite 2026)](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)** — latest announcements

## Frequently Asked Questions

| Question | Short answer | Deep dive |
|---|---|---|
| **Is this only for GPT-4o / GPT-4.1?** | No. The same method covers any upgrade: GPT-5.x → GPT-6.x, o-series → GPT-5.6, or a pinned model → model router. | [Migration Paths](docs/migration-paths.md) |
| **Can I just rely on auto-upgrade?** | No. Microsoft calls it "only a safety net for pay-as-you-go deployments, not a migration plan"; Provisioned deployments aren't auto-upgraded. | [Retirement Timeline](docs/retirement-timeline.md#update-policies-and-auto-upgrade) |
| **Do I have to move to the Responses API?** | Only for some cases: tools on gpt-6-astra, gpt-6.1-sol and gpt-6.2-*; tools on gpt-6-sol, gpt-6-luna and gpt-6.1-terra unless effort is `none`; tools on gpt-5.6 with an explicit effort other than `none`; and any `max` effort. gpt-6-astra, gpt-6.1-sol and gpt-6.2-* also reject `reasoning_effort: none` (documented, and confirmed for gpt-6.2-sol and gpt-6-astra in our December 2026 live test). Chat Completions remains supported; `call_model()` switches automatically. | [Responses API Migration](docs/responses-api-migration.md) |
| **Should I pin a model or use model router?** | Router for mixed workloads where the selected model may vary; pin for fixed behavior, audio input, the largest context or gpt-6.2 (not in the pool). Evaluate both. | [Model Router](docs/model-router.md) |
| **Which judge model should I use?** | Default `gpt-6-luna` (`EVAL_MODEL`, plus `EVAL_MODEL_DEPLOYMENT` if your deployment name differs); it must differ from the models you compare. | [Evaluation Guide](docs/evaluation-guide.md#choosing-the-judge-model) |
| **How do I check *my* business rules, not generic quality?** | Write a rubric evaluator (preview) with weighted dimensions and run it on both models. | [Rubric Evaluation](docs/rubric-evaluation.md) |
| **My prompts were tuned for the old model. Now what?** | For Foundry agents, Agent Optimizer generates and scores candidate instructions on your dataset. | [Agent Optimizer](docs/agent-optimizer.md) |
| **Do I need new datasets each time?** | No. Mine production traffic once (gateway logs, traces) and reuse it every cycle. Stored completions retired on 2026-10-15. | [Building Golden Datasets](docs/building-golden-datasets.md) |
| **How do I find WHERE a regression occurred?** | Dual-layer evaluation: E2E detects the problem, task-level scoring localizes it. | [Hybrid Methodology](docs/migrating-multi-step-apps.md) |
| **What if a regression is detected?** | 4-scenario remediation playbook plus rollback by deployment type. | [Remediation Playbook](docs/migrating-multi-step-apps.md#remediation-playbook) |
| **Why LLM-as-judge over similarity scoring?** | Similarity penalizes better answers and misses hallucination; LLM judges evaluate meaning. | [Evaluation Guide](docs/evaluation-guide.md) |
| **How do I automate and track quality over time?** | `.env` swap + scheduled CI runs + named Foundry evaluation runs for side-by-side comparison. | [Cloud Eval Tracking](docs/cloud-eval-tracking-across-models.md) |

## License

MIT
