# Evaluation Guide

> **Last verified:** December 2026 · Status labels (GA/preview) and SDK versions come from the official pages linked inline. Where official sources disagree, both are shown.

The evaluation framework helps you **detect regressions** before deploying a new model in production, whether you move from GPT-4o to GPT-5.1, from GPT-5.x to GPT-6.x, or from a fixed model to [model router](model-router.md). It works by running the same prompts through both your current (source) and target models, then comparing the outputs using automated metrics and LLM-as-Judge scoring.

> **Why evaluate?** Auto-upgrades and model swaps can subtly change behavior — a model might be "better" on benchmarks but worse for your specific prompts, schemas, or tone. Always evaluate on **your** data before switching.

> **Why LLM-as-judge, not similarity?** This repo uses LLM-as-judge (semantic correctness, groundedness, relevance) rather than similarity-based metrics (cosine similarity, BLEU, ROUGE). Similarity metrics only measure whether the output *changed* — not whether it *improved or regressed*. Two answers can be textually different but equally correct, or textually similar but one subtly wrong. For model migration, what matters is whether the new model's answer is **correct, grounded, and relevant** — not whether it's lexically identical to the old one.

---

## Evaluation Approaches

This repo supports three evaluation approaches, from lightweight to enterprise:

| Approach | Where It Runs | Package | Best For |
|----------|--------------|---------|----------|
| **Built-in LLM-as-Judge** | Local (Python) | this repo (`src/evaluate`) | Quick A/B comparisons, no extra dependencies |
| **Azure AI Evaluation SDK** | Local (Python) | `azure-ai-evaluation` (current: 1.18.12) | Pre-built quality metrics (groundedness, fluency, etc.) |
| **Microsoft Foundry Cloud Eval** | Cloud (Foundry portal) | `azure-ai-projects` 2.x (`>=2.2.0`) | Tracking metrics across model generations, team dashboards, CI/CD |

> **📝 Note — which package for what.** The Foundry classic-to-new migration guide splits the work: `azure-ai-projects` 2.x for remote (cloud) evaluations and `azure-ai-evaluation` for local ones; `azure-ai-projects` 1.x targets the classic portal ([Navigate from classic](https://learn.microsoft.com/azure/foundry/how-to/navigate-from-classic)). Cloud evaluation samples install `azure-ai-projects>=2.2.0` ([Cloud evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation)); the current `azure-ai-evaluation` version is 1.18.12 ([package readme](https://learn.microsoft.com/python/api/overview/azure/ai-evaluation-readme)).

Beyond the three core approaches, Microsoft Foundry added several evaluation capabilities that matter for upgrades. Each has its own section below:

| Capability | Status | Section |
|---|---|---|
| Choosing the judge model (default `gpt-6-luna`) | — | [Choosing the judge model](#choosing-the-judge-model) |
| Rubric evaluators (quality, safety, task-level) | Preview (quality: sources disagree) | [Rubric Evaluation guide](rubric-evaluation.md) |
| Microsoft-Decision-1 as judge | Preview | [Microsoft-Decision-1 as judge](#microsoft-decision-1-as-judge-preview) |
| Multi-turn (conversation-level) evaluation | GA | [Multi-turn evaluation](#multi-turn-conversation-level-evaluation) |
| Insights from production traces | GA | [Insights and human annotation](#insights-and-human-annotation) |
| Human annotation (Human in the loop) | Preview | [Insights and human annotation](#insights-and-human-annotation) |
| Model router vs fixed model | — | [Evaluating model router](#evaluating-model-router-against-a-fixed-model) |
| Responses-API apps and agents | — | [Evaluating Responses-API apps and agents](#evaluating-responses-api-apps-and-agents) |
| Existing evaluation stack (MLflow or similar) | Generic pattern; no product integration documented | [Bring your own evaluation stack](#bring-your-own-evaluation-stack) |
| Continuous and scheduled evaluation from production traces | See section | [Live tracking from production traces](#live-tracking-from-production-traces) |

### 1. Built-in LLM-as-Judge

The `MigrationEvaluator` class runs the same prompts through both models and uses an LLM to judge the outputs. No extra Azure resources needed beyond your OpenAI deployments. The judge is the model in `EVAL_MODEL` (default `gpt-6-luna`), called through `EVAL_MODEL_DEPLOYMENT` when the deployment name differs.

```python
from src.evaluate.scenarios import create_rag_evaluator

evaluator = create_rag_evaluator(
    source_model="gpt-4o",
    target_model="gpt-6-sol",
)
report = evaluator.run()
report.print_report()
```

**What it does:**
1. Sends each test case to both the source and target models
2. Collects the responses
3. Uses an LLM judge to score each response on scenario-specific metrics
4. Generates a comparison report with pass/fail per metric

### 2. Azure AI Evaluation SDK (Local)

The `azure-ai-evaluation` SDK provides pre-built evaluators for quality metrics. It runs locally but uses Azure OpenAI as the judge model.

```python
from src.evaluate.local_eval import run_local_evaluation, get_model_config

# get_model_config() reads from env vars (AZURE_OPENAI_ENDPOINT, etc.)
# Omit deployment to use EVAL_MODEL_DEPLOYMENT, then EVAL_MODEL (default: gpt-6-luna)
model_config = get_model_config(deployment="gpt-6-luna")  # judge model

results = run_local_evaluation(
    data=report.to_dataframe(),
    evaluators=["groundedness", "relevance", "coherence", "fluency"],
    model_config=model_config,
)
```

**Supported evaluators:**
- `groundedness` — Is the response grounded in the provided context?
- `relevance` — Does the response address the question?
- `coherence` — Is the response logically structured?
- `fluency` — Is the language natural and readable?
- `similarity` — How similar is the response to a reference answer? *(supplementary only)*
- `f1_score` — Token-level overlap with reference *(supplementary only)*

> **📝 Note:** `similarity` and `f1_score` measure whether the output *changed*, not whether it got better or worse. Use them only next to the LLM-as-judge metrics above, never as the release gate.

### 3. Microsoft Foundry Cloud Evaluation

Upload your eval data to Microsoft Foundry and run evaluations in the cloud with the `azure-ai-projects` 2.x evals API (`project_client.get_openai_client()` → `openai_client.evals.create(...)` → `openai_client.evals.runs.create(...)`). Results are stored persistently, enabling you to **compare runs across model generations** in the Foundry portal.

```python
from src.evaluate.foundry import FoundryEvalsClient

foundry = FoundryEvalsClient()
results = foundry.evaluate_comparison(
    report,
    metrics=["coherence", "fluency", "relevance"],
)
```

> 📖 **[Cloud Eval Tracking deep dive →](cloud-eval-tracking-across-models.md)** — how to create reusable eval definitions, compare runs side-by-side in the Foundry portal with statistical significance testing, and integrate into CI/CD pipelines.

---

## Choosing the Judge Model

The judge is the model that scores responses. It's a separate deployment from the models you compare, and it should stay **fixed** across all runs you want to compare. Changing the judge changes the scores.

**This repo's default judge is `gpt-6-luna`**, read from `EVAL_MODEL` (judge model id, used to pick the right parameters) and `EVAL_MODEL_DEPLOYMENT` (deployment name, defaults to `EVAL_MODEL`). Override it per call (`MigrationEvaluator(judge_model=..., judge_deployment=...)`, `get_model_config(deployment=...)`) or in `.env`.

Official pages put constraints on which judge you can use, and they differ by feature:

| Feature | Documented judge requirement | Is `gpt-6-luna` covered? |
|---|---|---|
| Insights | "Foundry supports only GPT models as the judge model … Use GPT-5 or a newer GPT model." ([Insights](https://learn.microsoft.com/azure/foundry/observability/how-to/agent-insights)) | Yes (GPT-6 is newer than GPT-5) |
| Quality rubric evaluators | Recommended: gpt-5.5, gpt-5.4, gpt-5.4-mini (best balance), gpt-5.4-nano, gpt-5.2, gpt-5.1, gpt-5, gpt-5-mini, gpt-5-nano; acceptable: gpt-4.1, gpt-4o ([Quality rubric evaluators](https://learn.microsoft.com/azure/foundry/concepts/evaluation-evaluators/quality-rubric-evaluators)) | **Not documented.** GPT-5.6 and GPT-6.x aren't listed. Use a listed judge for rubrics. |
| Agent Optimizer eval model | "Any chat-completion model" ([Agent Optimizer overview](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview)) | Yes |
| Model router evaluation | The router "can only be the evaluation target. It can't be the judge (grader), the synthetic data generator, or the simulator." ([Evaluate model router](https://learn.microsoft.com/azure/foundry/openai/how-to/evaluate-model-router)) | n/a — don't use `model="auto"` or a router deployment as judge |
| Decision judge | Only Microsoft-Decision-1; Microsoft-Decision-1.1 isn't supported as a judge ([Decision model judge](https://learn.microsoft.com/azure/foundry/observability/how-to/decision-model-judge)) | n/a |

> **⚠️ Important — reasoning models as judges.** `gpt-6-luna` is a reasoning model: its default `reasoning_effort` is `medium` ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)), so every judge call also spends reasoning tokens. Reasoning models take `max_completion_tokens` (Chat Completions) or `max_output_tokens` (Responses), not `max_tokens`. Support for `temperature` on GPT-6 is **in conflict** between sources: the GPT-6 feature table on the Reasoning page marks it supported, the same page's "Unsupported parameters" section says only GPT-6 Astra supports it, and OpenAI's [GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model) says to omit it. Don't set `temperature` on a GPT-6 judge prompt. How each `azure-ai-evaluation` built-in evaluator handles a GPT-6 judge isn't documented in the pages reviewed: before you switch judges, score a small labeled sample with both the old and new judge and compare.

> **💡 Tip — judge lifecycle.** Judges retire too. If you keep evaluation history for a year, pick a judge whose retirement date is beyond that window (for example `gpt-6-luna` retires 2028-03-11, per the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)). When you must change the judge, re-score the stored baseline with the new judge before comparing.

---

## Pre-built Scenarios

Each scenario includes sample test data and adapted metrics — ready to run out of the box. Use them as-is for a quick smoke test, or replace the test data with your own production samples.

### RAG (Retrieval-Augmented Generation)

**Metrics:** Groundedness, Relevance, Coherence

Tests whether the model generates accurate answers from provided context documents without hallucinating.

```python
from src.evaluate.scenarios import create_rag_evaluator

evaluator = create_rag_evaluator(
    source_model="gpt-4o",
    target_model="gpt-6-sol",
)
report = evaluator.run()
```

**Included test cases (8):**
- Company policy Q&A
- Financial report analysis
- Legal document interpretation
- Technical documentation lookup
- Multi-document synthesis

### Tool Calling

**Metrics:** Tool Accuracy, Parameter Accuracy

Tests whether the model selects the correct tool and passes the right parameters.

```python
from src.evaluate.scenarios import create_tool_calling_evaluator

evaluator = create_tool_calling_evaluator(
    source_model="gpt-4.1",
    target_model="gpt-6-luna",
)
report = evaluator.run()
```

> **⚠️ Important — tools on GPT-6.x.** On Chat Completions, gpt-6-astra, gpt-6.1-sol and the gpt-6.2 models fail on any request with tools, and gpt-6-sol, gpt-6-luna and gpt-6.1-terra accept tools only with `reasoning_effort: none`. The Responses API is the fix ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). This repo's `call_model()` routes such requests to the Responses API for you. If your own app makes the calls, see [Responses API migration](responses-api-migration.md) before you evaluate.

**Included test cases (8):**
- Weather API calls
- Calendar event creation
- Email composition
- Database queries
- Multi-step tool chains

### Translation

**Metrics:** Fluency, Coherence, Relevance

Tests translation quality across language pairs and domains.

```python
from src.evaluate.scenarios import create_translation_evaluator

evaluator = create_translation_evaluator(
    source_model="gpt-4o-mini",
    target_model="gpt-5.4-mini",
)
report = evaluator.run()
```

**Included test cases (10):**
- French ↔ English (business)
- English → German (technical)
- Legal/regulatory translation
- Marketing copy localization

### Classification

**Metrics:** Accuracy, Consistency, Relevance

Tests classification tasks across multiple domains.

```python
from src.evaluate.scenarios import create_classification_evaluator

evaluator = create_classification_evaluator(
    source_model="gpt-4.1-mini",
    target_model="gpt-5.6-luna",
)
report = evaluator.run()
```

**Included test cases (16):**
- Sentiment analysis (positive/negative/neutral)
- Support ticket categorization
- Intent detection
- Priority assignment

---

## Custom Evaluators: Tailoring Quality Checks to Your Domain

The built-in evaluators (groundedness, relevance, etc.) cover most migration scenarios. But if your use case has **domain-specific quality criteria** — citation format compliance, regulatory language accuracy, brand tone consistency — you can create custom evaluators in minutes.

### Approach 1: LLM-as-Judge with Custom Criteria (5 minutes)

The simplest approach — write a plain-text description of what "good" looks like, and the LLM judges each response against it.

```python
from src.evaluate.custom import create_judge_evaluator

# Define your quality criteria in plain language
citation_judge = create_judge_evaluator(
    name="citation_compliance",
    criteria="""Score the response from 1 to 5 on citation compliance:
    5: Every factual claim has a citation in [Source: Name, Date] format
    4: Most claims cited, minor formatting issues
    3: Some claims cited, some missing
    2: Few or no citations present
    1: No citations at all, or fabricated sources
    """,
    # Optional: provide examples of good/bad responses
)

# Collect both models' responses once, then score them with the custom judge
from src.evaluate.core import MigrationEvaluator
from src.evaluate.custom import evaluate_custom

evaluator = MigrationEvaluator(
    source_model="gpt-4o",
    target_model="gpt-6-sol",          # the judge (default gpt-6-luna) must differ from both models
    test_cases="data/golden_rag.jsonl",
    target_reasoning_effort="low",     # per-side effort; source_reasoning_effort works the same way
)
source_items, target_items = evaluator.collect()

for src_item, tgt_item in zip(source_items, target_items):
    src = evaluate_custom(src_item["response"], [citation_judge],
                          query=src_item["query"], context=src_item["context"])
    tgt = evaluate_custom(tgt_item["response"], [citation_judge],
                          query=tgt_item["query"], context=tgt_item["context"])
    print(src["citation_compliance"]["score"], "→", tgt["citation_compliance"]["score"])

# Built-in metrics (coherence, fluency, relevance, groundedness) come from evaluator.run();
# note that run() calls both models again.
```

### Approach 2: Prompty-Based Evaluator (10 minutes)

Create a `.prompty` file that defines a structured judge prompt. This gives you more control over the scoring rubric and is reusable across evaluations.

Create `src/evaluate/prompts/my_custom_eval.prompty`:
```yaml
---
name: Brand Tone Evaluator
description: Evaluates whether responses match the company's brand voice guidelines.
model:
  api: chat
  parameters:
    max_completion_tokens: 25000  # reasoning judge: no temperature/max_tokens; reserve room for reasoning
inputs:
  response:
    type: string
    description: The model response to evaluate
  brand_guidelines:
    type: string
    description: The brand voice guidelines to check against
---
system:
You are a brand compliance evaluator. Score the response from 1 to 5 based on
how well it adheres to the provided brand voice guidelines.

Return ONLY a JSON object: {"score": <1-5>, "reason": "<brief explanation>"}

Brand guidelines:
{{brand_guidelines}}

Response to evaluate:
{{response}}
```

Then use it:
```python
from src.evaluate.custom import load_prompty_evaluator

brand_eval = load_prompty_evaluator(
    "src/evaluate/prompts/my_custom_eval.prompty",
    brand_guidelines="Tone: professional but warm. Avoid jargon. Use active voice. Max 3 sentences per paragraph."
)
```

### Approach 3: Code-Based Evaluator (15 minutes)

For deterministic checks that don't need an LLM — regex patterns, word counts, format validation, response time limits.

```python
from src.evaluate.custom import CodeEvaluator

# Example: Check JSON schema compliance
import json

@CodeEvaluator(name="json_schema_compliance")
def check_json_output(response: str, **kwargs) -> dict:
    """Check if the response is valid JSON with required fields."""
    try:
        data = json.loads(response)
        has_category = "category" in data
        has_priority = "priority" in data
        score = 1.0 if (has_category and has_priority) else 0.0
        return {"score": score, "reason": f"category={'✓' if has_category else '✗'}, priority={'✓' if has_priority else '✗'}"}
    except json.JSONDecodeError:
        return {"score": 0.0, "reason": "Response is not valid JSON"}

# Example: Check response length constraints
@CodeEvaluator(name="response_length")
def check_length(response: str, **kwargs) -> dict:
    """Penalize responses that are too short or too verbose."""
    word_count = len(response.split())
    if 20 <= word_count <= 500:
        return {"score": 1.0, "reason": f"{word_count} words — within range"}
    elif word_count < 20:
        return {"score": 0.3, "reason": f"{word_count} words — too brief"}
    else:
        return {"score": 0.5, "reason": f"{word_count} words — too verbose"}

# Example: Check language consistency
@CodeEvaluator(name="language_check")
def check_language(response: str, expected_language: str = "it", **kwargs) -> dict:
    """Verify the response is in the expected language."""
    # Simple heuristic — for production, use Azure AI Language detection
    italian_markers = ["il", "la", "di", "che", "è", "per", "un", "sono", "non", "con"]
    words = response.lower().split()
    marker_count = sum(1 for w in words if w in italian_markers)
    ratio = marker_count / max(len(words), 1)
    is_italian = ratio > 0.1
    score = 1.0 if is_italian else 0.0
    return {"score": score, "reason": f"Italian marker ratio: {ratio:.2f}"}
```

### Comparison: When to Use Which Approach

| Approach | Effort | Best For | Requires LLM? |
|----------|--------|----------|---------------|
| **LLM-as-Judge** | 5 min | Subjective quality (tone, style, domain accuracy) | Yes |
| **Prompty file** | 10 min | Reusable rubrics, team-shared criteria | Yes |
| **Code-based** | 15 min | Deterministic checks (format, length, schema, regex) | No |

> **💡 Combine them.** Use built-in metrics (groundedness, relevance) + one LLM-as-Judge for domain quality + one code-based check for format compliance. That covers 99% of enterprise evaluation needs.

---

## Using Your Own Test Data

Replace the built-in test cases with your production data for a realistic evaluation:

```python
from src.evaluate.core import MigrationEvaluator

from src.evaluate.core import TestCase

# Define your test cases (or pass a JSONL path; only "prompt" is required)
my_test_cases = [
    TestCase(
        prompt="What is our refund policy for premium subscribers?",
        system_prompt="You are a customer support assistant. Answer based on the provided context only.",
        context="Premium subscribers can request a full refund within 30 days...",
        expected_output="Premium subscribers are eligible for a full refund within 30 days of purchase.",
    ),
    # ... more cases from your production logs
]

evaluator = MigrationEvaluator(
    source_model="gpt-4o",
    target_model="gpt-6-sol",
    test_cases=my_test_cases,
    metrics=["groundedness", "relevance", "coherence"],
    target_reasoning_effort="low",
    target_verbosity="low",            # per-side verbosity (GPT-5+)
)

report = evaluator.run()
report.print_report()
```

**Tips for building your test set:**
- Sample 50-100 representative prompts from production logs
- Include edge cases and failure modes you've seen
- Include the full context (system prompt, tools, documents) — not just the user message
- If you have expected outputs, include them for reference-based metrics

> 📖 **[Building Golden Datasets deep dive →](building-golden-datasets.md)** — practical, step-by-step guide to building eval datasets from application logs of Responses API calls, APIM logs, agent traces, and synthetic generation. Covers LLM-only apps, AI Gateway apps, and agent-based apps.

---

## Interpreting Results

### Pass/Fail Thresholds

By default, the evaluator uses these acceptance thresholds:

| Metric | Threshold | Meaning |
|--------|-----------|---------|
| Groundedness | ≥ 4.0 / 5.0 | Response stays within provided context |
| Relevance | ≥ 4.0 / 5.0 | Response addresses the question |
| Coherence | ≥ 4.0 / 5.0 | Response is logically structured |
| Fluency | ≥ 4.0 / 5.0 | Language is natural and readable |
| Tool Accuracy | ≥ 0.9 | Correct tool selected 90%+ of the time |
| Parameter Accuracy | ≥ 0.85 | Correct parameters passed 85%+ of the time |

### What to Do When a Metric Drops

1. **Small drop (< 5%)** — Usually acceptable. Verify on a larger test set.
2. **Moderate drop (5-15%)** — Investigate specific failing test cases. May need prompt tuning for the new model.
3. **Large drop (> 15%)** — Consider a different target model or significantly rework prompts.

> **Prompt tuning tip:** Reasoning models respond best to prompts that state the goal, the constraints and the output contract; treat `reasoning_effort` as a tuning knob, not the first fix when quality drops ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). For GPT-4.x → GPT-6 Luna, OpenAI suggests starting with reasoning effort `none` ([OpenAI migration note](https://help.openai.com/en/articles/20001600-migrating-from-gpt-4x-to-gpt-6-luna)). For GPT-6.2, OpenAI suggests starting at `medium` (or `low` if you used `none`/`minimal`) and revisiting "be concise" instructions, because output is already more concise ([GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model)). To automate prompt re-tuning, see [Agent Optimizer and Prompt Optimizer](agent-optimizer.md).

---

## Microsoft-Decision-1 as Judge (Preview)

Instead of a generative judge, you can use **Microsoft-Decision-1**, a decision model that "answers each evaluation question with a probability instead of writing text" ([Decision model judge](https://learn.microsoft.com/azure/foundry/observability/how-to/decision-model-judge), 2026-11-17). Microsoft's tests on that page report faster evaluations and fewer results changing between runs than the generative judges tested. The trade-off: no written explanation per result.

Local SDK usage (verbatim from the Learn page):

```python
import os
from azure.identity import DefaultAzureCredential
from azure.ai.evaluation import CoherenceEvaluator

credential = DefaultAzureCredential()

# Use your Microsoft-Decision-1 deployment as the judge
decision_judge = {
    "type": "decision",
    "azure_endpoint": os.environ["AZURE_ENDPOINT"],
    "azure_deployment": os.environ["DECISION_DEPLOYMENT_NAME"],
}

coherence = CoherenceEvaluator(model_config=decision_judge, credential=credential)
```

In a cloud evaluation, the same page sets the judge per testing criterion with `initialization_parameters={"model": decision_deployment_name}`, so one eval can mix a Decision judge for some evaluators and a generative judge for others. (This repo's `FoundryEvalsClient` passes the judge as `deployment_name`, the key used in the rubric sample.)

What's supported, per source:

| Topic | What the sources say |
|---|---|
| Built-in evaluators | The Learn table lists 15: coherence, fluency, groundedness, relevance, retrieval, response completeness, similarity, intent resolution, tool call accuracy (scale) and task adherence, task completion, tool call success, tool input accuracy, tool output utilization, tool selection (pass/fail). The [TechCommunity post](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/microsoft-decision-1-as-a-judge-in-foundry-evaluations/4572676) says 19, adding customer satisfaction, deflection rate and two composites. **Count not reconciled — rely on the Learn table.** |
| Rubric evaluators | TechCommunity: quality rubrics work with Decision-1; the task-level rubric doesn't use it. The quality-rubric judge list on Learn doesn't include Decision-1. See [Rubric Evaluation](rubric-evaluation.md#rubrics-and-the-microsoft-decision-1-judge). |
| Not supported | "This preview doesn't support safety, audio, image, or task-level rubric evaluators" ([Ignite 2026 announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)). |
| Limits | Context window of 32,768 tokens per input; text and JSON only; not fully deterministic ([Decision model judge](https://learn.microsoft.com/azure/foundry/observability/how-to/decision-model-judge)). |
| Agent Optimizer | Use an LLM judge: the optimizer learns from judge reasons, which Decision-1 doesn't write (TechCommunity). |
| Microsoft-Decision-1.1 | GA for classification, routing, ranking and grading in apps ([Decision-1.1](https://learn.microsoft.com/azure/foundry/foundry-models/how-to/use-foundry-models-microsoft-decision)), but "**isn't supported as an evaluation judge**". |
| Lifecycle | Microsoft-Decision-1 version 1 is Preview and retires **2027-02-04** ([retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)). |

> **⚠️ Important — minimum `azure-ai-evaluation` version is in conflict.** Learn says "Decision model judges need version 1.18.11 or later." The [Ignite 2026 announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) and the TechCommunity post say 1.18.12 or later. Installing the current version (1.18.12) satisfies both.

> **💡 Tip:** The Learn page suggests running a Decision judge on every response and re-evaluating failed or borderline results with a generative judge when you need a written explanation. Given the 2027-02-04 retirement date of the preview model, don't make it the only judge of a long-running baseline.

---

## Multi-turn (Conversation-Level) Evaluation

Multi-turn evaluation is **GA** ([Ignite 2026 announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)). The Learn how-to, [Evaluate conversations](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation-conversations), carries no preview label, although its REST sample still uses `api-version=2025-11-15-preview`.

Conversation-level evaluation scores a complete conversation (a JSONL `messages` array) instead of one query-response pair. Per that page, it catches problems turn-level evaluation misses, such as an agent repeating the same failing action across turns while each single reply looks fine.

**Why it matters for upgrades:** newer models change multi-turn behavior, not just single answers. For example, on GPT-5.6 and GPT-6 `reasoning.context` defaults to `all_turns`, so "expect higher token consumption on multi-turn conversations even when your code doesn't change" ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).

> **📝 Note:** This repo's `data/golden_multiturn.jsonl` flattens the history into the `prompt` field, which is a turn-level test (it scores the last reply). For conversation-level scoring, convert those rows to a `messages` array and follow the Learn how-to. Voice conversations have a separate how-to ([Evaluate recorded voice conversations](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation-audio-conversations)); its GA/preview status isn't stated.

---

## Insights and Human Annotation

Two capabilities turn production traffic into evaluation input. Both need tracing to Application Insights.

| Capability | Status | What it does | Upgrade use |
|---|---|---|---|
| **[Insights](https://learn.microsoft.com/azure/foundry/observability/how-to/agent-insights)** | GA per the [Ignite 2026 announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026); public preview from September 2026 ([September update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-september-2026)); no preview label on Learn | Surfaces recurring issues from production traces (failures, hallucinations, token spikes) with representative traces, affected agent versions, a likely cause and a next action. Judge: "Use GPT-5 or a newer GPT model." | After a canary, scan the new model version's traces for issues your golden set missed. Insights can send a finding to [Agent Optimizer](agent-optimizer.md) (preview). |
| **[Human in the loop](https://learn.microsoft.com/azure/foundry/observability/how-to/human-in-the-loop)** | Preview | Reviewers annotate traces with ratings, tags, comments and expected outputs. Foundry builds dataset rows from them and can generate a task-level rubric per row. | Turn every issue found during rollout into a regression row, then score future upgrades with the [task-level rubric](rubric-evaluation.md). |

---

## Evaluating Model Router Against a Fixed Model

If the upgrade option is [model router](model-router.md) instead of a single newer model, evaluate it like any candidate, with one twist: the router picks a different underlying model per request. The official guidance ([Evaluate model router](https://learn.microsoft.com/azure/foundry/openai/how-to/evaluate-model-router), 2026-11-08):

- Compare the router deployment with a **single-model baseline** on the same dataset, evaluators, system instructions and output limits.
- Set acceptance criteria up front for **quality, cost, latency (P50/P95) and policy** (allowed models, regions, deployment types).
- The router **can only be the target**, never the judge, synthetic data generator or simulator.
- In the portal each model-target run reports P50/P95 latency and, **for Global Standard only**, an estimated cost broken down by the models the router selected.
- In the SDK, set the `azure_ai_model` target to the router deployment:

```python
import os

target = {
    "type": "azure_ai_model",
    "model": os.environ["MODEL_ROUTER_DEPLOYMENT"],  # Your model router deployment name
}
```

Use it in the `azure_ai_target_completions` data source shown in [Cloud Eval Tracking, Step 3b](cloud-eval-tracking-across-models.md#step-3b--create-runs-with-model-targets-foundry-generates-responses), and create a second run with the baseline deployment. An open-source Model Router Auto Evaluation toolkit is also referenced on that page.

> **⚠️ Important — things that skew a router comparison:**
> - The router **drops optional parameters** the selected model doesn't support (for example `temperature` on a reasoning model) unless you set `routing_config.require_parameters` ([Model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router)). Your baseline may honor a parameter the router silently drops.
> - The effective context window is the **smallest** in the pool or subset.
> - The how-to documents a router **deployment** as the target. Evaluating **Auto** (`model="auto"`, preview, no deployment) as a model target isn't covered there; to test Auto, collect its responses yourself and use a dataset evaluation.

---

## Evaluating Responses-API Apps and Agents

Chat Completions remains supported, but the Responses API is the recommended newer API ([Azure OpenAI to Responses](https://learn.microsoft.com/azure/developer/ai/how-to/azure-openai-to-responses)), and for some GPT-6.x models it's the only way to use function tools. Evaluation itself doesn't change: evaluators see `query`, `response` (and `context`, tool calls or `messages` where needed). What changes is how you **collect** the response.

1. **Collect from your real app.** Call the app (or the model) the way production does, read `response.output_text` (the Responses equivalent of `choices[0].message.content`), and submit the pairs as a dataset evaluation ([Cloud Eval Tracking, Step 3a](cloud-eval-tracking-across-models.md#step-3a--create-runs-with-pre-computed-responses-dataset-evaluation)).
2. **Check `status` on every response.** Reasoning models can stop with `status: incomplete` when the output budget runs out; the guidance is to reserve at least 25,000 tokens for reasoning and output ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). Flag incomplete responses separately, otherwise they show up as quality regressions.
3. **Keep tool turns intact.** With function calls, the `function_call` and `function_call_output` items (and reasoning items, via `previous_response_id`) are part of the conversation. For tool-use evaluators, map the tool calls into the evaluator inputs described in [Built-in evaluators](https://learn.microsoft.com/azure/foundry/concepts/built-in-evaluators).
4. **Agents:** evaluate whole conversations with [multi-turn evaluation](#multi-turn-conversation-level-evaluation), and use [Insights](#insights-and-human-annotation) on production traces. Hosted-agent optimization requires the Responses protocol ([Agent Optimizer overview](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview)).

> 📖 For the code changes, see [Responses API migration](responses-api-migration.md).

---

## Bring Your Own Evaluation Stack

Enterprise customers often already run evaluations in an existing tracker, for example MLflow, with golden datasets per scenario (chatbot, agents, RAG). You don't need to replace it to use this repo. The parts fit together like this:

| This repo provides | Your existing stack keeps |
|---|---|
| Golden datasets as JSONL (`prompt` required; `system_prompt`, `expected_output`, `context`, `tools`, `metadata` optional) in [`data/`](../data/) | Dataset registry and versioning |
| LLM-as-judge and [rubric](rubric-evaluation.md) scoring, A/B runs between the current and the target model | Experiment tracking, dashboards, approvals |
| JSON results (`report.save()`, `quick_evaluate(..., output_path=...)`) | Long-term history and trend across releases |

**What's documented:**

- Local `evaluate()` in `azure-ai-evaluation` "outputs results in a dictionary, which contains aggregate metrics and row-level data and metrics" ([Evaluate locally with the Azure AI Evaluation SDK](https://learn.microsoft.com/azure/foundry-classic/how-to/develop/evaluate-sdk)); `output_path` writes them to JSON, and `azure_ai_project` optionally logs the run to Foundry too ([package readme](https://learn.microsoft.com/python/api/overview/azure/ai-evaluation-readme)). This repo's `quick_evaluate()` wraps it and returns `metrics` and `rows`.
- MLflow's tracking API logs parameters, metrics and artifacts on a run (`mlflow.start_run`, `log_params`, `log_metrics`, `log_artifact`) ([MLflow Tracking APIs](https://mlflow.org/docs/latest/ml/tracking/tracking-api/)). Azure Machine Learning workspaces are MLflow-compatible and can be "your tracking server for any MLflow code" ([MLflow and Azure Machine Learning](https://learn.microsoft.com/azure/machine-learning/concept-mlflow)).

**What isn't documented:** a product integration between `azure-ai-evaluation` (or Foundry evaluations) and MLflow. The code below is a generic export pattern: you call your tracker's own API with the scores.

```python
import os

import mlflow  # your existing tracker

from src.evaluate.local_eval import get_model_config, quick_evaluate

os.makedirs("data/results", exist_ok=True)

items = [  # load from your golden JSONL; responses collected from the target model
    {"query": "...", "response": "...", "context": "..."},
]
result = quick_evaluate(
    items,
    metrics=["groundedness", "relevance", "coherence"],
    model_config=get_model_config(),          # pinned judge
    output_path="data/results/rag_gpt-6-sol.json",
)

with mlflow.start_run(run_name="rag-gpt-6-sol"):
    mlflow.log_params({"scenario": "rag", "target_model": "gpt-6-sol", "judge": "gpt-6-luna"})
    mlflow.log_metrics({k: v for k, v in result["metrics"].items() if isinstance(v, (int, float))})
    mlflow.log_artifact("data/results/rag_gpt-6-sol.json")  # row-level results
```

> **💡 Tip:** Keep the comparison fair across stacks: the same golden dataset version, the same judge model and deployment, and the same evaluator or rubric definition for the old and the new model. Log those three as run parameters so a trend line never mixes judges.

> **📝 Note:** Moving datasets is a file operation, not an integration: export your existing golden sets as JSONL with the fields above (see [Building Golden Datasets](building-golden-datasets.md#reusing-datasets-across-evaluation-stacks)), or download a Foundry dataset from the Data tab and convert it.

---

## Live Tracking from Production Traces

A pre-release A/B test tells you the new model is good enough today. Live tracking tells you it stays good on real traffic. Microsoft Foundry documents each step of the loop:

```mermaid
flowchart LR
    T["Production traces<br/>(OpenTelemetry → Application Insights)"] --> D["Curated dataset<br/>traces-to-dataset,<br/>intelligent sampling"]
    D --> E["Periodic evaluation<br/>scheduled / continuous rules"]
    E --> W["Trend over time<br/>Monitor tab, Insights"]
    W -->|"recurring issue"| G["Add rows to the<br/>golden dataset"]
    G --> E
```

| Step | What the docs say |
|---|---|
| **Trace** | Foundry uses the OpenTelemetry GenAI semantic conventions and stores traces in Application Insights; Microsoft Agent Framework and LangChain are among the instrumented frameworks ([tracing concepts](https://learn.microsoft.com/azure/foundry/observability/concepts/trace-agent-concept)). The conventions have Development status and can change. |
| **Curate** | Data generation turns traces into a versioned dataset. `max_samples` (1–1,000) uses intelligent sampling that filters low-intent traffic and picks a diverse subset; private content is redacted by default; "OpenTelemetry-instrumented third-party agents are also supported" ([traces to dataset](https://learn.microsoft.com/azure/foundry/observability/how-to/traces-to-dataset)). |
| **Evaluate periodically** | Scheduled rules evaluate recent traces or a fixed query set on a timer; continuous rules score Foundry agent responses as they complete. For external agents, use a scheduled trace evaluation with `otel_agent_id` ([continuous and scheduled evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/continuous-scheduled-evaluation)). |
| **Watch the trend** | The Agent Monitoring Dashboard shows token usage, latency, run success rate and evaluation results over a time range ([monitor agents](https://learn.microsoft.com/azure/foundry/observability/how-to/how-to-monitor-agents-dashboard)); [Insights](#insights-and-human-annotation) surfaces recurring issues. |

For a model upgrade, keep the same rules and evaluators before and after the cut-over: the trend then shows the change of model as a step, on the same scale. If your system of record is another tracker, export each periodic run the same way as in [Bring your own evaluation stack](#bring-your-own-evaluation-stack).

> **⚠️ Important:** Production traces contain user data. Keep the default redaction unless your privacy, retention and dataset-access rules allow otherwise ([traces to dataset](https://learn.microsoft.com/azure/foundry/observability/how-to/traces-to-dataset)), and see this repo's [PII redaction](building-golden-datasets.md#pii-redaction-scrubbing-production-data-for-evaluation) for data you export yourself.

---

## Interactive Notebooks

- **[azure_openai_evaluation_guide.ipynb](../azure_openai_evaluation_guide.ipynb)** — Step-by-step walkthrough of all evaluation approaches with live code cells
- **[azure_openai_migration_technical.ipynb](../azure_openai_migration_technical.ipynb)** — Technical migration guide covering API changes

---

## Next Steps

- **[Cloud Eval Tracking](cloud-eval-tracking-across-models.md)** — track metrics across model generations in Microsoft Foundry
- **[Rubric Evaluation](rubric-evaluation.md)** — score responses against your own business rules, tone and policies
- **[Agent Optimizer and Prompt Optimizer](agent-optimizer.md)** — re-tune prompts for the new model, then validate
- **[Lifecycle Best Practices](llm-upgrade-lifecycle-best-practices.md)** — continuous evaluation as part of the upgrade lifecycle
- **[Building Golden Datasets](building-golden-datasets.md)** — datasets from production traffic and traces
- **[API Changes](api-changes-by-model.md)** — understand the code changes needed before evaluating
