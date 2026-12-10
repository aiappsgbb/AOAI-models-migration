# Upgrade Paths: Choosing Your Target Model

> Last verified: December 2026

> **⚠️ Important:** Model availability, replacements and retirement dates change frequently. Always verify against the official **[retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)** and **[Foundry Models sold directly by Azure](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)**. Dates in this page are summarized in the [Retirement Timeline](retirement-timeline.md).

This guide helps you pick a target when you upgrade **any** Azure OpenAI model to a newer one: GPT-4o / GPT-4.1 to GPT-5.x or GPT-6.x, older GPT-5.x to GPT-5.6 or GPT-6.x, o-series to GPT-5.6, chat models to `gpt-chat-latest`, or a fixed model to [model router](model-router.md).

> **💡 Tip:** Microsoft's [model migration guidance](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration) describes six phases: Discover → Assess → Adapt → Validate → Roll out → Retire. It also warns that "Auto-upgrade is only a safety net for pay-as-you-go deployments, not a migration plan." This page covers the *Assess* step; see the [Migration Execution Guide](migration-execution-guide.md) for the rest.

---

## Official Replacements

These are the replacements the [retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) and [retired models list](https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models) name. Where the schedule lists none, you choose the target yourself.

| Current model | Official replacement | Notes |
|---|---|---|
| `gpt-4o` 2024-05-13 | `gpt-5.1` (2025-11-13) | Global Standard and Data Zone Standard "automatically upgrade to gpt-5.1" on 2027-01-14. Provisioned isn't auto-upgraded, and "the shared retirement date doesn't imply automatic upgrades for Global Batch offers". ⚠️ [Runway trap](#the-gpt-51-runway-trap). |
| `gpt-4o` 2024-08-06, 2024-11-20 | `gpt-5.1` | Retire 2027-04-14. The schedule names gpt-5.1 as the replacement "and, where supported, the target for automatic upgrades"; it doesn't state per deployment type which of these versions are auto-upgraded. Provisioned isn't auto-upgraded. ⚠️ [Runway trap](#the-gpt-51-runway-trap). |
| `gpt-4o-mini` 2024-07-18 | — none listed | Choose with the decision matrix below. |
| `gpt-4.1`, `gpt-4.1-mini`, `gpt-4.1-nano` | — none listed | Retire 2027-04-14. |
| `o1`, `o1-pro`, `o3`, `o3-pro`, `o3-deep-research` | `gpt-5.6-sol` ⁴ | Retirement date (2026-11-19) has passed. |
| `o3-mini`, `o4-mini` | `gpt-5.6-terra` ⁴ | Retirement date (2026-11-19) has passed. |
| `codex-mini` | — none listed | Retirement date (2026-11-17) has passed. |
| `gpt-5-chat`, `gpt-5.1-chat`, `gpt-5.2-chat`, `gpt-5.3-chat` | `gpt-chat-latest` | Retired 2026-06-29. |
| GPT-5.x, GPT-6.x | — none listed | Pick by capability and runway (below). |
| `gpt-realtime`, `-1.5`, `-2` / `gpt-realtime-mini` | `gpt-realtime-2.1` / `gpt-realtime-2.1-mini` | See [Retirement Timeline](retirement-timeline.md#realtime-and-audio). |
| `gpt-audio`, `gpt-audio-mini` | `gpt-audio-1.5` | |

> **⚠️ Important:** ⁴ gpt-5.6 "isn't offered for Batch or Regional Standard deployments", and gpt-5.6-sol has limited Global Provisioned coverage. The schedule suggests starting points that "aren't tested equivalents": Global/US Data Zone Batch → `gpt-5.4` or `gpt-5.4-mini`; EU Data Zone Batch → `gpt-4.1` or `gpt-4.1-mini`; Regional Standard → `gpt-5.1`; Provisioned → check availability ([retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)).

> **📝 Note:** Never target a model whose retirement date has passed (o-series, codex-mini, gpt-5.x-chat), even if a catalog page still lists it. Whether the o-series retirement took effect is not documented; see [Retirement Timeline](retirement-timeline.md#o-series-and-codex-mini).

### The gpt-5.1 Runway Trap

> **⚠️ Important:** gpt-5.1 is the official gpt-4o replacement, but it retires on **2027-07-13** ([retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)).
>
> - gpt-4o 2024-05-13 on Global Standard or Data Zone Standard auto-upgrades to gpt-5.1 on **2027-01-14**: about **6 months** later you have to migrate again.
> - gpt-4o 2024-08-06 / 2024-11-20 retire on 2027-04-14: a move to gpt-5.1 then leaves about **3 months**.
> - The Regional Standard starting point for gpt-5.6 (footnote ⁴) is also gpt-5.1, with the same end date.
>
> That's well under the [12-month runway](migration-feasibility-assessment.md#6-retirement-runway) this guide recommends. Prefer a target with a longer documented runway (for example gpt-6-luna or gpt-6-sol, 2028-03-11) and use gpt-5.1 only as a bridge, with the second migration planned from day one.

---

## Current Model Families

What the official pages document about each family. Retirement dates are in the [Retirement Timeline](retirement-timeline.md).

| Family | Models | Documented facts |
|---|---|---|
| GPT-5.1 | `gpt-5.1` | Official gpt-4o replacement, but retires **2027-07-13** (short runway, see below). `reasoning_effort` defaults to `none` ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). Suggested Regional Standard target (footnote ⁴). |
| GPT-5.4 | `gpt-5.4`, `-pro`, `-mini`, `-nano` | Supports `none` and `xhigh` reasoning effort. Suggested Global/US Batch target (footnote ⁴). |
| GPT-5.5 | `gpt-5.5` | 1,050,000-token context (922,000 input, 128,000 output); defaults to `medium` effort ([OpenAI reasoning guide](https://developers.openai.com/api/docs/guides/reasoning)). |
| GPT-5.6 | `gpt-5.6-sol`, `-terra`, `-luna` | Official o-series replacements. Global Standard, Global Priority Processing, Data Zone Standard (incl. APAC) and Global Provisioned; Flex processing listed for gpt-5.6-sol only ([GPT-5.6 announcement](https://azure.microsoft.com/en-us/blog/gpt-5-6-now-available-in-microsoft-foundry), [models page](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)). Tools on Chat Completions still work (effort omitted or `none`). |
| GPT-6 | `gpt-6-astra`, `gpt-6-sol`, `gpt-6-luna` | Standard for all three; Provisioned for Astra and Sol; Priority Processing for Sol ([GPT-6 announcement](https://azure.microsoft.com/en-us/blog/gpt-6-astra-sol-and-luna-for-production-agents-in-microsoft-foundry)). gpt-6-luna supports the Decisions API. |
| GPT-6.1 | `gpt-6.1-sol`, `gpt-6.1-terra` | gpt-6.1-terra: Global Standard and Data Zone Standard, 12-month lifecycle (retires 2027-10-26). |
| GPT-6.2 | `gpt-6.2-astra`, `gpt-6.2-sol` | GA since 2026-11-17; Global Standard (28 regions), Data Zone Standard (US, EU, APAC), Global Provisioned; opt-in 12-hour prompt cache ([GPT-6.2 announcement](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/gpt-6-2-astra-and-gpt-6-2-sol-now-generally-available-in-microsoft-foundry/4574122)). Retirement date not yet in the schedule. Not in the model router pool. |
| Chat | `gpt-chat-latest` | **Preview**, 128,000-token context, fixed reasoning level that `reasoning_effort` can't change; snapshots retire within months. |

GPT-5.5 and later all have a 1,050,000-token context window (922,000 input, 128,000 output) ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).

> **📝 Note:** Sources disagree on the gpt-6.1-terra input limit: the [October 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-october-2026) says "up to one million input tokens", [reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) says 922,000.

### What Astra, Sol, Luna and Terra Mean

The official pages used for this guide **don't define** a positioning for each suffix (for example "largest" or "fastest"). What *is* documented:

- **Sol** is the named replacement for the large o-series reasoning models (o1, o1-pro, o3, o3-pro, o3-deep-research); **Terra** is the named replacement for o3-mini and o4-mini ([retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)).
- **Luna** is OpenAI's documented target for GPT-4.x workloads: "Start with reasoning effort set to none. Most GPT-4.x use cases are expected to migrate with this setting" ([OpenAI: migrating from GPT-4.x to GPT-6 Luna](https://help.openai.com/en/articles/20001600-migrating-from-gpt-4x-to-gpt-6-luna)).
- **Astra** (gpt-6-astra, gpt-6.2-astra) and gpt-6.1-sol / gpt-6.2-sol **reject** `reasoning_effort: none` and can only use function tools through the Responses API ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).
- Deployment options differ per variant (Provisioned for Astra and Sol only on GPT-6; Priority Processing for gpt-6-sol; Flex for gpt-5.6-sol).

> **💡 Tip:** Because the variants aren't positioned officially, choose by **your** evaluation results, not by the suffix. See the [Evaluation Guide](evaluation-guide.md).

---

## Decision Matrix

Use hard constraints first, then evaluate the remaining candidates on your own data.

| Your constraint | Candidates | Why (source) |
|---|---|---|
| GPT-4.x workload, want the closest behavior | `gpt-6-luna` with `none` (retires 2028-03-11; Provisioned: sources disagree, see [PTU](#provisioned-ptu-deployments)); `gpt-5.1` (official gpt-4o replacement, defaults to `none`) only as a short bridge: it retires 2027-07-13 | [Retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule); [OpenAI Luna guide](https://help.openai.com/en/articles/20001600-migrating-from-gpt-4x-to-gpt-6-luna) |
| Tools on **Chat Completions**, no API migration yet | `gpt-5.6-*` (effort omitted or `none`); `gpt-6-sol`, `gpt-6-luna`, `gpt-6.1-terra` with `reasoning_effort: none` | [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) |
| Tools on **Responses API** | Any GPT-5.x / GPT-6.x; required for gpt-6-astra, gpt-6.1-sol, gpt-6.2-* | [Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning) |
| Replace o-series | `gpt-5.6-sol` (o1/o3 family), `gpt-5.6-terra` (o3-mini/o4-mini) | [Retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) |
| Batch deployments | Global/US DZ: `gpt-5.4`, `gpt-5.4-mini`; EU DZ: `gpt-4.1`, `gpt-4.1-mini` (retire 2027-04-14) | Footnote ⁴ |
| Regional Standard | `gpt-5.1` (retires 2027-07-13: plan the next move now) | Footnote ⁴ |
| Provisioned (PTU) | gpt-6-astra, gpt-6-sol, gpt-6.2-*, gpt-5.6 (sol limited); gpt-6-luna: sources disagree | GPT-6 / 6.2 / 5.6 announcements; [PTU section](#provisioned-ptu-deployments) |
| APAC Data Zone | `gpt-5.6-*`, `gpt-6.2-*` | GPT-5.6 / 6.2 announcements |
| Longest documented runway | `gpt-6-sol`, `gpt-6-luna`, `gpt-6.1-sol` (2028-03-11) | [Retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule) |
| Typed decisions (classification, ranking) | `gpt-6-luna` with the Decisions API (GA) | [Models page](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure), [October 2026 update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-october-2026) |
| Mixed workload, don't want to pin | `model-router` or Auto (`model="auto"`, preview) | [Model Router](model-router.md) |
| Chat-tuned experience | `gpt-chat-latest` (Preview; snapshots retire within months) | [Retired models](https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models) |

> **📝 Note:** A deployment pricing policy took effect on 2026-09-01: its Standard premiums apply only to models launched on or after that date ([September 2026 Foundry update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-september-2026)). GPT-6.x models launched after it. Check the [Azure OpenAI pricing page](https://azure.microsoft.com/pricing/details/cognitive-services/openai-service/) before you pick a target.

## Decision Tree

```mermaid
flowchart TD
    A[Which model are you on?] --> B{"o-series or codex-mini?"}
    B -- "o1 / o3 family" --> B1["gpt-5.6-sol<br/>(Batch or Regional Standard: see footnote 4)"]
    B -- "o3-mini / o4-mini" --> B2["gpt-5.6-terra<br/>(Batch or Regional Standard: see footnote 4)"]
    B -- No --> C{"*-chat model?"}
    C -- Yes --> C1["gpt-chat-latest (Preview)<br/>or a GA model"]
    C -- No --> D{"Mixed workload and<br/>OK not to pin a model?"}
    D -- Yes --> D1["Model router or Auto (preview)<br/>evaluate vs a fixed baseline"]
    D -- No --> E{"Batch or Regional Standard<br/>deployment?"}
    E -- Batch --> E1["gpt-5.4 / gpt-5.4-mini<br/>(EU DZ: gpt-4.1 / 4.1-mini)"]
    E -- "Regional Standard" --> E2["gpt-5.1 (footnote 4)<br/>retires 2027-07-13: short runway"]
    E -- No --> F{"Uses tools, and you can't<br/>move to the Responses API yet?"}
    F -- Yes --> F1["gpt-5.6-* or gpt-6-sol / gpt-6-luna /<br/>gpt-6.1-terra with reasoning_effort none"]
    F -- No --> G{"Coming from GPT-4.x and want<br/>minimal behavior change?"}
    G -- Yes --> G1["gpt-6-luna with reasoning_effort none<br/>(gpt-5.1 only as a bridge: retires 2027-07-13)"]
    G -- No --> H["Shortlist GPT-5.6 / GPT-6.x / GPT-6.2<br/>and compare on your golden dataset"]
```

> **💡 Tip:** Every branch ends with an evaluation. Run the same golden dataset through the current and candidate models: see the [Evaluation Guide](evaluation-guide.md).

---

## Model Router as an Upgrade Option

Instead of pinning one model, you can deploy `model-router` (version 2025-11-18, GA) or call **Auto** (`model="auto"`, preview, no deployment). A Microsoft-trained routing model picks a model per request from a pool of 45 models; new models join the pool without a version change ([model router](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router), [model router models](https://learn.microsoft.com/azure/foundry/openai/concepts/model-router-models)).

Consider it when the workload mixes simple and complex requests and you can accept that the selected model varies. Pin a model when you need a fixed behavior, audio input, the largest context window, or gpt-6.2 (not in the pool). Details: **[Model Router](model-router.md)**.

> **💡 Tip:** If your organization doesn't accept routing to untested models in production, use the router with an **approved subset fixed at design time**: the same subset and mode in development, evaluation and production, enforced with Azure Policy, and re-evaluated whenever the subset changes. Put a gateway alias in front so the app doesn't depend on the physical deployment. See [Design-Time Model Selection](model-router.md#design-time-model-selection-approved-pool).

---

## What Changes When You Upgrade?

Summary only; see **[API Changes](api-changes-by-model.md)** and **[Responses API Migration](responses-api-migration.md)** for details and code.

| Upgrade | Client | Parameters | Other |
|---|---|---|---|
| GPT-4o → GPT-4.1 / GPT-5.x / GPT-6.x | `AzureOpenAI` → `OpenAI` with `/openai/v1/`, no `api-version` | `max_tokens` → `max_completion_tokens` (Chat) or `max_output_tokens` (Responses); add `reasoning_effort`; drop sampling parameters on reasoning models | Re-tune prompts; check structured outputs |
| GPT-5.x → GPT-5.6 | Same v1 client | `reasoning.context` defaults to `all_turns` (more billed tokens in multi-turn); new `max` effort and `reasoning.mode` (Responses only) | Re-baseline token usage |
| Any → GPT-6-astra / 6.1-sol / 6.2 | Same v1 client | `none` rejected; tools **fail on Chat Completions** | Move tool calls to the Responses API |
| o-series → GPT-5.6 | Same v1 client | Effort values extend to `none`, `xhigh`, `max` (`max`: Responses only) | Re-run evaluations |
| `*-chat` → `gpt-chat-latest` | Same v1 client | `reasoning_effort` not configurable | Preview: plan for snapshot changes |

> **💡 Tip:** The repo's `call_model()` in `src/clients.py` adapts parameters per model and routes to the Responses API when the model requires it. See [API Changes](api-changes-by-model.md#how-this-repo-handles-it).

### Prompt Migration Checklist

Only items the official pages document:

- [ ] **Revisit "be concise" and length instructions.** GPT-6.2 Astra's "writing tends to be more concise and direct by default. When migrating, revisit instructions like 'be concise' in your system prompt" ([OpenAI GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model)).
- [ ] **Use `verbosity` for output length** (`low`, `medium`, `high`): "more granular control over how concise the model's output is" ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). Then retest; OpenAI's Luna guide says to "adjust prompts, reasoning effort, and verbosity based on your evaluation results" ([OpenAI Luna guide](https://help.openai.com/en/articles/20001600-migrating-from-gpt-4x-to-gpt-6-luna)).
- [ ] **Drop step-by-step scaffolding for reasoning models.** They "work best when you give them a clear goal, firm constraints, and an explicit output contract. Unlike non-reasoning models, they don't need you to prescribe every intermediate step." Treat `reasoning_effort` "as a tuning knob rather than the first thing you reach for when quality drops" ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).
- [ ] **Put stable instructions first, in one `developer` message.** On GPT-6.2, "put them in a developer message as the first item in input" to make them eligible for prompt caching; top-level `instructions` are appended after `input` ([OpenAI GPT-6.2 guide](https://developers.openai.com/api/docs/guides/latest-model)). Don't send both a developer and a system message in one request ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).

### Prompt Caching After a Switch

- Treat the cache as **cold** on the new model or deployment: re-baseline cost and latency after the switch, not on the first requests. Caches are built from earlier matching prefixes, are cleared after inactivity and aren't shared between Azure subscriptions ([prompt caching](https://learn.microsoft.com/azure/foundry/openai/how-to/prompt-caching)). Whether a cache carries over between models isn't documented.
- Capture `cached_tokens` (and, on GPT-5.6 and later Standard deployments, `cache_write_tokens`) in your baseline and candidate runs. "On GPT-5.6 models and later model families, cache writes can incur charges in addition to discounted cache reads" ([prompt caching](https://learn.microsoft.com/azure/foundry/openai/how-to/prompt-caching)).
- From GPT-5.6, `prompt_cache_options.ttl` (`30m` default, `12h` on supported Responses and Decisions API deployments) replaces `prompt_cache_retention` ([prompt caching](https://learn.microsoft.com/azure/foundry/openai/how-to/prompt-caching)).

### Provisioned (PTU) Deployments

- **No auto-upgrade.** "Provisioned deployments are NOT auto-upgraded." Migrate in place or side by side, and "ensure quota is available for the target model before migrating" ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)).
- **Check that the target has a Provisioned option.** The [GPT-6 announcement](https://azure.microsoft.com/en-us/blog/gpt-6-astra-sol-and-luna-for-production-agents-in-microsoft-foundry) (2026-09-22) lists Provisioned for **Astra and Sol only**, not gpt-6-luna; the [PTU sizing page](https://learn.microsoft.com/azure/foundry/openai/how-to/provisioned-throughput-sizing) (updated 2026-11-24) does list throughput parameters for gpt-6-luna. Sources disagree: confirm Provisioned region availability before you pick the GPT-4.x → gpt-6-luna path for a PTU workload. gpt-5.6-sol has "limited Global Provisioned coverage" ([retirement schedule](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirement-schedule)).
- **Plan quota and capacity before the switch.** PTU quota isn't capacity, and released capacity may not come back; keep the old deployment until the new one serves. See [Quota and Capacity Planning](quota-capacity-planning.md).
- **Re-size for reasoning tokens.** "Reasoning tokens are billed as output tokens" ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)), so size from the candidate's measured `output_tokens`, not the old model's. "For GPT-6 and newer models, use the normalized-token sizing method", which "accounts for cached input, cache writes, and context-specific token weights"; GPT-6 and newer "consume PTU capacity for cached tokens at their model-specific weights" ([PTU sizing](https://learn.microsoft.com/azure/foundry/openai/how-to/provisioned-throughput-sizing)).
- **Multi-turn workloads:** on GPT-5.6 and GPT-6, `reasoning.context` defaults to `all_turns`, which "increases the tokens billed for a request"; set `current_turn` to keep the earlier behavior ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). Measure both settings before sizing.

### Batch Deployments

gpt-5.6 "isn't offered for Batch" (footnote ⁴). Batch availability for GPT-6.x on Azure is **not documented**: the [Global and Data Zone Batch availability tables](https://learn.microsoft.com/azure/foundry/openai/how-to/batch) (updated 2026-06-05) list models up to gpt-5.5. Batch deployments migrate side by side ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)).

---

## Next Steps

- **[Retirement Timeline](retirement-timeline.md)**: when your current model retires
- **[API Changes](api-changes-by-model.md)**: client and parameter changes per family
- **[Responses API Migration](responses-api-migration.md)**: Chat Completions → Responses
- **[Model Router](model-router.md)**: routing instead of pinning
- **[Quota and Capacity Planning](quota-capacity-planning.md)**: quota on the target model, side-by-side sizing
- **[Evaluation Guide](evaluation-guide.md)**: validate quality before deploying
- **[Getting Started](getting-started.md)**: set up the repo
