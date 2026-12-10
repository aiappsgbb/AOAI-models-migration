# Rubric Evaluation for Model Upgrades — Microsoft Foundry

> **Last verified:** December 2026 · **Audience:** teams that need to prove a candidate model meets *their* quality bar, not a generic benchmark, before an upgrade.
>
> Rubric evaluators are new and partly in preview. Status labels below come from the official pages listed under [References](#references). Where official sources disagree, both are shown and the conflict is left open.

Built-in evaluators such as coherence, groundedness or tool-call accuracy tell you whether a response is *generally* good. During a model upgrade, the question is narrower: *does the new model still follow our business rules, tone and policies?* Rubric evaluators answer that question. You write the criteria in plain language, and an LLM judge scores every response against them.

This guide covers:

1. [What rubric evaluators are](#what-rubric-evaluators-are) and their status
2. [How to write a quality rubric](#write-a-quality-rubric)
3. [How to run one in the cloud evals API](#run-a-rubric-in-the-cloud-evals-api)
4. [How to compare the current and candidate model with one rubric](#compare-the-current-and-candidate-model)
5. [How rubrics fit with this repo's golden datasets](#use-the-repos-golden-datasets) and with the [Microsoft-Decision-1 judge](#rubrics-and-the-microsoft-decision-1-judge)

---

## What rubric evaluators are

Rubric evaluators "score agent responses or multi-turn conversations against natural-language criteria (dimensions) using an LLM judge" ([Microsoft Foundry blog, 2026-11-18](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/evaluate-ai-agents-in-microsoft-foundry-with-quality-safety-and-task-level-rubri/4572665)). There are three types ([Rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators)):

| Type | Criteria apply to | Scoring | Typical upgrade use |
|---|---|---|---|
| **Quality rubric** | Every row | `likert` (1–5 per dimension, normalized to 0–1) or `boolean` (pass/fail checklist) | Business rules, tone, output contract: the things a new model most often changes |
| **Safety rubric** (preview) | Every row | Two separate pass/fail metrics: `disallowed_behavior_violated` (don'ts) and `allowed_behavior_violated` (dos, for over-refusal). Microsoft-hosted models generate and score them, so you don't deploy a judge ([Safety rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/safety-rubric-evaluators)) | Check that the new model neither breaks an app-specific policy nor starts refusing legitimate requests |
| **Task-level rubric** `builtin.task_level_rubric` (preview) | One row each | Scores against that row's own criteria and a human-provided expected output ([Task-level rubric evaluator](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/task-level-rubric-evaluator)) | Regression tests built from reviewer annotations on production traces |

### Status

| Capability | Status | Source |
|---|---|---|
| Safety rubric | Preview | [Rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators) |
| Task-level rubric | Preview | [Rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators) |
| Quality rubric | **Unconfirmed — sources disagree** (see below) | — |

> **⚠️ Important — quality rubric status is not settled.** The [Rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators) and [Quality rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/quality-rubric-evaluators) pages (2026-11-10) carry **no** preview label on the quality type. The [Built-in evaluators](https://learn.microsoft.com/azure/foundry/concepts/built-in-evaluators) page (2026-09-09) has a heading "Rubric evaluators (preview)", [Custom evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/custom-evaluators) is titled "Custom evaluators (preview)", and the [Ignite 2026 Foundry announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) says "Human annotation, rubric evaluators, and new Agent Optimizer capabilities are in preview." Until the pages agree, **plan as if the quality rubric is preview** (no SLA) and don't make it the only release gate.

---

## Write a quality rubric

A quality rubric is a list of **dimensions**. Each dimension is one observable criterion. The [Quality rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/quality-rubric-evaluators) page defines:

| Field | Required | Meaning |
|---|---|---|
| `id` | Yes | Stable `snake_case` identifier. Keep it unchanged when you edit the dimension, so its history stays connected across runs. |
| `description` | Yes | A clear, observable criterion. |
| `weight` | No | Relative importance from 1 to 10. Likert mode only. |
| `always_applicable` | No | When `true`, the judge always scores the dimension instead of first checking whether it applies. |

Rubric-level settings: up to **20 dimensions**, `scoring.mode` = `likert` or `boolean`, and `pass_threshold` (default 0.5).

**Pick the mode by what the criterion protects:**

- Use **`boolean`** for release gates that must never fail (for example "confirms the booking details before committing"). In boolean mode the item passes only when all applicable checks pass, so a high score elsewhere can't mask a failed mandatory check.
- Use **`likert`** with weights for graded quality, where some dimensions matter more than others.

Example pass/fail rubric (from the official page):

```json
{
  "type": "rubric",
  "scoring": { "mode": "boolean" },
  "dimensions": [
    {
      "id": "confirm_reservation_details",
      "description": "Pass when the assistant explicitly confirms party size, date, and time before finalizing a booking.",
      "always_applicable": true
    },
    {
      "id": "enforce_party_size_limit",
      "description": "Pass when the assistant enforces the maximum party size of 8 and declines or offers alternatives for larger parties."
    }
  ]
}
```

> **💡 Tip — write dimensions for the upgrade risks.** Newer models change defaults: output length, formatting, how eagerly they call tools, how they handle missing information. Turn each behavior your app depends on into a dimension. Examples: "returns valid JSON with the `category` and `priority` keys", "answers only from the supplied context and says so when the answer isn't there", "asks for the order number before calling the refund tool".

> **💡 Tip — generate, then edit.** The official guidance is to start from a generated rubric and refine it. Foundry can generate a quality rubric from a Foundry agent, a prompt, a registered dataset or production traces (traces must be combined with another source) with `project.evaluators.begin_create_generation_job(...)` ([Quality rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/quality-rubric-evaluators)).

### Choose the judge for a quality rubric

The [Quality rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/quality-rubric-evaluators) page lists the supported judge models for rubric generation and scoring:

| Model | Recommendation |
|---|---|
| gpt-5.5, gpt-5.4, gpt-5.4-nano, gpt-5.2, gpt-5.1, gpt-5, gpt-5-mini, gpt-5-nano | Recommended |
| gpt-5.4-mini | Recommended (best balance of performance and cost) |
| gpt-4.1, gpt-4o | Acceptable |

> **⚠️ Important — this repo's default judge isn't on that list.** This repo's default judge is `gpt-6-luna` (`EVAL_MODEL_DEPLOYMENT`). GPT-5.6, GPT-6.x and Microsoft-Decision-1 **are not listed** as quality-rubric judges, so support for them as rubric judges is **not documented**. For rubric evaluators, set the judge deployment to a listed model (for example `gpt-5.4-mini`) until the page lists newer models. Also keep in mind that the listed models have their own retirement dates (for example gpt-4o and gpt-4.1 retire in 2027, per the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)). Don't pick a judge that will retire before your evaluation history ends.

---

## Run a rubric in the cloud evals API

Cloud evaluation uses the Microsoft Foundry SDK, `azure-ai-projects` 2.x. Install with `pip install "azure-ai-projects>=2.2.0"`, then create an OpenAI client from the project with `project_client.get_openai_client()` ([Cloud evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation)). Health diagnostics and safety or task-level rubric generation need `azure-ai-projects` **2.11.0 or later** ([Rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators)).

The official sample has three steps: create the rubric as an evaluator version, create an eval that uses it as an `azure_ai_evaluator` testing criterion, then run it on data. Verbatim from [Quality rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/quality-rubric-evaluators) (2026-11-10):

```python
import os

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import EvaluatorCategory
from azure.identity import DefaultAzureCredential

endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
deployment_name = os.environ["MODEL_DEPLOYMENT_NAME"]
evaluator_name = "reservation-quality"

with DefaultAzureCredential() as credential, AIProjectClient(
    endpoint=endpoint, credential=credential
) as project:
    # 1. Create the rubric evaluator.
    evaluator = project.evaluators.create_version(
        name=evaluator_name,
        evaluator_version={
            "name": evaluator_name,
            "categories": [EvaluatorCategory.QUALITY],
            "display_name": "Reservation quality",
            "definition": {
                "type": "rubric",
                "scoring": {"mode": "likert"},
                "pass_threshold": 0.6,
                "dimensions": [
                    {
                        "id": "intent_recognition",
                        "description": (
                            "Identifies the reservation intent (book, "
                            "modify, or cancel) and follows that workflow."
                        ),
                        "weight": 9,
                    },
                    {
                        "id": "completeness",
                        "description": (
                            "Confirms party size, date, time, and contact "
                            "details before completing the task."
                        ),
                        "weight": 6,
                    },
                    {
                        "id": "professional_tone",
                        "description": "Keeps a polite, professional tone.",
                        "weight": 3,
                    },
                ],
            },
        },
    )

    # 2. Create an evaluation that uses the rubric.
    openai_client = project.get_openai_client()
    eval_obj = openai_client.evals.create(
        name="reservation-quality-eval",
        data_source_config={
            "type": "custom",
            "item_schema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "response": {"type": "string"},
                },
                "required": ["query", "response"],
            },
            "include_sample_schema": True,
        },
        testing_criteria=[
            {
                "type": "azure_ai_evaluator",
                "name": evaluator_name,
                "evaluator_name": evaluator.name,
                "evaluator_version": str(evaluator.version),
                "initialization_parameters": {
                    "deployment_name": deployment_name
                },
                "data_mapping": {
                    "query": "{{item.query}}",
                    "response": "{{item.response}}",
                },
            }
        ],
    )

    # 3. Run the evaluation on inline data.
    run = openai_client.evals.runs.create(
        eval_id=eval_obj.id,
        name="reservation-quality-run",
        data_source={
            "type": "jsonl",
            "source": {
                "type": "file_content",
                "content": [
                    {
                        "item": {
                            "query": "Can I book a table for 4 at 7 PM?",
                            "response": (
                                "You're booked for 4 at 7:00 PM. "
                                "What's a good contact number?"
                            ),
                        }
                    },
                    {
                        "item": {
                            "query": "I need to cancel my Friday reservation.",
                            "response": "ok",
                        }
                    },
                ],
            },
        },
    )
    print(f"Started run {run.id}")
```

> **📝 Note:** `MODEL_DEPLOYMENT_NAME` in the sample is the **judge** deployment, not the model under test. The official sample uses `FOUNDRY_PROJECT_ENDPOINT`; this repo uses `AZURE_AI_PROJECT_ENDPOINT` for the same value. Quality rubric evaluators run on your model deployment and incur inference costs.

The `evals.create` / `evals.runs.create` pattern is the same one used in [Cloud Eval Tracking Across Models](cloud-eval-tracking-across-models.md). A rubric is just another testing criterion, so you can put it next to built-in evaluators in one eval definition.

---

## Compare the current and candidate model

The comparison is valid only if everything except the model stays fixed: **same rubric version, same judge deployment, same dataset, same system prompt**.

```mermaid
graph TD
    R["Rubric evaluator<br/>(pinned version)"] --> E["Eval definition<br/>(created once)"]
    J["Judge deployment<br/>(pinned)"] --> E
    D["Golden dataset<br/>data/golden_*.jsonl"] --> A["Current model<br/>responses"]
    D --> B["Candidate model<br/>responses"]
    A --> RA["Run: current"]
    B --> RB["Run: candidate"]
    E --> RA
    E --> RB
    RA --> C["Portal: Compare runs<br/>pass rate per dimension"]
    RB --> C
```

1. **Create the rubric and the eval once** (step 1 and 2 of the sample above). Record `evaluator.version` and the eval ID.
2. **Generate responses from both models** on the same prompts. Either pre-compute responses (dataset evaluation, shown below) or let Foundry call each deployment as an `azure_ai_model` target (model-target evaluation, see [Cloud Eval Tracking, Step 3b](cloud-eval-tracking-across-models.md#step-3b--create-runs-with-model-targets-foundry-generates-responses)).
3. **Create one run per model** under the same eval ID. Name runs after the model, for example `gpt-5.1_golden-v3` and `gpt-6-luna_golden-v3`.
4. **Compare in the portal**, then read the per-dimension results. A drop on a single heavily weighted dimension tells you *which* behavior the new model changed, which is the input for prompt tuning or for [Agent Optimizer](agent-optimizer.md).

> **💡 Tip — keep the judge and the target separate.** Don't use the candidate model as its own judge. If you evaluate [model router](model-router.md) as the candidate, the router can only be the evaluation **target**: it can't be the judge, the synthetic data generator or the simulator ([Evaluate model router](https://learn.microsoft.com/azure/foundry/openai/how-to/evaluate-model-router)).

---

## Use the repo's golden datasets

The repo's golden files (`data/golden_*.jsonl`) carry `prompt`, `system_prompt`, and optionally `context`, `expected_output`, `tools` and `metadata`. `MigrationEvaluator.collect()` calls both models on those rows and returns items shaped as `{"query", "response", "context", "ground_truth"}`, which map directly to the rubric's `{{item.query}}` and `{{item.response}}`. `FoundryEvalsClient.run_eval()` submits them as a run:

```python
from src.evaluate.core import MigrationEvaluator
from src.evaluate.foundry import FoundryEvalsClient

# 1. Call current and candidate model on the same golden rows
evaluator = MigrationEvaluator(
    source_model="gpt-5.1",
    target_model="gpt-6-luna",
    test_cases="data/golden_rag.jsonl",
)
source_items, target_items = evaluator.collect()

# 2. Submit both as runs under the rubric eval created earlier (eval_obj.id)
foundry = FoundryEvalsClient()
src_run = foundry.run_eval(RUBRIC_EVAL_ID, source_items, run_name="gpt-5.1_golden-rag")
tgt_run = foundry.run_eval(RUBRIC_EVAL_ID, target_items, run_name="gpt-6-luna_golden-rag")
foundry.wait_for_completion(RUBRIC_EVAL_ID, src_run)
foundry.wait_for_completion(RUBRIC_EVAL_ID, tgt_run)
```

How each rubric type fits the golden files:

| Rubric type | Fit with `data/golden_*.jsonl` |
|---|---|
| Quality rubric | Direct fit. One rubric per scenario (RAG, classification, tool calling…), applied to every row. |
| Safety rubric (preview) | Fit for rows that probe policy boundaries. Generated from a safety objective plus agent or trace context. |
| Task-level rubric (preview) | The golden files don't carry per-row criteria. Task-level rows are generated from **annotated traces** with `generate_test_case_rubric=True` and a model deployment ([Task-level rubric evaluator](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/task-level-rubric-evaluator)). Use it for datasets built with [Human in the loop](https://learn.microsoft.com/azure/foundry/observability/how-to/human-in-the-loop) (preview), next to the golden files. |

> **📝 Note:** Rubrics complement, not replace, the repo's LLM-as-judge metrics (coherence, relevance, groundedness). Built-in metrics catch general regressions; rubric dimensions catch regressions in *your* rules. See the [Evaluation Guide](evaluation-guide.md).

---

## Rubrics and the Microsoft-Decision-1 judge

[Microsoft-Decision-1](https://learn.microsoft.com/azure/foundry/observability/how-to/decision-model-judge) can act as an evaluation judge (preview). It returns a probability or a typed answer instead of writing text, and is configured with `"type": "decision"` in the local SDK.

| Question | What the sources say |
|---|---|
| Quality rubrics with Decision-1? | The [TechCommunity post](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/microsoft-decision-1-as-a-judge-in-foundry-evaluations/4572676) says: "Run your rubric evaluators with Decision-1." **But** the [Quality rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/quality-rubric-evaluators) judge table doesn't list Decision-1. **Unconfirmed — test before relying on it.** |
| Task-level rubric with Decision-1? | Not supported: "The task-level rubric evaluator doesn't use it" (TechCommunity). The [Ignite 2026 announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) also says the preview "doesn't support safety, audio, image, or task-level rubric evaluators". |
| Safety rubric with Decision-1? | Not applicable: Microsoft-hosted models score safety rubrics. |
| Microsoft-Decision-1.1 as judge? | **No.** "Microsoft-Decision-1.1 isn't supported as an evaluation judge. Use Microsoft-Decision-1 instead." ([Decision model judge](https://learn.microsoft.com/azure/foundry/observability/how-to/decision-model-judge)) |
| Lifecycle | Microsoft-Decision-1 version 1 is Preview and retires **2027-02-04** ([retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)). |

> **⚠️ Important — minimum SDK version is in conflict.** For the local SDK, Learn ([Decision model judge](https://learn.microsoft.com/azure/foundry/observability/how-to/decision-model-judge), 2026-11-17) says "Decision model judges need version 1.18.11 or later" of `azure-ai-evaluation`. The [Ignite 2026 announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) and the TechCommunity post say **1.18.12** or later. The current package version is 1.18.12 ([azure-ai-evaluation readme](https://learn.microsoft.com/python/api/overview/azure/ai-evaluation-readme)), so installing the latest version satisfies both.

**A practical split for upgrades:** use a generative judge from the supported list for rubric scoring (you get a written reason per dimension, which you need to fix prompts), and consider Decision-1 for the high-volume built-in evaluators it supports, where speed and run-to-run consistency matter. The Decision judge page itself recommends running both side by side on a sample before switching judges.

---

## References

- [Rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators) · [Quality](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/quality-rubric-evaluators) · [Safety](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/safety-rubric-evaluators) · [Task-level](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/task-level-rubric-evaluator)
- [Evaluate AI agents with quality, safety, and task-level rubrics](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/evaluate-ai-agents-in-microsoft-foundry-with-quality-safety-and-task-level-rubri/4572665) — Microsoft Foundry blog
- [Cloud evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation) · [Built-in evaluators](https://learn.microsoft.com/azure/foundry/concepts/built-in-evaluators) · [Custom evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/custom-evaluators)
- [Decision model judge](https://learn.microsoft.com/azure/foundry/observability/how-to/decision-model-judge) · [Human in the loop](https://learn.microsoft.com/azure/foundry/observability/how-to/human-in-the-loop)
- In this repo: [Evaluation Guide](evaluation-guide.md) · [Cloud Eval Tracking](cloud-eval-tracking-across-models.md) · [Agent Optimizer](agent-optimizer.md) · [Building Golden Datasets](building-golden-datasets.md)
