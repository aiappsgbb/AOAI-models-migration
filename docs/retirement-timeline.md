# Retirement Timeline

> Last verified: December 2026

> **⚠️ Important:** Retirement dates and model availability change frequently. The authoritative sources are the official **[Azure OpenAI model retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)** (page dated 2026-11-18, footer updated 2026-11-24), the **[model deprecations and retirements policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)** (2026-07-24) and the **[retired models list](https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models)** (2026-07-27). Always re-check them before you plan a migration.

All dates below are for Azure OpenAI in the public cloud and come from the retirement schedule unless another source is cited. Dates are `YYYY-MM-DD`.

---

## At a Glance: Upcoming Retirements

```mermaid
gantt
    title Upcoming Azure OpenAI retirements (retirement schedule, 2026-11-18)
    dateFormat YYYY-MM-DD
    axisFormat %b %Y

    section GPT-4o / 4.1
    gpt-4o 2024-05-13              :crit, 2026-12-10, 2027-01-14
    gpt-4o 08-06 and 11-20 and gpt-4o-mini :2026-12-10, 2027-04-14
    gpt-4.1 / 4.1-mini / 4.1-nano  :2026-12-10, 2027-04-14

    section GPT-5.x
    gpt-5 / gpt-5-nano             :2026-12-10, 2027-02-09
    gpt-5.1                        :2026-12-10, 2027-07-13
    gpt-5.2                        :2026-12-10, 2027-06-08
    gpt-5.4                        :2026-12-10, 2027-09-02
    gpt-5.5                        :2026-12-10, 2027-10-26
    gpt-5.6 sol / terra / luna     :2026-12-10, 2028-01-11

    section GPT-6.x
    gpt-6-astra                    :2026-12-10, 2028-01-11
    gpt-6-sol / gpt-6-luna         :2026-12-10, 2028-03-11
    gpt-6.1-sol                    :2026-12-10, 2028-03-11
    gpt-6.1-terra                  :2026-12-10, 2027-10-26
```

> **📝 Note:** gpt-6.2-astra and gpt-6.2-sol (2026-11-17) are **not listed** in the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) yet, so their retirement dates are not documented.

---

## GPT-4o and GPT-4.1

| Model | Version | Lifecycle | Retirement | Replacement |
|---|---|---|---|---|
| `gpt-4o` | 2024-05-13 | Deprecated | **2027-01-14** | `gpt-5.1` (2025-11-13) |
| `gpt-4o` | 2024-08-06 | Deprecated | 2027-04-14 ³ | `gpt-5.1` |
| `gpt-4o` | 2024-11-20 | Legacy | 2027-04-14 ³ | `gpt-5.1` |
| `gpt-4o-mini` | 2024-07-18 | Deprecated | 2027-04-14 ³ | — (none listed) |
| `gpt-4.1` | 2025-04-14 | Deprecated | **2027-04-14** | — (none listed) |
| `gpt-4.1-mini` | 2025-04-14 | Deprecated | 2027-04-14 ³ | — (none listed) |
| `gpt-4.1-nano` | 2025-04-14 | Deprecated | 2027-04-14 | — (none listed) |

Source: [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule).

- **gpt-4o 2024-05-13:** auto-upgrade to gpt-5.1 applies to Global Standard and Data Zone Standard. "Provisioned deployments aren't automatically upgraded." Regional Standard deployments of this version already retired on 2026-03-31. Global Batch is also offered, but "the shared retirement date doesn't imply automatic upgrades for Global Batch offers" ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)).
- **gpt-4o 2024-08-06 / 2024-11-20:** the schedule names gpt-5.1 as "Microsoft's recommended replacement and, where supported, the target for automatic upgrades"; it doesn't list per deployment type which of these versions auto-upgrade.
- **³ Footnote 3** of the schedule: 2027-04-14 "applies to all active customer-facing base-model inference offers" of gpt-4o 2024-08-06 and 2024-11-20, gpt-4o-mini and gpt-4.1-mini. gpt-4.1 and gpt-4.1-nano carry no footnote.

> **⚠️ Important: the gpt-5.1 runway trap.** gpt-5.1 retires on **2027-07-13**. A gpt-4o 2024-05-13 deployment that auto-upgrades on 2027-01-14 needs a second migration about **6 months** later; moving 2024-08-06 / 2024-11-20 to gpt-5.1 at 2027-04-14 leaves about 3 months. The Regional Standard suggestion for gpt-5.6 (footnote ⁴) is gpt-5.1 too. Prefer a target with a longer runway, or plan both moves now. See [Migration Paths](migration-paths.md#the-gpt-51-runway-trap).

> **📝 Note:** Earlier versions of this repo listed **2026-10-14** for the GPT-4.1 family. The current schedule says **2027-04-14**. No official page explains when or why the date moved, so treat the schedule as the only authority.

> **📝 Note:** `o1-mini` (2024-09-12) is still listed as available in [Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure), but it appears in neither the retirement schedule nor the retired models list. Its lifecycle is **not documented**.

## GPT-5.x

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

Source: [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule). The schedule lists no replacement for these models.

> **📝 Note:** Sources disagree on the gpt-5.6 **version**: the retirement schedule, [Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure) and the [Responses API how-to](https://learn.microsoft.com/azure/foundry/openai/how-to/responses) say **2026-07-09**, while the feature table in [reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) says **2026-06-25**. Check the version your deployment actually shows.

## GPT-6.x

| Model | Version | Lifecycle | Retirement |
|---|---|---|---|
| `gpt-6-astra` | 2026-09-03 | GA | 2028-01-11 |
| `gpt-6-sol`, `gpt-6-luna` | 2026-09-22 | GA | 2028-03-11 |
| `gpt-6.1-sol` | 2026-09-29 | GA | 2028-03-11 |
| `gpt-6.1-terra` | 2026-10-26 | GA | **2027-10-26** |
| `gpt-6.2-astra`, `gpt-6.2-sol` | 2026-11-17 | GA ([announcement](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/gpt-6-2-astra-and-gpt-6-2-sol-now-generally-available-in-microsoft-foundry/4574122)) | **Not listed in the schedule** |

Source: [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule).

> **⚠️ Important:** gpt-6.1-terra retires on **2027-10-26**, a 12-month window and earlier than gpt-6.1-sol (2028-03-11). Don't assume a newer version number means a longer runway.

## Chat Models (`*-chat` and `gpt-chat-latest`)

Retired on **2026-06-29** and replaced by `gpt-chat-latest` ([retired models](https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models)):

| Model | Version(s) | Retired | Replacement |
|---|---|---|---|
| `gpt-5-chat` | 2025-08-07, 2025-10-03 | 2026-06-29 | `gpt-chat-latest` |
| `gpt-5.1-chat` | 2025-11-13 | 2026-06-29 | `gpt-chat-latest` |
| `gpt-5.2-chat` | 2025-12-11, 2026-02-10 | 2026-06-29 | `gpt-chat-latest` |
| `gpt-5.3-chat` | 2026-03-03 | 2026-06-29 | `gpt-chat-latest` |

The retired gpt-5-chat, gpt-5.2-chat and gpt-5.3-chat were also removed from the model router pool ([July–August 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-july-august-2026)).

> **📝 Note:** Sources disagree on **gpt-5.1-chat**: the [retired models list](https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models) shows it retired on 2026-06-29, but the [reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) page (2026-12-03) still lists it as available. Treat it as retired and don't target it.

`gpt-chat-latest` is a **Preview** model with short-lived snapshots:

| Snapshot | Lifecycle | Retirement |
|---|---|---|
| 2026-05-05 | Preview | 2026-11-17 (past) |
| 2026-05-28 | Preview | 2026-12-08 (past) |
| 2026-06-24 | Preview | 2026-11-17 (past) |
| 2026-08-06 | Preview | 2027-01-12 |
| 2026-10-07 | Preview | 2027-02-02 |

Source: [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule).

> **📝 Note:** Sources disagree on the 2026-06-24 snapshot: the [September 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-september-2026) said **2026-09-24**, the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) now says **2026-11-17**. Both dates are past.

## o-series and codex-mini

| Model | Version | Lifecycle (as shown) | Retirement | Replacement |
|---|---|---|---|---|
| `o1`, `o1-pro`, `o3`, `o3-pro`, `o3-deep-research` | various | Deprecated | 2026-11-19 | `gpt-5.6-sol` ⁴ |
| `o3-mini`, `o4-mini` | various (`o4-mini` 2025-04-16) | Deprecated | 2026-11-19 | `gpt-5.6-terra` ⁴ |
| `codex-mini` | 2025-05-16 | Deprecated | 2026-11-17 | — (none listed) |

Source: [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule).

> **⚠️ Important:** The retirement dates have passed, so **don't target these models**. Whether the retirement actually took effect is **not documented**: the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) still labels them "Deprecated", the [retired models list](https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models) (last updated 2026-07-28) doesn't include them, [reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) and [Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure) still list them, and [model router models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models) says o4-mini "Retires November 19, 2026, and leaves the pool then".

### ⁴ Batch, Regional Standard and Provisioned footnote

Footnote 4 of the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule): the gpt-5.6 replacements "aren't offered for Batch or Regional Standard deployments", and gpt-5.6-sol has limited Global Provisioned coverage. The schedule suggests these starting points, which "aren't tested equivalents":

| Current deployment type | Suggested starting point |
|---|---|
| Global or US Data Zone **Batch** | `gpt-5.4` or `gpt-5.4-mini` |
| EU Data Zone **Batch** | `gpt-4.1` or `gpt-4.1-mini` (note: these retire 2027-04-14) |
| **Regional Standard** | `gpt-5.1` (retires 2027-07-13: short runway) |
| **Provisioned** | Check regional availability |

## Embeddings

| Model | Version | Lifecycle | Retirement |
|---|---|---|---|
| `text-embedding-3-large` | 1 | GA | 2028-02-09 |
| `text-embedding-3-small` | 1 | GA | 2028-02-09 |
| `text-embedding-ada-002` | 1, 2 | GA | 2028-02-09 |

Source: [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule). `text-embedding-3-large` is still "the latest and most capable embedding model", and "You can't upgrade between embedding models": switching means re-embedding your corpus ([Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)).

## Realtime and Audio

| Model | Version | Lifecycle | Retirement | Replacement |
|---|---|---|---|---|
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

Source: [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule).

> **📝 Note:** Sources disagree on the status of **gpt-realtime-2.1**: the [July–August](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-july-august-2026) and [September](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-september-2026) Foundry updates say Preview, the later [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) says GA.

## Model Router and Microsoft-Decision

| Model | Version | Lifecycle | Retirement |
|---|---|---|---|
| `model-router` | 2025-05-19 | Preview | 2027-01-27 |
| `model-router` | 2025-08-07 | Preview | 2027-01-27 |
| `model-router` | 2025-11-18 | GA | 2027-05-20 |
| `Microsoft-Decision-1` | 1 | Preview | 2027-02-04 |

Sources: [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule), [model router models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models). The router date applies to the **version**: "Model router itself isn't retiring." New models join version 2025-11-18 without a version change. Microsoft-Decision-1.1 isn't in the schedule. See [Model Router](model-router.md).

## Fine-tuned Models

Retirement dates for fine-tuned **deployments** ([retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule), [retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)):

| Base model | Training retirement | Deployment retirement |
|---|---|---|
| `gpt-4.1`, `gpt-4.1-mini` (2025-04-14) | No earlier than 2027-04-14¹ | 2027-10-14 |
| `gpt-4.1-nano` (2025-04-14) | No earlier than 2027-04-14¹ | 2028-04-13 |
| `gpt-4o` (2024-08-06), `gpt-4o-mini` (2024-07-18) | No earlier than 2027-04-01¹ | 2027-10-01 |
| `o4-mini` (2025-04-16) | **Conflict, see note** | **Conflict, see note** |

¹ The schedule's dates are "for existing customers only. Otherwise, training retirement occurs at base model retirement." The o4-mini row in the schedule carries the same footnote.

> **📝 Note:** Sources disagree on fine-tuned **o4-mini**: the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) (2026-11-18) says training no earlier than **2027-05-19** and deployment **2027-11-19**; the [retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements) (2026-07-24) says training **2027-04-16** and deployment **2027-10-16**. Plan for the earlier dates until the pages agree.

---

## Lifecycle Policy

All points below come from the [model deprecations and retirements policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements) (2026-07-24) unless another source is cited. Ignite 2026 announced no change to this policy ([Ignite 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)).

```mermaid
flowchart LR
    P[Preview] --> GA[Generally available]
    GA --> L["Legacy (optional)"]
    GA --> D["Deprecated<br/>existing customers only"]
    L --> D
    D --> R["Retired<br/>410 Gone"]
```

| Topic | What the policy says |
|---|---|
| Stages | Preview, GA, Legacy (optional), Deprecated, Retired. Retired: "All inference requests return 410 Gone." |
| Deprecated | Existing customers only, judged per subscription. "A new subscription under the same tenant doesn't inherit access." |
| Standard GA lifecycle (OpenAI models) | **18 months**: Deprecated at 12 months, Retired at 18 months. |
| Replacement availability | The replacement is declared about 90–120 days before retirement; available on Global Standard about 90 days before and in provisioned regions about 30 days before. |
| Other providers | Anthropic, DeepSeek, Fireworks and Mistral GA models: 12-month lifecycle. SpaceXAI Grok from 4.7 on: at least 6 months. |
| Notices | At least 60 days before retirement for GA models, 30 days for preview, by email and Azure Service Health (service name "Azure OpenAI Service"). |
| Extensions | "No. Retirement dates aren't extendable." |
| Preview models | At least 30 days' notice, force-upgraded to a newer preview or GA version. "There's no option to remain on a retiring preview model." |
| Models API mapping | `lifecycleStatus: "Deprecating"` means Deprecated; `"Deprecated"` means **Retired**: "The API value "Deprecated" means the model is retired and no longer serves inference." |

> **💡 Tip:** If you inventory deployments with the Models API, map the values carefully: an API value of `Deprecated` already means the model no longer serves traffic.

---

## Update Policies and Auto-Upgrade

Every deployment has a `versionUpgradeOption` ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements), [model migration](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration)):

| Policy | API value | What it does |
|---|---|---|
| Auto-update to default | `OnceNewDefaultVersionAvailable` | Upgrades when a new default version is available. |
| Upgrade at expiration | `OnceCurrentVersionExpired` | Upgrades to the default version when the current version retires. |
| No auto-upgrade | `NoAutoUpgrade` | Never upgrades. **⚠️ At retirement, requests fail (410 Gone).** |

- "Provisioned deployments are NOT auto-upgraded."
- Priority Processing follows the Standard behavior; Batch deployments are migrated side-by-side.
- "Auto-upgrade is only a safety net for pay-as-you-go deployments, not a migration plan" ([model migration](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration)). An auto-upgrade can also change the model family (for example gpt-4o → gpt-5.1), which changes parameters and behavior. See [API Changes](api-changes-by-model.md).

### How to Check and Change Your Policy

**Azure Portal:** open your resource → **Deployments** → select a deployment → look for the version update policy.

**Azure CLI:**

```bash
# List all deployments and their update policies
az cognitiveservices account deployment list \
  --name YOUR_RESOURCE_NAME \
  --resource-group YOUR_RG \
  --query "[].{name:name, model:properties.model.name, version:properties.model.version, sku:sku.name, policy:properties.versionUpgradeOption}" \
  -o table
```

```bash
# Change a deployment's update policy (re-create with the same model and SKU)
az cognitiveservices account deployment create \
  --name YOUR_RESOURCE_NAME \
  --resource-group YOUR_RG \
  --deployment-name YOUR_DEPLOYMENT \
  --model-name gpt-5.1 \
  --model-version "2025-11-13" \
  --model-format OpenAI \
  --sku-capacity 100 \
  --sku-name "GlobalStandard" \
  --version-upgrade-option "OnceCurrentVersionExpired"
```

### Which Policy Should I Use?

| Scenario | Policy | Why |
|---|---|---|
| Dev / test, staging | `OnceNewDefaultVersionAvailable` | See the next default early and run your evaluation suite on it. |
| Production that can tolerate a model change at retirement | `OnceCurrentVersionExpired` | Keeps the current version as long as possible; the auto-upgrade is a safety net only. |
| Production with strict change control | `NoAutoUpgrade` | Full control, **but** you must migrate before the retirement date or the deployment stops serving. |
| Provisioned (PTU) | n/a | Never auto-upgraded: plan a manual migration (new deployment, shift traffic, then remove the old one). |

> **⚠️ Important:** An auto-upgraded deployment can't be rolled back to a retired version. Test the replacement in staging **before** the retirement date with the [Evaluation Guide](evaluation-guide.md).

### What You Should Do

1. **Inventory your deployments** with the CLI above, or see the [Lifecycle Best Practices guide](llm-upgrade-lifecycle-best-practices.md).
2. **Flag `NoAutoUpgrade` and Provisioned deployments**: they need a manual migration.
3. **Pick a target** with [Migration Paths](migration-paths.md); check the Batch / Regional Standard footnote above.
4. **Evaluate before you switch**: [Evaluation Guide](evaluation-guide.md).
5. **Set up notifications** in Azure Service Health ("Azure OpenAI Service"). See the [Lifecycle Best Practices guide](llm-upgrade-lifecycle-best-practices.md).

---

## Planning Your Migration

| If you're on… | Retirement | Action |
|---|---|---|
| o-series, codex-mini | 2026-11-19 / 2026-11-17 (past) | Move now: o1/o3 family → `gpt-5.6-sol`, o3-mini/o4-mini → `gpt-5.6-terra` (check footnote ⁴). |
| gpt-5.x-chat | Retired 2026-06-29 | Move to `gpt-chat-latest` (Preview, short snapshot lifecycles) or to a GA model. |
| gpt-4o 2024-05-13 | 2027-01-14 | Urgent: evaluate a target now. The auto-upgrade lands on gpt-5.1, which retires 2027-07-13; prefer a longer-runway target (for example gpt-6-luna or gpt-6-sol, 2028-03-11). |
| gpt-chat-latest 2026-08-06 | 2027-01-12 | Move to the 2026-10-07 snapshot (retires 2027-02-02). |
| gpt-5, gpt-5-nano | 2027-02-09 | Plan the upgrade this quarter. |
| gpt-4o 08-06 / 11-20, gpt-4o-mini, gpt-4.1 family | 2027-04-14 | Plan now; no replacement is listed for gpt-4o-mini or gpt-4.1. |
| gpt-5.1 … gpt-5.5 | 2027-05 to 2027-10 | Start evaluating gpt-5.6 / gpt-6.x. Don't pick gpt-5.1 as a new target unless it's a planned bridge. |
| gpt-5.6, gpt-6.x | 2027-10-26 to 2028-03-11 | Track the schedule; gpt-6.1-terra retires first. |

---

## Official Sources

- [Model retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule): authoritative dates
- [Model deprecations and retirements policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements): lifecycle, notices, upgrade policies
- [Retired models](https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models)
- [Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure): capabilities and regions
- [Model migration in Foundry](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration)

## Next Steps

- **[Migration Paths](migration-paths.md)**: choose your target model
- **[API Changes](api-changes-by-model.md)**: code-level changes
- **[Responses API Migration](responses-api-migration.md)**: required for tools on GPT-6.x
- **[Model Router](model-router.md)**: route instead of pinning one model
- **[Evaluation Guide](evaluation-guide.md)**: validate quality before deploying
