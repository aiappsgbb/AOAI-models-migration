---
name: aoai-migration-evaluation
description: >
  Evaluate any Azure OpenAI / Foundry model upgrade (to GPT-5.6 / GPT-6.x, or a
  fixed model to model router) before rollout: A/B with LLM-as-judge, local
  azure-ai-evaluation, cloud evals (azure-ai-projects 2.x), rubric evaluators,
  Decision-1 judge, multi-turn, Insights, Agent Optimizer loop, existing eval
  stacks (MLflow) and live tracking from production traces.
  USE FOR: evaluate model, compare models, A/B test, LLM judge, judge model,
  Decision judge, rubric evaluator, Agent Optimizer, Prompt Optimizer, golden
  dataset, azure-ai-evaluation, azure-ai-projects, cloud evaluation, evals API,
  multi-turn evaluation, Insights, evaluate model router, regression test,
  continuous evaluation, scheduled evaluation, traces to dataset, MLflow.
  DO NOT USE FOR: code-level API changes or Responses migration (use
  aoai-model-migration), retirement dates or lifecycle planning (use
  aoai-model-lifecycle), phased rollout plans (use aoai-migration-plan).
---

# Azure OpenAI Upgrade Evaluation Skill

> Last verified: December 2026

> **⚠️ Important:** Foundry evaluation features change fast and several are preview. Status labels and versions below come from the official pages linked inline; where sources disagree, both are shown and the point stays open. Deep dives: [`docs/evaluation-guide.md`](../../../docs/evaluation-guide.md), [`docs/rubric-evaluation.md`](../../../docs/rubric-evaluation.md), [`docs/agent-optimizer.md`](../../../docs/agent-optimizer.md), [`docs/cloud-eval-tracking-across-models.md`](../../../docs/cloud-eval-tracking-across-models.md).

## Purpose

Produce a go/no-go decision for a model upgrade by running the **same** golden dataset through the current and candidate model (or model router) and scoring both with a **fixed** judge, built-in metrics and your own rubric. Use LLM-as-judge for semantic correctness; similarity metrics (BLEU, ROUGE, F1, cosine) are supplementary only, never the gate.

## When to Use

- A/B comparison of current vs candidate model, or router vs fixed model
- Choosing or changing the judge model
- Encoding business rules as rubric evaluators
- Re-tuning prompts/agents for a new model with Agent Optimizer, then validating
- Conversation-level (multi-turn) or production-trace (Insights) evaluation
- Setting up continuous evaluation so the next upgrade starts from a baseline

## Packages and Status (December 2026)

| Package / capability | Version / status | Source |
|---|---|---|
| `azure-ai-evaluation` (local) | Current **1.18.12** | [readme](https://learn.microsoft.com/python/api/overview/azure/ai-evaluation-readme) |
| `azure-ai-projects` **2.x** (cloud evals) | `>=2.2.0` for cloud eval; `>=2.11.0` for rubric diagnostics, safety/task-level rubric generation; 1.x targets the classic portal | [Cloud evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation), [Rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators) |
| Multi-turn evaluation, Insights | GA (Ignite 2026) | [Ignite 2026](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) |
| Rubric evaluators, human annotation, Decision-1 judge, new Agent Optimizer capabilities | Preview (quality rubric: sources disagree) | same |
| Agent Optimizer core loop | "GA since October" per devblog only; Learn has no preview label but doesn't state GA | [Agent Optimizer](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview) |

Repo pins: `azure-ai-evaluation>=1.18.12,<2.0.0`, `azure-ai-projects>=2.11.0,<3.0.0` (`requirements.txt`).

> **📝 Note:** Stored completions retired on 2026-10-15 and can't feed datasets or scheduled evals any more. Build golden data from application logs, APIM gateway logs or agent traces ([`docs/building-golden-datasets.md`](../../../docs/building-golden-datasets.md)).

## Evaluation Flow

```mermaid
graph LR
    D["Golden dataset<br/>data/golden_*.jsonl"] --> A["Current model"]
    D --> B["Candidate model<br/>or model router"]
    A --> J["Fixed judge<br/>built-in + rubric"]
    B --> J
    J --> C["Compare runs<br/>per metric / dimension"]
    C -->|regressions| O["Re-tune: Prompt / Agent Optimizer"]
    O --> V["Re-validate on held-out slice"]
    C -->|meets bar| R["Rollout"]
    V --> R
```

## Choosing the Judge

Repo default: **`gpt-6-luna`** via `EVAL_MODEL` (judge model id; `DEFAULT_EVAL_MODEL` in `src/config.py`) and optional `EVAL_MODEL_DEPLOYMENT` (deployment name, defaults to `EVAL_MODEL`); override per call (`MigrationEvaluator(judge_model=..., judge_deployment=...)`, `get_model_config(deployment=...)`). Keep the judge **fixed** across every run you compare; changing it changes scores.

| Feature | Documented judge requirement | `gpt-6-luna` OK? |
|---|---|---|
| Insights | "Use GPT-5 or a newer GPT model" | Yes |
| **Quality rubric** | Recommended: gpt-5.5, 5.4, 5.4-mini (best balance), 5.4-nano, 5.2, 5.1, 5, 5-mini, 5-nano; acceptable: gpt-4.1, gpt-4o | **Not documented** (GPT-5.6, 6.x and Decision-1 not listed) → use a listed judge, e.g. `gpt-5.4-mini` |
| Safety rubric | Microsoft-hosted models score it; no judge deployment | n/a |
| Agent Optimizer eval model | "Any chat-completion model" | Yes |
| Model router evaluation | Router "can only be the evaluation target", never judge, data generator or simulator | n/a |
| Decision judge | Only Microsoft-Decision-1; **Decision-1.1 isn't supported as a judge** | n/a |

- `gpt-6-luna` is a reasoning model (default effort `medium`): use `max_completion_tokens` / `max_output_tokens`, never `temperature` (GPT-6 sampling support is in conflict). The repo judge calls it with `reasoning_effort="none"` (`JUDGE_REASONING_EFFORT` in `src/evaluate/core.py`).
- How each `azure-ai-evaluation` built-in evaluator behaves with a GPT-6 judge isn't documented: before switching judges, score a labeled sample with old and new judge and compare.
- Judges retire too (gpt-6-luna 2028-03-11; Microsoft-Decision-1 2027-02-04; gpt-4o/gpt-4.1 in 2027). When you change judge, re-score the saved baseline.
- Never use the candidate model as its own judge.

## Approach 1: Built-in LLM-as-Judge (repo, no extra SDK)

```python
from src.evaluate.core import MigrationEvaluator

evaluator = MigrationEvaluator(
    source_model="gpt-4o",
    target_model="gpt-6-sol",              # judge (gpt-6-luna) must differ from both
    target_reasoning_effort="low",          # per-side effort and verbosity: source_/target_reasoning_effort, source_/target_verbosity
    test_cases="data/golden_rag.jsonl",
    metrics=["coherence", "relevance", "groundedness"],
    # judge_model defaults to EVAL_MODEL or "gpt-6-luna"; judge_deployment to EVAL_MODEL_DEPLOYMENT
)
report = evaluator.run()
report.print_report()
report.save("gpt4o_vs_gpt6sol.json")   # create data/results/ first if you keep audit trails there
```

Calls go through `call_model()`, so tool-calling cases on GPT-6.x are routed to the Responses API automatically. Scenario factories: `create_rag_evaluator`, `create_tool_calling_evaluator`, `create_translation_evaluator`, `create_classification_evaluator` (`src/evaluate/scenarios`). Golden files: 54 cases across RAG, classification, tool calling, translation, summarization, agent, multi-turn in `data/`.

Custom criteria: `create_judge_evaluator(name, criteria)` (`src/evaluate/custom.py`), code checks with `@CodeEvaluator(name=...)`, Prompty prompts in `src/evaluate/prompts/`.

## Approach 2: Local SDK (`azure-ai-evaluation`)

```python
from src.evaluate.local_eval import get_model_config, compare_local

model_config = get_model_config()            # judge = EVAL_MODEL_DEPLOYMENT, else EVAL_MODEL (gpt-6-luna)
source_items, target_items = evaluator.collect()
result = compare_local(source_items, target_items,
                       metrics=["coherence", "relevance", "groundedness"],
                       model_config=model_config,
                       source_label="gpt-4o", target_label="gpt-6-sol")
```

Direct SDK use: `evaluate(data=..., evaluators={"coherence": CoherenceEvaluator(model_config=...)}, evaluator_config={"default": {"column_mapping": {"query": "${data.query}", "response": "${data.response}"}}})`. Optional `azure_ai_project=` logs results to Foundry.

## Approach 3: Cloud Evals (`azure-ai-projects` 2.x)

Two steps: define the eval once (schema + `testing_criteria`), then create one run per model under the same eval ID. Data mapping syntax is `{{item.field}}` (local SDK: `${data.field}`); don't mix them.

```python
import os
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

project = AIProjectClient(endpoint=os.environ["AZURE_AI_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential())
client = project.get_openai_client()
judge = os.getenv("EVAL_MODEL_DEPLOYMENT") or os.getenv("EVAL_MODEL", "gpt-6-luna")

eval_obj = client.evals.create(
    name="upgrade-quality-gate",
    data_source_config={"type": "custom", "item_schema": {
        "type": "object",
        "properties": {"query": {"type": "string"}, "response": {"type": "string"},
                       "context": {"type": "string"}},
        "required": ["query", "response"]}},
    testing_criteria=[
        {"type": "azure_ai_evaluator", "name": "coherence",
         "evaluator_name": "builtin.coherence",
         "initialization_parameters": {"deployment_name": judge},
         "data_mapping": {"query": "{{item.query}}", "response": "{{item.response}}"}},
        {"type": "azure_ai_evaluator", "name": "groundedness",
         "evaluator_name": "builtin.groundedness",
         "initialization_parameters": {"deployment_name": judge},
         "data_mapping": {"query": "{{item.query}}", "response": "{{item.response}}",
                          "context": "{{item.context}}"}},
    ],
)
run = client.evals.runs.create(
    eval_id=eval_obj.id, name="gpt-6-luna_golden-rag",
    data_source={"type": "jsonl", "source": {"type": "file_content",
                 "content": [{"item": i} for i in target_items]}})
```

- **Model-target runs:** let Foundry generate responses with a `azure_ai_target_completions` data source and `"target": {"type": "azure_ai_model", "model": "<deployment>"}` (see [`docs/cloud-eval-tracking-across-models.md`](../../../docs/cloud-eval-tracking-across-models.md), Step 3b).
- **Repo shortcut:** `FoundryEvalsClient` (`src/evaluate/foundry.py`): `create_eval(name, metrics)`, `run_eval(eval_id, items, run_name=...)`, `wait_for_completion(eval_id, run_id)`, `evaluate_comparison(report, metrics=...)`. Persist the eval ID and add a run per model generation for side-by-side history in the portal.

## Rubric Evaluation

Rubrics score responses against **your** criteria (business rules, tone, output contract): the behaviors a new model most often changes. Detail: [`docs/rubric-evaluation.md`](../../../docs/rubric-evaluation.md).

| Type | Status | Scoring |
|---|---|---|
| Quality rubric | **Sources disagree** (Rubric/Quality pages: no preview label; Built-in evaluators page, Custom evaluators page and Ignite post: preview) → plan as preview, not the only gate | `likert` (1–5 → 0–1, `weight` 1–10) or `boolean` (all applicable checks must pass); ≤ 20 dimensions (`id`, `description`, `weight`, `always_applicable`); `pass_threshold` default 0.5 |
| Safety rubric | Preview | `disallowed_behavior_violated` and `allowed_behavior_violated`; Microsoft-hosted scoring |
| Task-level rubric `builtin.task_level_rubric` | Preview | Per-row criteria + expected output, generated from annotated traces (`generate_test_case_rubric=True`) |

```python
from azure.ai.projects.models import EvaluatorCategory

evaluator = project.evaluators.create_version(
    name="support-contract",
    evaluator_version={
        "name": "support-contract",
        "categories": [EvaluatorCategory.QUALITY],
        "definition": {"type": "rubric", "scoring": {"mode": "boolean"}, "dimensions": [
            {"id": "valid_json", "description": "Returns valid JSON with category and priority keys.",
             "always_applicable": True},
            {"id": "grounded_only", "description": "Answers only from the supplied context and says so when the answer isn't there."},
        ]}},
)
criterion = {"type": "azure_ai_evaluator", "name": "support-contract",
             "evaluator_name": evaluator.name, "evaluator_version": str(evaluator.version),
             "initialization_parameters": {"deployment_name": "gpt-5.4-mini"},  # listed rubric judge
             "data_mapping": {"query": "{{item.query}}", "response": "{{item.response}}"}}
```

- Generate a first draft with `project.evaluators.begin_create_generation_job(...)` (from an agent, prompt, dataset or traces), then edit.
- Use `boolean` for must-never-fail gates, `likert` with weights for graded quality. Keep `id`s stable so history connects across runs.
- Compare current vs candidate with the **same rubric version, judge, dataset and system prompt**; read per-dimension results to see *which* behavior changed.

## Microsoft-Decision-1 as Judge (Preview)

Decision-1 "answers each evaluation question with a probability instead of writing text": faster and more consistent run-to-run in Microsoft's tests, but no written reason. [Decision model judge](https://learn.microsoft.com/azure/foundry/observability/how-to/decision-model-judge).

```python
from azure.ai.evaluation import CoherenceEvaluator
decision_judge = {"type": "decision",
                  "azure_endpoint": os.environ["AZURE_ENDPOINT"],
                  "azure_deployment": os.environ["DECISION_DEPLOYMENT_NAME"]}
coherence = CoherenceEvaluator(model_config=decision_judge, credential=DefaultAzureCredential())
```

| Topic | Status |
|---|---|
| Built-in evaluators | Learn table lists 15; TechCommunity post says 19 → **count not reconciled**, rely on Learn |
| Quality rubric | TechCommunity: works; Learn quality-rubric judge list: not listed → **unconfirmed** |
| Not supported | Safety, audio, image, task-level rubric evaluators |
| Limits | 32,768-token input, text/JSON only, not fully deterministic |
| Microsoft-Decision-1.1 | GA for apps, **not supported as a judge** |
| Minimum `azure-ai-evaluation` | **Conflict:** Learn 1.18.11, Ignite post / TechCommunity 1.18.12 → install 1.18.12 |
| Lifecycle | Preview, retires **2027-02-04**: don't make it the only judge of a long baseline |

Practical split: generative judge for rubrics and anything feeding Agent Optimizer (it learns from judge reasons); Decision-1 for high-volume supported built-ins, re-scoring borderline results with a generative judge.

## Multi-turn, Insights and Human Annotation

- **Multi-turn evaluation (GA):** scores a full `messages` conversation; catches repeated failing actions that turn-level scores miss. Relevant because GPT-5.6/6 default `reasoning.context` to `all_turns`. `data/golden_multiturn.jsonl` is turn-level (flattened); convert to `messages` for conversation-level scoring ([Evaluate conversations](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation-conversations); its REST sample still uses `api-version=2025-11-15-preview`).
- **Insights (GA per Ignite post; no label on Learn):** recurring issues from production traces with likely cause and next action; judge GPT-5 or newer. Run it on the canary's traces; a finding can go to Agent Optimizer (preview).
- **Human in the loop (preview):** reviewers annotate traces; rows can get a task-level rubric. Turn every rollout issue into a regression row.
- Audio/voice conversation evaluation has its own how-to; status not stated.

## Agent Optimizer Loop

Detail: [`docs/agent-optimizer.md`](../../../docs/agent-optimizer.md). Fits the **Adapt** phase of Discover → Assess → Adapt → Validate → Roll out → Retire.

1. **Baseline** the current model (golden + rubric, fixed judge).
2. **Switch** the agent's model to the target; **evaluate as-is**. If it meets the bar, stop: no prompt churn.
3. **Re-optimize:** Agent Optimizer (prompt agents: portal **Optimize** tab; hosted agents: `azd ai agent optimize --eval <eval> --eval-model <dep> --optimize-model <dep>` then `status` / `apply --candidate <id>` / `azd deploy`, or SDK `project_client.agents.begin_create_optimization_job(...)` with `azure-ai-projects>=2.5.0` + `azure-ai-agentserver-optimization`). Targets: instructions, tool descriptions, model selection, skills (hosted, preview). Prompt Optimizer (portal only, no scoring, results not stored) for a quick first rewrite.
4. **Re-validate** the ★ candidate on a **held-out** slice with the same golden + rubric evals and judge. Composite-score deltas < 0.03 are noise.
5. **Roll out** (`aoai-migration-plan`).

- Optimization model must be one of gpt-5, 5.1, 5.2, 5.4, 5.5, DeepSeek-V4-Pro, DeepSeek-V-3.2 (GPT-5.6/6.x **not documented**); eval model: any chat-completion model; the agent's own model can be your new target (e.g. gpt-6-luna).
- Runs execute the agent's tools: use read-only or isolated resources. Nothing is applied to production automatically.
- Hosted-agent optimization requires the Responses protocol; not in Norway East. `azd ai agent optimize` doesn't support the legacy agent `eval.yaml` (the optimize-targets page still shows `--config eval.yaml`: check your extension version).
- Optimized instructions are often longer: weigh score gain against token use. Preview additions: skill optimization from traces, Insights → optimizer, cost optimization.

## Evaluating Model Router vs a Fixed Model

[Evaluate model router](https://learn.microsoft.com/azure/foundry/openai/how-to/evaluate-model-router): same dataset, evaluators, system instructions and output limits as a single-model baseline; acceptance criteria for quality, cost, P50/P95 latency and policy set up front.

```python
target = {"type": "azure_ai_model", "model": os.environ["MODEL_ROUTER_DEPLOYMENT"]}
```

- Router can only be the **target**; use a fixed, non-router judge.
- Portal cost estimate is for Global Standard only, broken down by selected model.
- Skews: the router drops unsupported optional parameters unless `require_parameters`; effective context = smallest in pool/subset; log `response.model` per item.
- **Auto** (`model="auto"`) as a model target isn't covered by the how-to: collect its responses yourself (`call_model(client, "auto", ...)`) and run a dataset evaluation.
- Repeat periodically: the pool changes under the same router version.

## Evaluating Responses-API Apps

Evaluators don't change; collection does. Read `output_text`, check `status` on every response and report `incomplete` separately (reserve ≥ 25,000 tokens for reasoning + output), keep `function_call` / `function_call_output` items for tool evaluators, and use multi-turn evaluation for agents.

## Acceptance Gate (starting point, tune per workload)

| Check | Gate |
|---|---|
| Coherence, relevance (1–5) | ≥ 3.5 and no significant drop vs current |
| Groundedness (RAG) | ≥ 4.0 |
| Quality rubric (`boolean` gates) | 100% pass on mandatory dimensions |
| Safety | No increase in violations; safety rubric shows no new over-refusal |
| `status: incomplete` rate | Not above current |
| Latency P95, tokens per request | Within the agreed budget vs current |

Dataset size: smoke 10–20 rows; pre-production 100–500; full regression 500+ from real traffic (PII-scrubbed with `src.pii.redact_jsonl_file`).

## Bring Your Own Evaluation Stack (MLflow or similar)

Enterprise customers often already track evaluations (for example in MLflow) with golden datasets per scenario. Fit alongside it, don't replace it:

- **Datasets:** exchange JSONL files (`prompt` required; `system_prompt`, `expected_output`, `context`, `tools`, `metadata`); keep the source dataset version in `metadata`. Foundry trace datasets can be downloaded from the Data tab.
- **Scores:** run this repo's LLM-as-judge / rubric or `azure-ai-evaluation` locally. `evaluate()` returns aggregate `metrics` plus row-level results and `output_path` writes JSON ([evaluate SDK](https://learn.microsoft.com/azure/foundry-classic/how-to/develop/evaluate-sdk)); `quick_evaluate()` returns `metrics` and `rows`. Log them with the tracker's own API (MLflow: `start_run`, `log_params`, `log_metrics`, `log_artifact` per [MLflow Tracking APIs](https://mlflow.org/docs/latest/ml/tracking/tracking-api/); Azure ML workspaces are MLflow-compatible tracking servers).
- **State clearly:** no official integration between azure-ai-evaluation / Foundry evaluations and MLflow is documented; present it as an export pattern.
- Log dataset version, judge model/deployment and evaluator or rubric version as run parameters so trends never mix judges.
- Detail: [`docs/evaluation-guide.md#bring-your-own-evaluation-stack`](../../../docs/evaluation-guide.md#bring-your-own-evaluation-stack).

## Continuous Evaluation and Live Tracking

- Keep one eval definition per use case and add a run per model generation; schedule runs (CI or Foundry) on the production model and, if used, on the router.
- **Loop:** production traces (OpenTelemetry GenAI conventions → Application Insights) → curated dataset ([traces to dataset](https://learn.microsoft.com/azure/foundry/observability/how-to/traces-to-dataset): `max_samples` 1–1,000 intelligent sampling, redaction on by default, OTel third-party agents supported) → periodic evaluation → trend (agent Monitor tab, Insights) → new golden rows.
- **Evaluation rules** ([continuous and scheduled evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/continuous-scheduled-evaluation), `azure-ai-projects>=2.11.0`, App Insights connected, project identity = Foundry User): scheduled (timer; recent traces or fixed queries) and continuous (`ContinuousEvaluationRuleAction(eval_id=…, max_hourly_runs=100)` on `RESPONSE_COMPLETED`). Continuous doesn't apply to external agents: use a scheduled trace evaluation with `otel_agent_id`.
- Keep the same rules and evaluators across the cut-over so the model change shows as a step on one trend line; export runs to the team's tracker if that's the system of record.
- Version datasets; alert on pass-rate drops; don't wait for a retirement notice.

## Environment Variables

| Variable | Use |
|---|---|
| `AZURE_OPENAI_ENDPOINT` | Model and judge endpoint (Entra by default) |
| `EVAL_MODEL` | Judge model id (default `gpt-6-luna`) |
| `EVAL_MODEL_DEPLOYMENT` | Judge deployment name, if it differs from `EVAL_MODEL` |
| `AZURE_AI_PROJECT_ENDPOINT` | Foundry project for cloud evals |
| `AZURE_OPENAI_TOKEN_SCOPE` | Optional Entra scope override |
| `GPT6_LUNA_DEPLOYMENT`, `GPT62_SOL_DEPLOYMENT`, `GPT51_DEPLOYMENT`, … | Model deployments (`DEPLOYMENT_ENV_VARS` in `src/config.py`) |
| `MODEL_ROUTER_DEPLOYMENT`, `FOUNDRY_RESOURCE_ENDPOINT` | Router deployment / Auto endpoint |
| `DECISION_DEPLOYMENT_NAME`, `AZURE_ENDPOINT` | Decision-1 judge (Learn sample names) |

## Must Not

- Change the judge between runs you compare, or use the candidate (or the router) as judge.
- Use an unlisted model as quality-rubric judge without stating it's undocumented.
- Use Decision-1.1 as judge, or Decision-1 for safety, audio, image, task-level rubric or optimizer-driving evaluators.
- Gate on similarity metrics (BLEU, ROUGE, F1, cosine).
- Validate an optimizer candidate on the data it was optimized on.
- Run Agent Optimizer against tools that write to production.
- Rely on stored completions for datasets or scheduled evals.
- Claim a native MLflow integration for azure-ai-evaluation or Foundry evaluations (not documented).
- Count `status: incomplete` responses as quality regressions without flagging them.

## Repository Resources

- `src/evaluate/core.py` (`MigrationEvaluator`, `load_test_cases`), `src/evaluate/local_eval.py`, `src/evaluate/foundry.py` (`FoundryEvalsClient`), `src/evaluate/custom.py`, `src/evaluate/scenarios/`, `src/pii.py`, `data/golden_*.jsonl`
- [`docs/evaluation-guide.md`](../../../docs/evaluation-guide.md) · [`docs/rubric-evaluation.md`](../../../docs/rubric-evaluation.md) · [`docs/agent-optimizer.md`](../../../docs/agent-optimizer.md) · [`docs/cloud-eval-tracking-across-models.md`](../../../docs/cloud-eval-tracking-across-models.md) · [`docs/model-router.md`](../../../docs/model-router.md) · [`docs/building-golden-datasets.md`](../../../docs/building-golden-datasets.md)

## References

- [Cloud evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation) · [Built-in evaluators](https://learn.microsoft.com/azure/foundry/concepts/built-in-evaluators) · [azure-ai-evaluation](https://learn.microsoft.com/python/api/overview/azure/ai-evaluation-readme)
- [Rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators) · [Quality](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/quality-rubric-evaluators) · [Safety](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/safety-rubric-evaluators) · [Task-level](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/task-level-rubric-evaluator)
- [Continuous and scheduled evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/continuous-scheduled-evaluation) · [Traces to dataset](https://learn.microsoft.com/azure/foundry/observability/how-to/traces-to-dataset) · [Monitor agents](https://learn.microsoft.com/azure/foundry/observability/how-to/how-to-monitor-agents-dashboard) · [Tracing concepts](https://learn.microsoft.com/azure/foundry/observability/concepts/trace-agent-concept)
- [Decision model judge](https://learn.microsoft.com/azure/foundry/observability/how-to/decision-model-judge) · [Evaluate conversations](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation-conversations) · [Insights](https://learn.microsoft.com/azure/foundry/observability/how-to/agent-insights) · [Human in the loop](https://learn.microsoft.com/azure/foundry/observability/how-to/human-in-the-loop)
- [Agent Optimizer](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview) · [Quickstart: hosted agent](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-optimize-hosted-agent) · [Prompt Optimizer](https://learn.microsoft.com/azure/foundry/observability/how-to/prompt-optimizer)
- [Evaluate model router](https://learn.microsoft.com/azure/foundry/openai/how-to/evaluate-model-router) · [Ignite 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)
