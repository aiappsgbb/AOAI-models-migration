---
name: aoai-migration-plan
description: >
  Generate a phased execution plan for any Azure OpenAI / Microsoft Foundry model
  upgrade (GPT-4o, GPT-4.1, GPT-5.x, o-series to GPT-5.6 / GPT-6.x, or a pinned
  model to model router): assessment, testing, pilot, rollout, validation and
  cleanup with checklists, gates, risk registers and rollback, plus the
  Responses API step, quota and capacity, design-time router pools, rubric
  evaluation, Agent Optimizer and budget guardrails.
  USE FOR: migration plan, upgrade plan, rollout plan, migration timeline,
  migration checklist, phased migration, canary, rollback strategy, migration
  risk, cutover plan, go/no-go gate, GPT-6 upgrade plan, model router rollout,
  Responses API migration plan, quota plan, approved model pool.
  DO NOT USE FOR: retirement dates or choosing a target model (use aoai-model-lifecycle
  and aoai-model-migration), code-level API changes (use aoai-model-migration),
  evaluation setup, judge or rubric design (use aoai-migration-evaluation).
---

# Azure OpenAI Upgrade Execution Plan Skill

> Last verified: December 2026

> **⚠️ Important:** Verify every date against the official **[retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)** before finalizing a timeline; repo summary in [`docs/retirement-timeline.md`](../../../docs/retirement-timeline.md). Retirement dates "aren't extendable".

## Purpose

Turn a chosen upgrade (source → target model, or → model router) into an operational plan: scope, owners, phases, gates, risks, rollback and cleanup. Use it once the target is known; scope is any model upgrade, not only GPT-4o.

## When to Use

- Project plan or rollout checklist for a model upgrade or a move to model router
- Translating a retirement date into a dated plan with go/no-go gates
- Planning the Chat Completions → Responses API change that GPT-6.x tool calling requires
- Stakeholder-ready plan with rollback criteria and owners

## Decision Logic

### Planning mode (time to the source retirement date)

| Time left | Mode | Plan shape |
|---|---|---|
| **Date passed** (o-series 2026-11-19, codex-mini 2026-11-17, `*-chat` 2026-06-29) | **Emergency** | Accelerated plan now; deployments may already return `410 Gone` (whether the o-series retirement took effect isn't documented). Rollback = previous working deployment, not the retired model. |
| **< 30 days** | **Accelerated** | Compress phases, run assessment and testing in parallel; skip the pilot only if rollback is proven. |
| **30–90 days** | **Standard** | All six phases, abbreviated; one pilot window. |
| **> 90 days** | **Full** | All six phases with buffers, several evaluation rounds, time for prompt re-tuning. |

Reference dates (December 2026): gpt-4o 2024-05-13 → 2027-01-14 (accelerated/standard); gpt-chat-latest 2026-08-06 → 2027-01-12; gpt-5 / gpt-5-nano → 2027-02-09; Microsoft-Decision-1 judge → 2027-02-04; other gpt-4o versions, gpt-4o-mini, gpt-4.1 family → 2027-04-14. gpt-6.2 has no documented retirement date yet.

### Plan add-ons (include when they apply)

| Condition | Add to the plan |
|---|---|
| Target is gpt-6-astra, gpt-6.1-sol or gpt-6.2-*, and the app uses function tools | **Responses API migration** workstream (tools fail on Chat Completions) |
| Target is gpt-6-sol / gpt-6-luna / gpt-6.1-terra with tools on Chat Completions | Either pin `reasoning_effort: "none"` or plan the Responses migration |
| Target is model router or Auto | **Design-time approved pool:** a fixed subset (≥ 2 models) and mode, the same config in dev, eval and prod from one template, Azure Policy approved-models policy (checked at deploy/update, not per request), Auto limited or off; router-vs-fixed evaluation, `response.model` logging, re-evaluation whenever the subset, mode or version changes |
| Several use cases or teams share the target model | **Quota workstream:** one aggregated TPM/PTU forecast per subscription and target model, requested before the switch; shared deployment behind a gateway with per-consumer token limits and token metrics for chargeback |
| App built on an agent framework (Agent Framework, other SDKs) | Client-type switch (Chat Completions → Responses client) tested separately from the model switch; conversation-state plan (local history vs `previous_response_id` / conversations); cut over at conversation boundaries |
| Agent or prompt-heavy app | Rubric evaluators + Agent Optimizer / Prompt Optimizer re-tuning in Testing |
| Provisioned (PTU), Batch, Regional Standard source | Manual migration (no auto-upgrade); check footnote ⁴ replacements (gpt-5.6 not offered for Batch/Regional Standard) |
| App calls the model through an AI gateway (APIM, AI Gateway) | Gateway workstream: expose `/openai/v1/responses` (with `call_model()` auto-routing, GPT-6.x tool calls go there and fail with 404 if only chat/completions is exposed); set `AZURE_OPENAI_BASE_URL` to the gateway's v1 URL; validate encrypted reasoning replay across backends |
| Target is gpt-5.1 (auto-upgrade of gpt-4o 2024-05-13, or the Regional Standard suggestion) | **Runway trap:** gpt-5.1 retires 2027-07-13; plan the second migration now or pick a longer-runway target |
| Provisioned (PTU) target | Confirm the target has a Provisioned option in your region (gpt-6-luna: sources disagree); re-size PTU from measured output tokens (reasoning tokens are billed as output) and normalized-token sizing for GPT-6+ |
| Fine-tuned source | Re-fine-tune on the new base before the deployment retirement date |
| Embeddings | Full re-embedding project; no in-place upgrade |

## What to Produce

A plan document with: source, target, retirement date, planning mode, owners; the six phases with tasks, dates, owners, dependencies and gates; risk register; cost impact table (no prices); rollback strategy; decision summary with next milestone and blockers.

```markdown
# Model Upgrade Plan — <workload>

## Summary
- Workload / environments:
- Source model (version, deployment type, update policy):
- Target (model or model router + mode/subset):
- Source retirement date (schedule link):
- Planning mode:
- API change needed (Chat Completions → Responses): yes/no
- Executive owner / technical owner / change window:

## Phase 1: Assessment
...
```

Microsoft's [model migration](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration) phases map to this template: Discover + Assess → Phase 1, Adapt + Validate → Phase 2, Roll out → Phases 3–5, Retire → Phase 6.

## Six-Phase Plan Template

### Phase 1: Assessment

**Goal:** confirm scope, target, capacity and code impact.

- [ ] Confirm the retirement date, lifecycle stage and listed replacement on the schedule
- [ ] Inventory deployments using the source (model, version, SKU, `versionUpgradeOption`, region), including judge deployments
- [ ] Map every app, environment, workflow and region using them
- [ ] Choose the target with `aoai-model-migration` (or model router, with mode and subset)
- [ ] Confirm regional / deployment-type availability of the **target** (APAC DZ, Provisioned, Batch)
- [ ] **Quota:** Standard quota is per subscription, region (or pool), model and deployment type, so the target needs its own (PTU quota is model-independent; capacity isn't guaranteed). Forecast TPM (or PTU) for every use case on the target, using tokens per request measured on the new model, and submit one aggregated request now (Foundry portal Manage → Quota, or the legacy form). Size for side-by-side running (A/B, canary, each rollout step). Priority processing uses Standard quota; PTU quota isn't capacity
- [ ] Identify code changes: v1 `OpenAI` client + Entra scope, parameters, `reasoning_effort`, tools → Responses API, retired SDKs (`azure-ai-inference`, Assistants API, stored completions)
- [ ] Estimate token impact (reasoning tokens, `reasoning.context: all_turns` on GPT-5.6/6) and plan budget guardrails
- [ ] Name owners, approvers and change windows; pick the planning mode

**Gate — Go/No-Go:** target, capacity and code scope agreed.

### Phase 2: Testing (Adapt + Validate)

**Goal:** prove the target meets quality, compatibility and performance in non-production.

- [ ] Deploy the candidate (and/or a model router deployment or subset) in test
- [ ] Apply code changes; if required, **migrate tool calls to the Responses API** and re-test tool flows end to end
- [ ] Baseline the current model on the golden dataset with built-in metrics and **rubric evaluators**, using a **fixed judge** (repo default `gpt-6-luna`; a listed model such as `gpt-5.4-mini` for quality rubrics)
- [ ] Evaluate the candidate as-is with the same dataset, rubric version and judge
- [ ] If it regresses: re-tune with **Prompt Optimizer** or **Agent Optimizer** (read-only tools), then re-validate the chosen candidate on a **held-out** slice
- [ ] Router option: compare router vs single-model baseline (quality, cost, P50/P95 latency, policy); log `response.model`
- [ ] Multi-turn evaluation for conversational/agent flows; check `status: incomplete` rate
- [ ] Load and latency tests; monitoring, Insights and dashboards ready for pilot. Measure after cache warm-up and record `cached_tokens` (and `cache_write_tokens` on GPT-5.6+): the prompt cache starts cold on the new model
- [ ] Gateway path: tool calls reach `/responses` through the gateway (no 404)
- [ ] Record known deviations and follow-ups

**Gate — Quality and Performance:** acceptance criteria met on the held-out set (mandatory rubric dimensions 100%), no unresolved high-severity issue.

> **💡 Tip:** Use `aoai-migration-evaluation` for judge choice, rubric design, Decision-1 trade-offs and the optimizer loop.

### Phase 3: Pilot

**Goal:** validate on a small slice of real traffic.

- [ ] Route **5–10%** of production traffic to the target
- [ ] Monitor errors (incl. `410 Gone`, budget `429` with `x-ms-budget-cause: budget_exceeded`), latency, tokens per request, safety signals, feedback
- [ ] Run **Insights** on the new version's traces; turn findings into regression rows (human annotation, task-level rubric)
- [ ] Keep the source deployment fully available
- [ ] Run at least **7 days** unless accelerated
- [ ] Pilot review with go/no-go stakeholders

**Gate — Pilot Stability:** metrics within tolerance, no open high-severity issues.

> **⚠️ Important:** Skipping the pilot is a risk decision, not a default.

### Phase 4: Migration

**Goal:** shift all traffic while keeping rollback.

- [ ] 25% → 50% → 75% → 100%, holding **24–48 hours** at each step
- [ ] Keep the source deployment active until validation completes (and before its retirement date)
- [ ] Router: confirm the mode/subset in production matches what was evaluated
- [ ] Quota: re-balance TPM between old and new deployments at each step (changes take up to 15 minutes); watch 429s and `x-ratelimit-remaining-*`; PTU: don't release the source capacity before the target serves
- [ ] Reconfirm incident contacts at each step; pause on any rollback trigger

**Gate — Controlled Cutover:** each increment stable before the next.

### Phase 5: Validation

**Goal:** confirm completion and acceptance.

- [ ] All traffic on the target; no hidden references to the source
- [ ] Full evaluation suite (golden + rubric) after cutover, same judge
- [ ] Error rate, latency, safety and token usage within range; actual vs projected cost reviewed
- [ ] Set `versionUpgradeOption` deliberately on the new deployment; record its retirement date (or "not documented")
- [ ] Sign-off from engineering, operations and business owners

**Gate — Sign-Off.**

### Phase 6: Cleanup (Retire)

- [ ] Decommission the source after the rollback window; free and re-allocate its quota
- [ ] Update IaC, env vars (`*_DEPLOYMENT`), inventory, runbooks, dashboards
- [ ] Keep the eval definition and add the new model's run as the next baseline; schedule continuous evaluation (router: recurring)
- [ ] Archive evidence; close the change record; retrospective

## Timeline Guidance

| Phase | Accelerated (< 30 days) | Standard (30–90) | Full (> 90) |
|---|---|---|---|
| Assessment | 1–3 days | 3–7 days | 1–2 weeks |
| Testing (incl. Responses migration, optimizer) | 3–7 days | 1–2 weeks | 2–4 weeks |
| Pilot | 0–3 days or skipped | 1 week | 1–2 weeks |
| Migration | 2–5 days | 1–2 weeks | 2–3 weeks |
| Validation | 1–3 days | 3–5 days | 1 week |
| Cleanup | 1–2 days | 2–5 days | 1 week |

Planning ranges, not guarantees. Add time when the Responses API migration or re-fine-tuning is in scope.

## Risk Register Template

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Quality regression on business rules | Medium | High | Rubric gates, held-out validation, pilot, rollback triggers |
| Tool calls fail after switching to GPT-6.x on Chat Completions | High if tools used | High | Responses API migration in Phase 2, or `none` where supported; `call_model()` auto-routing |
| Token / cost increase (reasoning tokens, `all_turns` context, longer optimized prompts) | Medium | Medium | Re-baseline tokens; cost controls (alert, then block); reconcile with Cost Management |
| Router behavior drift (pool changes under same version) | Medium | Medium | Subset, `response.model` logging, recurring evaluation |
| Capacity / regional or deployment-type gaps (Batch, Regional Standard, PTU) | Medium | High | Validate in Phase 1; footnote ⁴ alternatives; GPT-6.x Batch availability is not documented |
| Gateway exposes only chat/completions | Medium if a gateway is used | High | Expose `/responses`; test tool flows through the gateway in Phase 2 |
| Short runway target (gpt-5.1 retires 2027-07-13) | High for gpt-4o auto-upgrades | Medium | Longer-runway target, or plan both migrations |
| Conversation switches model mid-flight (canary/rollback) loses reasoning context | Medium | Medium | Sticky routing per conversation; cross-model `previous_response_id` / encrypted reasoning reuse isn't documented, so test it |
| Judge retires or changes mid-project | Low | Medium | Judge with a long runway; re-score baseline on change |
| Optimizer run touches production via tools | Low | High | Read-only or isolated tools |
| Preview feature changes (Auto, rubrics, Decision judge) | Medium | Medium | Not the only gate; fallback path documented |

## Cost Impact Template

No prices in the plan; link the [pricing page](https://azure.microsoft.com/pricing/details/cognitive-services/openai-service/) or a FinOps estimate.

| Category | Current | Projected | Variance | Notes |
|---|---|---|---|---|
| Model tokens (incl. reasoning) | TBD | TBD | TBD | Re-baseline after Phase 2 |
| Router routing fee (if router) | TBD | TBD | TBD | Per 1M input tokens; PTU-served pays only the fee |
| Evaluation and optimizer runs | TBD | TBD | TBD | Judge and optimization model usage |
| Supporting infra and operations | TBD | TBD | TBD | Gateways, monitoring, on-call |
| **Total** | TBD | TBD | TBD | Validate after pilot and cutover |

## Rollback Strategy

**Triggers:** error rate or latency beyond tolerance; quality or rubric regression; safety/policy violations; Sev 1/2 incident attributed to the change; stakeholder rejection.

**Conversations in flight:** keep each conversation on one model during canary and rollback; switching models mid-conversation can drop reasoning items (OpenAI GPT-6.2 guide), and cross-model reuse isn't documented.

**Procedure:** stop progression → route traffic back to the source (or previous working deployment if the source is retired) → verify health → freeze changes → capture logs, prompts, `response.model`, traffic split → update the incident/change record → decide retry, remediate or retarget.

**Verify:** traffic back on source, errors and latency at baseline, impact stabilized, owner and next decision point assigned.

> **⚠️ Important:** Rollback is only possible before the source retirement date. Plan cutover with enough margin, and never rely on auto-upgrade as the rollback path.

## Plan Generation Guidance

- Phased checklists over narrative; named owners when provided; explicit assumptions when traffic, region or deadline are missing.
- Fictitious names only (Contoso, Fabrikam); no benchmark numbers or prices unless the user supplies them.
- Mark preview features and documented conflicts as such in the plan.

## Must Not

- Pick a target without checking its retirement status and runway (gpt-6.1-terra retires 2027-10-26, before gpt-6.1-sol).
- Plan a GPT-6.x tool-calling upgrade without the Responses API step.
- Plan a cutover without quota on the target model, or call Priority processing separate capacity (it uses Standard quota).
- Put a full-pool model router in production where the organization requires approved models only.
- Treat testing, the held-out re-validation or rollback readiness as optional.
- Decommission the source before validation and rollback window close.
- Publish prices, invented dates or unverified GA claims.
- Use real customer names.

## Cross-References

- **`aoai-model-lifecycle`**: dates, policies, inventory, notifications, budget guardrails
- **`aoai-model-migration`**: target choice, client, parameters, Responses API, model router
- **`aoai-migration-evaluation`**: judge, rubric, Decision-1, multi-turn, Insights, Agent Optimizer, router evaluation

## Repository Resources

- [`docs/migration-execution-guide.md`](../../../docs/migration-execution-guide.md) · [`docs/migration-feasibility-assessment.md`](../../../docs/migration-feasibility-assessment.md) · [`docs/retirement-timeline.md`](../../../docs/retirement-timeline.md) · [`docs/migration-paths.md`](../../../docs/migration-paths.md)
- [`docs/quota-capacity-planning.md`](../../../docs/quota-capacity-planning.md) · [`docs/responses-api-migration.md`](../../../docs/responses-api-migration.md) · [`docs/model-router.md`](../../../docs/model-router.md) · [`docs/evaluation-guide.md`](../../../docs/evaluation-guide.md) · [`docs/rubric-evaluation.md`](../../../docs/rubric-evaluation.md) · [`docs/agent-optimizer.md`](../../../docs/agent-optimizer.md) · [`docs/llm-upgrade-lifecycle-best-practices.md`](../../../docs/llm-upgrade-lifecycle-best-practices.md)

## References

- [Retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) · [Deprecations and retirements policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements) · [Model migration](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration)
- [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) · [Model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router) · [Model router and Azure Policy](https://learn.microsoft.com/azure/foundry/how-to/model-router-policy) · [Cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls)
- [Manage quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota) · [Quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits) · [Provisioned throughput](https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput) · [Priority processing](https://learn.microsoft.com/azure/foundry/openai/concepts/priority-processing)
- [Azure Service Health alerts](https://learn.microsoft.com/azure/service-health/alerts-activity-log-service-notifications-portal)
