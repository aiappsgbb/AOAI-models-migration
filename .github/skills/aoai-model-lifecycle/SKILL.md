---
name: aoai-model-lifecycle
description: >
  Plan and govern the Azure OpenAI / Foundry model lifecycle: retirement dates
  (GPT-4o, GPT-4.1, GPT-5.x, GPT-6.x, o-series, chat, embeddings, realtime,
  model router, Decision-1), the 18-month policy, update policies and
  auto-upgrade, inventory, notifications, model router governance, quota and
  capacity planning, FinOps budget controls, upgrade cadence.
  USE FOR: retirement date, model lifecycle, deprecation, deprecated vs retired,
  410 Gone, lifecycleStatus, deployment inventory, update policy,
  versionUpgradeOption, auto-upgrade, o-series retirement, gpt-6.2 retirement,
  fine-tuned or embedding retirement, model-router version, Auto, Service Health,
  cost controls, budget 429, model governance, quota, TPM forecast, quota
  increase, PTU capacity.
  DO NOT USE FOR: code-level API changes or Responses migration (use
  aoai-model-migration), evaluation, rubric or judge setup (use
  aoai-migration-evaluation), phased rollout plans (use aoai-migration-plan).
---

# Azure OpenAI Model Lifecycle Skill

> Last verified: December 2026

> **⚠️ Important:** The authoritative sources are the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) (2026-11-18, footer 2026-11-24), the [deprecations and retirements policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements) (2026-07-24) and the [retired models list](https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models) (2026-07-27). The tables below mirror [`docs/retirement-timeline.md`](../../../docs/retirement-timeline.md); re-check the schedule before any plan. Dates are `YYYY-MM-DD`, public cloud.

## Purpose

Help teams know what retires when, keep an inventory, pick update policies, get notified, and plan upgrades on a cadence instead of under deadline pressure. Covers any model family, plus model router and cost guardrails.

## When to Use

- Checking a retirement date, replacement or lifecycle stage
- Interpreting `Deprecated`, `Legacy`, `410 Gone` or the Models API `lifecycleStatus`
- Choosing `versionUpgradeOption`, handling Provisioned deployments
- Building a deployment inventory and Service Health alerts
- Deciding whether model router (or Auto) reduces upgrade churn
- Putting budget guardrails around an upgrade

## Retirement Dates

### GPT-4o and GPT-4.1

| Model | Version | Lifecycle | Retirement | Replacement |
|---|---|---|---|---|
| `gpt-4o` | 2024-05-13 | Deprecated | **2027-01-14** | `gpt-5.1` (2025-11-13) |
| `gpt-4o` | 2024-08-06 | Deprecated | 2027-04-14 ³ | `gpt-5.1` |
| `gpt-4o` | 2024-11-20 | Legacy | 2027-04-14 ³ | `gpt-5.1` |
| `gpt-4o-mini` | 2024-07-18 | Deprecated | 2027-04-14 ³ | — (none listed) |
| `gpt-4.1` | 2025-04-14 | Deprecated | **2027-04-14** | — (none listed) |
| `gpt-4.1-mini` | 2025-04-14 | Deprecated | 2027-04-14 ³ | — (none listed) |
| `gpt-4.1-nano` | 2025-04-14 | Deprecated | 2027-04-14 | — (none listed) |

- gpt-4o 2024-05-13: auto-upgrade to gpt-5.1 on Global Standard and Data Zone Standard; "Provisioned deployments aren't automatically upgraded"; "the shared retirement date doesn't imply automatic upgrades for Global Batch offers"; Regional Standard already retired 2026-03-31.
- gpt-4o 2024-08-06 / 2024-11-20: gpt-5.1 is the replacement "and, where supported, the target for automatic upgrades"; per-deployment-type auto-upgrade isn't listed.
- ⚠️ **gpt-5.1 runway trap:** gpt-5.1 retires **2027-07-13**, so the 2027-01-14 auto-upgrade forces a second migration about 6 months later (about 3 months for versions moved at 2027-04-14; the Regional Standard suggestion in footnote ⁴ is gpt-5.1 too). In plans and inventories, flag gpt-5.1 targets and prefer a longer runway (for example gpt-6-luna / gpt-6-sol, 2028-03-11).
- ³ Footnote 3: 2027-04-14 "applies to all active customer-facing base-model inference offers" of those versions; gpt-4.1 and gpt-4.1-nano carry no footnote.
- Earlier docs said **2026-10-14** for GPT-4.1; the schedule now says 2027-04-14. No official page explains the change.
- `o1-mini` (2024-09-12) is still listed as available on the models page but is in neither the schedule nor the retired list: lifecycle **not documented**.

### GPT-5.x

| Model | Version | Lifecycle | Retirement |
|---|---|---|---|
| `gpt-5`, `gpt-5-nano` | 2025-08-07 | GA | 2027-02-09 |
| `gpt-5-mini` | 2025-08-07 | GA | 2027-07-13 |
| `gpt-5-codex` | 2025-09-15 | GA | 2027-03-17 |
| `gpt-5-pro` | 2025-10-06 | GA | 2027-04-07 |
| `gpt-5.1` | 2025-11-13 | GA | 2027-07-13 |
| `gpt-5.1-codex`, `gpt-5.1-codex-mini` | 2025-11-13 | GA | 2027-05-15 |
| `gpt-5.1-codex-max` | 2025-12-04 | GA | 2027-05-18 |
| `gpt-5.2` | 2025-12-11 | GA | 2027-06-08 |
| `gpt-5.2-codex` | 2026-01-14 | GA | 2027-07-13 |
| `gpt-5.3-codex` | 2026-02-24 | GA | 2027-08-24 |
| `gpt-5.4` | 2026-03-05 | GA | 2027-09-02 |
| `gpt-5.4-pro` | 2026-03-05 | GA | 2027-09-07 |
| `gpt-5.4-mini`, `gpt-5.4-nano` | 2026-03-17 | GA | 2027-09-21 |
| `gpt-5.5` | 2026-04-24 | GA | 2027-10-26 |
| `gpt-5.6-sol`, `gpt-5.6-terra`, `gpt-5.6-luna` | 2026-07-09 | GA | 2028-01-11 |

No replacement is listed for these. gpt-5.6 version conflict: schedule, models page and Responses how-to say 2026-07-09; the reasoning feature table says 2026-06-25.

### GPT-6.x

| Model | Version | Lifecycle | Retirement |
|---|---|---|---|
| `gpt-6-astra` | 2026-09-03 | GA | 2028-01-11 |
| `gpt-6-sol`, `gpt-6-luna` | 2026-09-22 | GA | 2028-03-11 |
| `gpt-6.1-sol` | 2026-09-29 | GA | 2028-03-11 |
| `gpt-6.1-terra` | 2026-10-26 | GA | **2027-10-26** |
| `gpt-6.2-astra`, `gpt-6.2-sol` | 2026-11-17 | GA ([announcement](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/gpt-6-2-astra-and-gpt-6-2-sol-now-generally-available-in-microsoft-foundry/4574122)) | **Not listed in the schedule** |

> **⚠️ Important:** gpt-6.1-terra has a 12-month window and retires before gpt-6.1-sol. Don't assume a newer version number means a longer runway.

### Chat models

| Model | Version(s) | Retired | Replacement |
|---|---|---|---|
| `gpt-5-chat` | 2025-08-07, 2025-10-03 | 2026-06-29 | `gpt-chat-latest` |
| `gpt-5.1-chat` | 2025-11-13 | 2026-06-29 | `gpt-chat-latest` |
| `gpt-5.2-chat` | 2025-12-11, 2026-02-10 | 2026-06-29 | `gpt-chat-latest` |
| `gpt-5.3-chat` | 2026-03-03 | 2026-06-29 | `gpt-chat-latest` |

gpt-5.1-chat conflict: the retired list shows it retired, the reasoning page still lists it; treat it as retired.

`gpt-chat-latest` is **Preview** with short-lived snapshots:

| Snapshot | Lifecycle | Retirement |
|---|---|---|
| 2026-05-05 | Preview | 2026-11-17 (past) |
| 2026-05-28 | Preview | 2026-12-08 (past) |
| 2026-06-24 | Preview | 2026-11-17 (past) |
| 2026-08-06 | Preview | 2027-01-12 |
| 2026-10-07 | Preview | 2027-02-02 |

(2026-06-24 conflict: the September 2026 Foundry update said 2026-09-24; both dates are past.)

### o-series and codex-mini

| Model | Version | Lifecycle (as shown) | Retirement | Replacement |
|---|---|---|---|---|
| `o1`, `o1-pro`, `o3`, `o3-pro`, `o3-deep-research` | various | Deprecated | 2026-11-19 | `gpt-5.6-sol` ⁴ |
| `o3-mini`, `o4-mini` | various (`o4-mini` 2025-04-16) | Deprecated | 2026-11-19 | `gpt-5.6-terra` ⁴ |
| `codex-mini` | 2025-05-16 | Deprecated | 2026-11-17 | — (none listed) |

> **⚠️ Important — retirement not confirmed:** the dates have passed, so don't target these models. Whether the retirement took effect is **not documented**: the schedule still says "Deprecated", the retired list (last updated 2026-07-28) doesn't include them, the reasoning and models pages still list them, and the model router models page says o4-mini "Retires November 19, 2026, and leaves the pool then".

⁴ gpt-5.6 "isn't offered for Batch or Regional Standard deployments"; gpt-5.6-sol has limited Global Provisioned coverage. Suggested starting points ("aren't tested equivalents"): Global/US DZ Batch → `gpt-5.4` / `gpt-5.4-mini`; EU DZ Batch → `gpt-4.1` / `gpt-4.1-mini` (retire 2027-04-14); Regional Standard → `gpt-5.1` (retires 2027-07-13: short runway); Provisioned → check regional availability.

### Embeddings, realtime and audio

| Model | Version | Lifecycle | Retirement | Replacement |
|---|---|---|---|---|
| `text-embedding-3-large` | 1 | GA | 2028-02-09 | — |
| `text-embedding-3-small` | 1 | GA | 2028-02-09 | — |
| `text-embedding-ada-002` | 1, 2 | GA | 2028-02-09 | — |
| `gpt-realtime` | 2025-08-28 | GA | 2027-03-02 | `gpt-realtime-2.1` |
| `gpt-realtime-1.5` | 2026-02-23 | GA | 2027-08-24 | `gpt-realtime-2.1` |
| `gpt-realtime-2` | 2026-05-06 | Preview | 2027-01-20 | `gpt-realtime-2.1` |
| `gpt-realtime-2.1`, `gpt-realtime-2.1-mini` | 2026-07-07 | GA (see note) | 2027-07-31 | — |
| `gpt-realtime-mini` | 2025-10-06 | GA | 2027-04-06 | `gpt-realtime-2.1-mini` |
| `gpt-realtime-mini` | 2025-12-15 | GA | 2027-06-15 | `gpt-realtime-2.1-mini` |
| `gpt-realtime-translate`, `gpt-realtime-whisper` | 2026-05-06 | — | 2027-11-09 | — |
| `gpt-audio` | 2025-08-28 | GA | 2027-03-02 | `gpt-audio-1.5` |
| `gpt-audio-1.5` | 2026-02-23 | GA | 2027-08-24 | — |
| `gpt-audio-mini` | 2025-10-06 | GA | 2027-04-06 | `gpt-audio-1.5` |
| `gpt-audio-mini` | 2025-12-15 | GA | 2027-06-15 | `gpt-audio-1.5` |

Note: the July–August and September 2026 Foundry updates call gpt-realtime-2.1 Preview; the later schedule says GA. `text-embedding-3-large` is still the latest embedding model, and "You can't upgrade between embedding models": switching means re-embedding the corpus.

### Model router and Microsoft-Decision

| Model | Version | Lifecycle | Retirement |
|---|---|---|---|
| `model-router` | 2025-05-19 | Preview | 2027-01-27 |
| `model-router` | 2025-08-07 | Preview | 2027-01-27 |
| `model-router` | 2025-11-18 | GA | 2027-05-20 |
| `Microsoft-Decision-1` | 1 | Preview | 2027-02-04 |

The router date retires the **version**: "Model router itself isn't retiring"; new models join 2025-11-18 without a version change. Microsoft-Decision-1.1 isn't in the schedule.

### Fine-tuned deployments

| Base model | Training retirement | Deployment retirement |
|---|---|---|
| `gpt-4.1`, `gpt-4.1-mini` (2025-04-14) | No earlier than 2027-04-14¹ | 2027-10-14 |
| `gpt-4.1-nano` (2025-04-14) | No earlier than 2027-04-14¹ | 2028-04-13 |
| `gpt-4o` (2024-08-06), `gpt-4o-mini` (2024-07-18) | No earlier than 2027-04-01¹ | 2027-10-01 |
| `o4-mini` (2025-04-16) | **Conflict:** schedule 2027-05-19, policy 2027-04-16 | **Conflict:** schedule 2027-11-19, policy 2027-10-16 |

¹ The schedule's dates are "for existing customers only. Otherwise, training retirement occurs at base model retirement." The o4-mini row in the schedule carries the same footnote.

Plan for the earlier o4-mini dates until the pages agree. Re-fine-tuning on a new base needs data prep, training and evaluation time.

## Lifecycle Policy

From the [policy page](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements); Ignite 2026 announced no change.

| Topic | Policy |
|---|---|
| Stages | Preview → GA → Legacy (optional) → Deprecated → Retired. Retired: "All inference requests return 410 Gone." |
| Deprecated | Existing customers only, per subscription; "A new subscription under the same tenant doesn't inherit access." |
| Standard GA lifecycle (OpenAI) | **18 months**: Deprecated at 12, Retired at 18. |
| Replacement | Declared ~90–120 days before retirement; available on Global Standard ~90 days before, provisioned regions ~30 days before. |
| Other providers | Anthropic, DeepSeek, Fireworks, Mistral GA: 12 months; SpaceXAI Grok from 4.7: at least 6 months. |
| Notices | ≥ 60 days (GA), ≥ 30 days (preview), by email and Azure Service Health ("Azure OpenAI Service"). |
| Extensions | "No. Retirement dates aren't extendable." |
| Preview models | Force-upgraded; "There's no option to remain on a retiring preview model". |
| Models API | `lifecycleStatus: "Deprecating"` = Deprecated; `"Deprecated"` = **Retired** (no longer serves inference). |

## Update Policies and Auto-Upgrade

| Policy (`versionUpgradeOption`) | Behavior | Use for |
|---|---|---|
| `OnceNewDefaultVersionAvailable` | Upgrades when a new default ships | Dev / test / staging: see the next default early |
| `OnceCurrentVersionExpired` | Upgrades at retirement | Production tolerant of a model change; safety net only |
| `NoAutoUpgrade` | Never upgrades; **410 at retirement** | Strict change control, with a migration date you own |

- "Provisioned deployments are NOT auto-upgraded": plan a manual migration. Priority Processing follows Standard; Batch migrates side-by-side.
- "Auto-upgrade is only a safety net for pay-as-you-go deployments, not a migration plan." An auto-upgrade can change family (gpt-4o → gpt-5.1) and therefore parameters and behavior; it can't be rolled back to a retired version.

## Inventory and Notifications

```bash
az cognitiveservices account deployment list --name YOUR_RESOURCE_NAME --resource-group YOUR_RG \
  --query "[].{name:name, model:properties.model.name, version:properties.model.version, sku:sku.name, policy:properties.versionUpgradeOption}" -o table
```

```kusto
resources
| where type == "microsoft.cognitiveservices/accounts/deployments"
| project subscriptionId, resourceGroup, name, location,
          model = tostring(properties.model.name), version = tostring(properties.model.version),
          sku = tostring(sku.name), updatePolicy = tostring(properties.versionUpgradeOption)
| order by model asc, version asc
```

- Flag `NoAutoUpgrade`, Provisioned, Batch and Regional Standard deployments (special replacement rules), and fine-tuned deployments.
- Include judge deployments (default judge `gpt-6-luna`, retires 2028-03-11) and Microsoft-Decision-1 (2027-02-04) in the inventory: judges retire too.
- Azure Service Health → Health alerts → service "Azure OpenAI Service", event type Health advisories, action group to the owning team. Don't rely on subscription-owner email alone.

## Model Router as a Lifecycle Option

A `model-router` deployment (2025-11-18, GA) or **Auto** (`model="auto"`, preview, no deployment) reduces pinning: new models join the pool under the same version, retired ones leave (the model router models page says o4-mini "Retires November 19, 2026, and leaves the pool then"; gpt-5-chat, gpt-5.2-chat and gpt-5.3-chat were removed earlier).

- Trade-off: the answering model can change **without any change on your side**. Keep a recurring evaluation of the router vs a fixed baseline (`aoai-migration-evaluation`) and log `response.model`.
- Track the router **version** retirement (2027-05-20) like any deployment.
- Auto always processes data as Global Standard; use a Data Zone Standard router deployment for data-zone needs. gpt-6.2 isn't in the pool.
- A **subset** (`properties.routing.models`, ≥ 2 models) keeps behavior bounded; new models aren't added to a subset automatically, so review it at each retirement.
- **Governance:** the built-in approved-models Azure Policy is checked when a router deployment is created or updated, but "doesn't filter which models a deployment or Auto routes to at request time. To keep routing inside approved models, use a model subset" ([Azure Policy for model router](https://learn.microsoft.com/azure/foundry/how-to/model-router-policy)). For organizations that reject routing to untested models, choose the subset at design time, ship the evaluated config, and treat any pool change as a release. Put a gateway alias in front (AI Gateway model aliases, APIM backend pools) so the app doesn't depend on the deployment name.
- Detail: [`docs/model-router.md`](../../../docs/model-router.md).

## Capacity Planning (Quota)

Plan quota per upgrade, ahead of the switch ([quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota), [quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits), [provisioned throughput](https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput), [priority processing](https://learn.microsoft.com/azure/foundry/openai/concepts/priority-processing)):

- **Scope:** "per-region, per-model, per-deployment-type" TPM per subscription; subscription-level pools (Global Standard across regions, Data Zone per zone) are rolling out model by model. The target model needs its own Standard quota; PTU quota is model-independent.
- **Side by side:** A/B, canary and gradual rollout consume quota on both models; delete the old deployment afterwards to free it.
- **Forecast once:** enterprise customers commonly request quota per use case in small steps. Recommend one aggregated forecast per subscription and target model for the coming months (tokens per request measured on the new model). Documented: approval isn't guaranteed and goes first to "customers who actively use their existing quota".
- **Separate vs shared:** Priority processing "uses the same quota as standard processing"; Provisioned has its own PTU pools (Global, Data Zone, Regional), and PTU quota isn't capacity; released PTU capacity may not come back.
- **Global vs Data Zone:** Global Standard has the highest default quota and gets new models first; Data Zone keeps inference in the zone and arrives later.
- **Consolidate:** one shared deployment behind a gateway (per-consumer `llm-token-limit`, `llm-emit-token-metric` for chargeback) instead of multiplying subscriptions. Quota tiers are per subscription. Quota isn't a billing control.
- **Request:** Foundry portal → Manage → Quota → Request quota (preview); fallback form https://aka.ms/oai/stuquotarequest. Tier 0 isn't eligible.
- Detail and forecast template: [`docs/quota-capacity-planning.md`](../../../docs/quota-capacity-planning.md).

## FinOps Guardrails for Upgrades

- **Foundry cost controls** (public preview) alert or block on spending or token usage per project, deployment, agent or hosted-agent session. Blocked requests return **HTTP 429** with `x-ms-budget-cause: budget_exceeded`. Pair an alert threshold with a later block threshold on the new deployment.
- Handle that 429 differently from rate limiting: it doesn't clear with retries (reset period, budget increase or control removal). `call_model()` raises a specific error for it.
- Spending budgets are estimates during the preview; reconcile with Azure Cost Management.
- Re-baseline token usage after an upgrade: GPT-5.6 / GPT-6 default `reasoning.context` to `all_turns` (more billed tokens in multi-turn), and reasoning tokens add to output.
- A deployment pricing policy took effect 2026-09-01; its Standard premiums apply only to models launched on or after that date. Never quote prices: link the [pricing page](https://azure.microsoft.com/pricing/details/cognitive-services/openai-service/).

## Cadence and Checklist

With an 18-month lifecycle (12 months for gpt-6.1-terra and other providers), expect at least one upgrade per model family per year.

| When | Activity |
|---|---|
| Continuously | Inventory, Service Health alerts, scheduled evaluation of production model (and router) |
| Quarterly | Aggregated quota forecast for the next models and use cases |
| Replacement declared (~90–120 days) | Request quota on the target, deploy candidate in staging, run the same eval suite, re-tune prompts |
| ~90 days before | Canary on Global Standard; manual plan for Provisioned / Batch / Regional Standard |
| Before retirement | Full rollout, cleanup, retrospective |

Immediate priorities (as of December 2026): o-series / codex-mini (dates passed) → `gpt-5.6-sol` / `gpt-5.6-terra`; gpt-4o 2024-05-13 (2027-01-14); gpt-chat-latest 2026-08-06 (2027-01-12); gpt-5 / gpt-5-nano (2027-02-09); Microsoft-Decision-1 judges (2027-02-04); gpt-4o other versions, gpt-4o-mini, gpt-4.1 family (2027-04-14).

Phased execution: `aoai-migration-plan`. Code changes: `aoai-model-migration`.

## Must Not

- Treat models as permanent infrastructure or rely on auto-upgrade as the migration plan.
- Leave `NoAutoUpgrade` or Provisioned deployments without a dated migration.
- Read Models API `"Deprecated"` as "still serving".
- Target models past their retirement date, or assume gpt-6.2 has a documented retirement date.
- Mix embeddings from different models in one vector store.
- Treat a router as change-free: its pool changes under the same version.
- Assume the old model's quota covers the new one, or that Priority processing is separate capacity.
- Quote prices or invent dates for undocumented items.

## Repository Resources

- [`docs/retirement-timeline.md`](../../../docs/retirement-timeline.md) · [`docs/quota-capacity-planning.md`](../../../docs/quota-capacity-planning.md) · [`docs/migration-paths.md`](../../../docs/migration-paths.md) · [`docs/llm-upgrade-lifecycle-best-practices.md`](../../../docs/llm-upgrade-lifecycle-best-practices.md) · [`docs/model-router.md`](../../../docs/model-router.md)
- `src/config.py` (`MODEL_REGISTRY` with `retirement_date` / `replacement`), [`data/`](../../../data/) (54 golden test cases)

## References

- [Retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) · [Deprecations and retirements policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements) · [Retired models](https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models)
- [Model migration](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration) · [Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)
- [Model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router) · [Model router models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models)
- [Manage quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota) · [Quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits) · [Provisioned throughput](https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput) · [Model router and Azure Policy](https://learn.microsoft.com/azure/foundry/how-to/model-router-policy)
- [Cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls) · [Azure Service Health alerts](https://learn.microsoft.com/azure/service-health/alerts-activity-log-service-notifications-portal)
- [What's new in Microsoft Foundry — Ignite 2026](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)
