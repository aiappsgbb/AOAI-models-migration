# Migration Feasibility Assessment Framework

> Last verified: December 2026

> **⚠️ Important:** Retirement dates, model capabilities, and regional availability change frequently. Always verify against the official **[model retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)** and **[Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)** before committing to an upgrade plan.

## Overview

Choosing the right target model is only step one. Before committing engineering time, budget, and rollout planning, evaluate whether the upgrade is actually feasible for **your** workload. The framework applies to any upgrade: GPT-4o or GPT-4.1 to GPT-5.x / GPT-6.x, an older GPT-5.x to GPT-5.6 or GPT-6.x, or a fixed model to [model router](model-router.md).

> **📝 Note:** This is the *Assess* phase of Microsoft's six-phase process (Discover → Assess → Adapt → Validate → Roll out → Retire) in the [model migration guidance](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration).

This guide provides a practical framework for assessing migration feasibility across six dimensions:

1. **Quality Drift**
2. **Latency Impact**
3. **Cost Delta**
4. **Prompt Compatibility**
5. **Capacity & Regional Availability**
6. **Retirement Runway**

Use this framework after reading **[Migration Paths](migration-paths.md)** and before starting implementation work.

```mermaid
graph TD
    A[Choose target model] --> B[Assess feasibility]
    B --> C[Quality Drift]
    B --> D[Latency Impact]
    B --> E[Cost Delta]
    B --> F[Prompt Compatibility]
    B --> G[Capacity & Regional Availability]
    B --> H[Retirement Runway]
    C --> I[Fill scorecard]
    D --> I
    E --> I
    F --> I
    G --> I
    H --> I
    I --> J{Decision}
    J -->|All Green| K[Proceed]
    J -->|Any Yellow| L[Extended testing]
    J -->|Any Red| M[Evaluate alternatives]
```

---

## The Six Dimensions

### 1. Quality Drift

**What it measures**

Whether the target model maintains acceptable output quality for your specific workload, including domain terminology, formatting, tool use, and instruction-following behavior.

**How to evaluate it**

- Run a representative **golden dataset** through both the current and target models.
- Use **LLM-as-Judge** scoring rather than similarity-only metrics.
- Review failures by scenario: RAG, tool calling, translation, classification, structured output, and policy-sensitive prompts.
- Include examples from your highest-risk workflows, not just generic prompts.
- Encode business rules, tone and policies as a **[rubric evaluator](rubric-evaluation.md)** so "acceptable quality" is explicit and repeatable.

See **[Evaluation Guide](evaluation-guide.md)** and **[Tracking Evaluation Metrics Across Model Migrations](cloud-eval-tracking-across-models.md)**.

**Risk indicators**

| Indicator | Why it matters |
|----------|----------------|
| Regressions on domain-specific prompts | General benchmark gains may hide failures in specialized tasks such as medical terminology or legal reasoning |
| More hallucinations or weaker grounding | Especially risky for RAG, compliance, and factual workflows |
| Schema adherence drops | Breaks downstream automation even if the text looks acceptable |
| Tone or policy behavior changes | Can create customer-facing inconsistency |

**Suggested action if risk is high**

- Do not proceed based on benchmark claims alone.
- Expand the golden dataset with failure-heavy cases.
- Try a different target model or model tier.
- Add prompt adjustments and rerun evaluations before committing to code changes.

> **💡 Tip:** If a smaller newer model performs as well as or better than your current model on your golden dataset, it may be a better migration target than the obvious one.

### 2. Latency Impact

**What it measures**

How much the target model changes user-perceived response time and end-to-end system latency.

**How to evaluate it**

- Load test with representative prompts, context sizes, and output lengths.
- Measure **P50, P95, and P99** latency for both models.
- Test realistic concurrency, not just single-request timing.
- Separate interactive requests from background or batch workflows.

**Expected pattern**

| Model type | Typical expectation |
|-----------|---------------------|
| Non-reasoning models (GPT-4o, GPT-4.1) | Baseline |
| Reasoning models (GPT-5.x, GPT-6.x) with `reasoning_effort: none` (where supported) | Closest to the baseline; OpenAI suggests starting GPT-4.x workloads on gpt-6-luna with `none` ([migrating to GPT-6 Luna](https://help.openai.com/en/articles/20001600-migrating-from-gpt-4x-to-gpt-6-luna)) |
| Reasoning models at `medium` or higher | Can be much slower, because they generate reasoning tokens before the final answer; latency grows with effort |
| Models that reject `none` (gpt-6-astra, gpt-6.1-sol, gpt-6.2-*) | Always reason; measure at the lowest supported effort ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)) |

> **💡 Tip:** Measure latency per `reasoning_effort` level. "Treat reasoning_effort as a tuning knob rather than the first thing you reach for when quality drops" ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).

**Risk indicators**

| Workload type | Latency risk |
|--------------|--------------|
| Real-time / interactive chat | **High** |
| Human-in-the-loop async workflows | **Medium** |
| Offline batch processing | **Low** |

Additional concerns:

- Timeouts begin appearing at peak load.
- Streaming starts later even if total quality improves.
- Tool-calling workflows become slower because model time is compounded across steps.

**Suggested action if risk is high**

- Test a lower-latency target model or smaller tier.
- Reduce prompt/context size where possible.
- Use reasoning selectively rather than globally.
- Keep interactive and batch workloads on different model profiles.

> **📝 Note:** A model that is feasible for overnight document processing may be infeasible for a live customer chatbot.

### 3. Cost Delta

**What it measures**

How the migration changes operating cost for your actual traffic profile.

**How to evaluate it**

- Compare **input** and **output** token pricing separately.
- Estimate cost using your real prompt lengths, context size, and response size.
- Measure total cost per transaction or workflow, not just per request.
- Include evaluation cost, retry cost, and tool-call amplification where relevant.

Use the official **[Azure OpenAI pricing page](https://azure.microsoft.com/pricing/details/cognitive-services/openai-service/)** for current pricing.

**Risk indicators**

| Indicator | Why it matters |
|----------|----------------|
| Output-heavy workloads | Output tokens can dominate total cost |
| Reasoning models with internal reasoning tokens | Final answers may look short while total billed output is higher |
| Multi-turn workloads moving to GPT-5.6 or GPT-6 | `reasoning.context` defaults to `all_turns`: "expect higher token consumption on multi-turn conversations even when your code doesn't change" ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)) |
| Models launched on or after 2026-09-01 | A deployment pricing policy applies Standard premiums only to these models ([September 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-september-2026)) |
| Long-context RAG prompts | Even small per-token changes compound quickly |
| Multi-step agent flows | Small per-call increases multiply across tool loops |

**Suggested action if risk is high**

- Model the cost using real production traffic samples.
- Consider a **tier-down strategy** where a newer smaller model replaces an older larger one.
- Reserve higher-cost reasoning models for high-value scenarios only.
- Evaluate [model router](model-router.md) (Cost or Balanced mode) for mixed workloads, or Agent Optimizer's cost optimization (preview) for Foundry agents ([Agent Optimizer](agent-optimizer.md)).
- Set budget guardrails before rollout. Foundry cost controls (preview) block requests with HTTP 429 and `x-ms-budget-cause: budget_exceeded` ([cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls)).

> **💡 Tip:** A manual migration is a good time to test whether a newer mini or nano model can replace an older larger model without unacceptable quality loss.

### 4. Prompt Compatibility

**What it measures**

How much prompt, parameter, and application logic rewrite is required to make the new model behave correctly.

**How to evaluate it**

- Review differences in roles, parameters, structured output behavior, and reasoning support.
- Test your most important system/developer prompts directly.
- Validate schema-following, tool selection, and stop-condition behavior.
- Inventory any logic that assumes `temperature`, `top_p`, `max_tokens`, or the `system` role.
- Check whether you call **tools on Chat Completions**: gpt-6-astra, gpt-6.1-sol and gpt-6.2-* fail on any such request and need the Responses API ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).

See **[Key API Changes by Model Family](api-changes-by-model.md)** and **[Responses API Migration](responses-api-migration.md)**.

**Risk indicators**

| Compatibility level | Typical scenario |
|--------------------|------------------|
| **Low** | Same API and minor parameter updates, such as GPT-5.x → GPT-5.6 without tools, or GPT-4o → gpt-6-luna with `reasoning_effort: none` |
| **Medium** | Role and parameter adaptation needed, such as `developer` role, `max_completion_tokens` and unsupported sampling parameter removal |
| **High** | API or prompt redesign needed, such as moving tool calls to the Responses API for gpt-6-astra / 6.1-sol / 6.2, removing explicit chain-of-thought instructions, or reworking prompt scaffolding for reasoning models |

**Suggested action if risk is high**

- Budget prompt refactoring as real engineering work.
- Test prompt variants before changing application code. For Foundry agents, [Agent Optimizer](agent-optimizer.md) generates and scores candidate instructions against your evaluators.
- Remove brittle prompt instructions that depend on legacy model quirks.
- Roll out by scenario rather than switching every workload at once.

> **⚠️ Important:** “API compatible” does not mean “behaviorally compatible.” Prompt semantics often matter more than client syntax.

### 5. Capacity & Regional Availability

**What it measures**

Whether the target model can be deployed in the regions, deployment types, and capacity envelope your application requires.

**How to evaluate it**

- Check the Microsoft Foundry portal or the [models page](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure) for your subscription and regions.
- Verify the required deployment type: **Global Standard**, **Data Zone Standard**, **Regional Standard**, **Provisioned**, **Batch** or **Priority Processing**. For example, gpt-5.6 "isn't offered for Batch or Regional Standard deployments" ([retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)).
- Confirm quota and expected throughput, not just model visibility.
- Identify fallback regions and measure the latency effect of cross-region routing.

**Risk indicators**

| Indicator | Why it matters |
|----------|----------------|
| Target model unavailable in required region | Can block migration entirely |
| Only available in a deployment type you do not use | May force architecture or cost changes |
| Quota too low for side-by-side testing | Delays validation and rollout |
| DR / backup region lacks the model | Creates resilience gaps |

**Suggested action if risk is high**

- Evaluate an alternative region and quantify the latency tradeoff.
- Request quota early if provisioned capacity is required.
- Use a different target model if regional constraints are strict.
- Confirm primary and secondary region plans before rollout approval.

> **📝 Note:** A model can be technically “available” but still infeasible if your required region, quota, or deployment type is not.

### 6. Retirement Runway

**What it measures**

How much useful life remains in the **target** model before you have to migrate again.

**How to evaluate it**

- Check the target model on the **[Retirement Timeline](retirement-timeline.md)**.
- Prefer models with at least **12 months** of remaining life when possible. Standard GA models get 18 months from launch ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)), but some have less: gpt-6.1-terra retires 2027-10-26, 12 months after launch.
- If the target has no date in the schedule yet (gpt-6.2-astra and gpt-6.2-sol as of December 2026), record the runway as "not documented" and re-check monthly.
- Treat anything under **6 months (180 days)** as a major warning sign.
- Factor in procurement, testing, rollout, and compliance timelines.

**Risk indicators**

| Remaining runway | Assessment |
|------------------|------------|
| 12+ months | Preferred |
| 6-12 months | Caution |
| Under 6 months | High risk |

**Suggested action if risk is high**

- Avoid migrating to a target that will force another near-term migration.
- Reassess whether a newer model family gives you more runway.
- Consider [model router](model-router.md): the router version has its own retirement date, but new models join version 2025-11-18 without a version change.
- Prefer a model with a longer overlap window, even if it requires slightly more prompt work.

> **💡 Tip:** A migration that solves this quarter's retirement deadline but creates another deadline six months later is usually not the best path.

---

## Assessment Scorecard Template

Use this table to record your findings.

| Dimension | Rating | Notes |
|-----------|--------|-------|
| Quality Drift | Green / Yellow / Red | |
| Latency Impact | Green / Yellow / Red | |
| Cost Delta | Green / Yellow / Red | |
| Prompt Compatibility | Green / Yellow / Red | |
| Capacity & Regional Availability | Green / Yellow / Red | |
| Retirement Runway | Green / Yellow / Red | |

### Rating Guidance

| Rating | Meaning | Recommended interpretation |
|--------|---------|----------------------------|
| **Green** | Feasible with normal migration work | Proceed |
| **Yellow** | Feasible, but requires mitigation or extra testing | Proceed with caution |
| **Red** | Significant blocker or high uncertainty | Evaluate alternatives |

> **💡 Tip:** Capture evidence in the notes column: eval results, latency percentiles, pricing assumptions, region constraints, and retirement dates.

---

## Decision Matrix

Use the completed scorecard to choose the next action.

| Scorecard result | Recommendation |
|------------------|----------------|
| All Green | Proceed with standard testing and rollout planning |
| Any Yellow, no Red | Proceed, but run extended testing and explicitly address Yellow items |
| Any Red | Evaluate alternative target models before proceeding |
| 2+ Red | Strongly consider a different migration path |

A simple way to operationalize this is:

- **Green path:** Standard validation, rollout plan, and production change management.
- **Yellow path:** Add targeted mitigations, such as prompt tuning, canary rollout, or region planning.
- **Red path:** Return to **[Migration Paths](migration-paths.md)** and reassess the target model.

---

## Worked Example — Contoso Customer Chatbot

**Scenario:** Contoso is upgrading a customer-facing chatbot from **GPT-4o** (retiring 2027-01-14 or 2027-04-14, depending on version) to **gpt-6.2-sol**. The chatbot answers policy questions, summarizes support cases, and calls tools on Chat Completions to retrieve account information. The findings below are illustrative.

| Dimension | Example finding | Rating | Suggested action |
|-----------|-----------------|--------|------------------|
| Quality Drift | gpt-6.2-sol improves difficult reasoning prompts, but two policy-answer prompts become less grounded | Yellow | Expand the RAG eval set, add a policy rubric and tune grounding prompts before rollout |
| Latency Impact | gpt-6.2-sol rejects `reasoning_effort: none`; P95 at `low` is materially slower during interactive chat | Red | Test gpt-6-luna with `none` for interactive turns; keep gpt-6.2-sol for escalations |
| Cost Delta | Cost per conversation rises because reasoning adds output tokens | Yellow | Compare against gpt-6-luna and model router (Balanced) on the same dataset |
| Prompt Compatibility | Tool calls fail on Chat Completions with gpt-6.2; `system` role and sampling parameters need refactoring | Red | Move tool calls to the Responses API (or use `call_model()`), then retest |
| Capacity & Regional Availability | Primary and DR regions both offer Global Standard and Data Zone Standard | Green | Confirm quota for side-by-side testing |
| Retirement Runway | gpt-6.2-sol has no retirement date in the schedule yet | Yellow | Record as "not documented"; gpt-6-luna retires 2028-03-11 |

**Assessment outcome:** Because Contoso has **2 Red** dimensions, gpt-6.2-sol is not yet the best default target for this chatbot. A better path may be:

1. Test **gpt-6-luna** with `reasoning_effort: none` as the primary interactive model (it still supports tools on Chat Completions with `none`).
2. Reserve **gpt-6.2-sol** for complex escalations, after moving its tool calls to the Responses API.
3. Evaluate **model router** against both on the same golden dataset.
4. Re-run the scorecard after prompt updates.

This is exactly why a feasibility assessment matters: the “best” model on paper is not always the best fit for the workload.

---

## Next Steps

After completing the feasibility assessment:

1. Use **[Migration Paths](migration-paths.md)** to confirm the best target model.
2. Use **[Evaluation Guide](evaluation-guide.md)** to build and run your validation suite.
3. Use **[Migration Execution Guide](migration-execution-guide.md)** to plan the phased rollout.
4. Use **[Key API Changes by Model Family](api-changes-by-model.md)** to implement required code and prompt updates.

> **📝 Note:** Revisit this scorecard whenever the target model, region plan, deployment type, or workload shape changes. Feasibility is not a one-time decision.