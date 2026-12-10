# Quota and Capacity Planning for a Model Upgrade

> Last verified: December 2026

> **⚠️ Important:** Standard (pay-as-you-go) quota belongs to a **model**, not to your application. When you move from one model to another, the new model needs its own quota before you can deploy it (PTU quota is model-independent, but regional capacity isn't guaranteed), and during A/B testing and rollout you consume quota on **both** models. Plan quota as a workstream of the upgrade, not as a last-minute ticket. Authoritative pages: [Manage Azure OpenAI quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota), [Quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits), [Provisioned throughput](https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput).

This guide explains how quota works for Azure OpenAI in Microsoft Foundry, how to sequence quota during an upgrade, and how to ask for more. It quotes no capacity figures or prices: those depend on your subscription, region, model and tier and change often.

---

## How Quota Works

| Concept | What the docs say | Upgrade consequence |
|---|---|---|
| **Scope** | "Quota is assigned to your subscription on a per-region, per-model, per-deployment-type basis in units of Tokens-per-Minute (TPM)." Each deployment's TPM is subtracted from that quota and becomes its rate limit; RPM is set proportionally ([quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota)). | Quota for gpt-4o doesn't cover gpt-6-sol. Check the target model in each region and deployment type you use. |
| **Subscription-level pools** (rolling out) | After 2026-05-07, starting with some models "and soon all models": Global Standard deployments of the same model and version share one pool across all regions of a subscription; Data Zone Standard shares one pool per data zone ([quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits)). | Check which scope applies to your target model today; it may differ from your current model. |
| **Quota tiers** | Free and Tiers 1–6, evaluated per subscription. Automatic upgrades depend on consumption trends, your relationship with Microsoft (EA/MCA-E) and payment history. An approved request adds quota without changing the tier ([quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits)). | Usage concentrated in one subscription counts toward that subscription's tier. |
| **Quota isn't billing** | "Using quota to manage billing isn't the Azure best practice" ([quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits)). Standard deployments are billed on tokens consumed; quota is a rate limit. | Use [cost controls](https://learn.microsoft.com/azure/foundry/concepts/cost-controls) for spend, quota for throughput. |
| **Rate limits** | Limits count actual tokens, not the configured maximum output. RPM is evaluated over short windows (1 or 10 seconds), so bursts can get 429 below the per-minute value. Responses carry `x-ratelimit-*` headers and `retry-after-ms` on 429 ([quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota)). | A new model with more reasoning or output tokens consumes TPM faster for the same traffic. Re-measure tokens per request on the new model. |

### Standard, Priority and Provisioned

| Offer | Quota | Capacity | Source |
|---|---|---|---|
| **Standard** (Global, Data Zone, regional; pay-as-you-go) | TPM per subscription, region (or pool), model and deployment type | Shared, best effort | [Deployment types](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types) |
| **Priority processing** (Global Standard or Data Zone Standard US) | "Priority processing uses the **same quota** as standard processing." | Pay-as-you-go with a latency target; traffic that ramps more than 50% TPM in under 15 minutes can be downgraded to Standard | [Priority processing](https://learn.microsoft.com/azure/foundry/openai/concepts/priority-processing) |
| **Provisioned (PTU)** | PTU quota per subscription, region and deployment type; model-independent; Global, Data Zone and Regional Provisioned are **separate pools** | Reserved for the deployment. "Having PTU quota doesn't guarantee that capacity is available." | [Provisioned throughput](https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput) |

> **📝 Note:** Priority processing isn't extra capacity: it draws on your Standard quota. Only Provisioned has its own throughput quota pools (Global Batch uses enqueued-token quota), and even PTU quota is "a limit, not a reservation of capacity" ([quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota)).

### Global vs Data Zone

| | Global Standard | Data Zone Standard |
|---|---|---|
| Inference processing | Any Azure region | Only within the US, EU or APAC data zone |
| Quota | "the highest default quota and eliminates the need to load balance across multiple resources" | Pool per data zone (where subscription-level pools apply) |
| New models | Arrive first (Global Standard "launches first when a new model releases", [deployment types](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types)) | Later |
| Data at rest | Stays in the designated geography for every type | Same |

Source: [Deployment types](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types), [quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits).

> **💡 Tip:** If your policy requires Data Zone processing, check that the **target** model is available on Data Zone Standard in your zone before you plan the upgrade. Data Zone usually lags Global for new models.

---

## Quota Through the Upgrade

```mermaid
flowchart LR
    F["Forecast TPM<br/>for all use cases<br/>on the new model"] --> R["Request quota<br/>on the new model"]
    R --> D["Deploy new model<br/>side by side"]
    D --> AB["A/B evaluation and canary<br/>old + new both consume quota"]
    AB --> C["Cut over"]
    C --> X["Delete old deployment<br/>frees quota"]
    X --> M["Monitor 429s and<br/>rate-limit headers"]
```

1. **Forecast first.** Estimate TPM per use case on the *new* model, using tokens per request measured in your evaluation runs (reasoning models can use more output tokens than the model they replace).
2. **Request quota on the target model before you switch.** Approval isn't immediate and isn't guaranteed (see below). PTU approvals "might take several days" ([provisioned throughput](https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput)).
3. **Run old and new side by side.** A/B evaluation, canary and gradual rollout need both deployments live, each with its own TPM. Size the new deployment for its share of traffic at each rollout step, and increase traffic gradually: "Avoid sharp changes in the workload. Increase the workload gradually" ([quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits)).
4. **Rebalance during rollout.** You can move TPM between deployments of the same model in the Foundry portal (**Manage → Quota**, edit allocation); changes take up to 15 minutes to propagate ([quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota)). Because quota is per model, the old model's TPM doesn't transfer to the new one.
5. **Clean up.** Delete the old deployment after cut-over to free its quota.

> **⚠️ Important — Provisioned:** Provisioned deployments are never auto-upgraded ([retirement policy](https://learn.microsoft.com/azure/foundry/openai/concepts/model-retirements)). For a side-by-side PTU migration you need PTU quota **and** regional capacity for both deployments at once. "There's no guarantee the same capacity is available if you re-create or scale the deployment up later" ([provisioned throughput](https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput)), so don't delete or scale down the old PTU deployment until the new one is serving.

---

## One Aggregated Forecast, Not Many Small Requests

Enterprise customers commonly ask for quota one use case at a time: a small increase for a chatbot, another for a RAG assistant, another for an agent. Each request is small, the next one feels riskier, and teams start to fear rejection.

What the docs say about approvals ([quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota)):

- "Submitting a request doesn't guarantee approval."
- "Requests are processed in the order they're received, with priority given to customers who actively use their existing quota. A request might be denied if you aren't actively using your existing quota."

Our recommendation (advice, not a documented rule): submit **one forecast per subscription and target model** covering every use case planned for the next months, with a justification per use case. A forecast table you can adapt:

| Use case | Target model | Deployment type | Region / zone | Peak requests per minute | Avg input + output tokens per request | Peak TPM | Go-live month | Evidence (eval run, pilot) |
|---|---|---|---|---|---|---|---|---|
| Customer chatbot | `<target>` | Global Standard | `<region>` | `<n>` | `<n>` | `<n>` | `<month>` | `<link>` |
| RAG assistant | `<target>` | Data Zone Standard | `<zone>` | `<n>` | `<n>` | `<n>` | `<month>` | `<link>` |
| Agent (tool calling) | `<target>` | Global Standard | `<region>` | `<n>` | `<n>` | `<n>` | `<month>` | `<link>` |
| **Total** | | | | | | **Σ** | | |

> **💡 Tip:** Base tokens per request on the new model's measured usage from your [evaluation runs](evaluation-guide.md), not on the old model. Keep the quota you already have in active use: the docs name active use as a priority factor.

> **📝 Note:** How Microsoft weighs one aggregated forecast against several small requests isn't documented. The recommendation above follows from the documented "active use" rule and from making the justification reviewable in one place.

---

## One Larger Deployment Behind a Gateway vs Many Subscriptions

A common reflex is to spread use cases over more subscriptions or regions to collect more default quota. The alternative is a shared deployment per model, with a gateway that attributes and limits usage per consumer.

| Option | Documented facts | Trade-offs |
|---|---|---|
| **Shared deployment + gateway** | Global Standard has the highest default quota and "eliminates the need to load balance across multiple resources" ([deployment types](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types)). The APIM AI gateway's `llm-token-limit` policy sets TPM or token quotas per consumer, and `llm-emit-token-metric` emits token metrics with custom dimensions for attribution ([AI gateway in API Management](https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities)). | One place to forecast, request and monitor quota; per-team chargeback from gateway metrics; noisy-neighbor control through per-consumer limits. The gateway becomes a shared dependency: build it with redundancy ([gateway guide](https://learn.microsoft.com/azure/architecture/ai-ml/guide/generative-ai-gateway-multiple-models)). |
| **Many subscriptions or regions** | Quota and quota tiers are evaluated per subscription; PTU quota and capacity are per region ([quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits), [provisioned throughput](https://learn.microsoft.com/azure/foundry/openai/concepts/provisioned-throughput)). | Each subscription has its own quota to track and request, and its own upgrade to run. Usage is split, so no single subscription shows the full consumption. Cross-region routing must respect data residency. |

> **💡 Tip:** For chargeback without splitting quota, put an identifying header (team or application) in each call and emit it as a dimension with `llm-emit-token-metric`. See also the dedicated [AI Gateway](https://learn.microsoft.com/azure/ai-gateway/overview) product and [gateway-level model aliasing](model-router.md#decouple-the-app-from-the-deployment-gateway-aliasing).

---

## How to Request More Quota

From [Manage Azure OpenAI quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota) and [Quotas and limits](https://learn.microsoft.com/azure/foundry/openai/quotas-limits):

1. **Check eligibility.** Free tier (Tier 0) subscriptions can't request increases. You might need the **Quota Request Operator** role. To *view* quota usage, assign **Cognitive Services Usages Reader** at subscription scope.
2. **Submit in the Foundry portal** (public preview): open the project, **Manage → Quota**, choose **Token per minute (TPM)** or **Provisioned throughput unit (PTU)**, then **Request quota**.
3. **Fallback:** if the portal doesn't work, use the [quota increase request form](https://aka.ms/oai/stuquotarequest) and add a comment that you couldn't submit in the portal.
4. **Track:** **View Request** under the matching tab. When approved, allocate the quota to deployments; for PTU, check regional capacity before you deploy or buy a reservation.

> **📝 Note:** The portal request experience is in public preview and supports Foundry Models sold by Azure, Azure OpenAI models and Anthropic models; increases generally aren't available for other partner and community models ([quota](https://learn.microsoft.com/azure/foundry/openai/how-to/quota)).

---

## Checklist

- [ ] Target model available in every region / data zone and deployment type you need
- [ ] Tokens per request measured on the target model (evaluation runs)
- [ ] One aggregated TPM (or PTU) forecast per subscription and target model, with justification per use case
- [ ] Quota request submitted early; old quota kept in active use
- [ ] Side-by-side sizing for A/B, canary and each rollout step
- [ ] Gateway limits and token metrics per consumer (if shared)
- [ ] Retry logic honors `retry-after-ms`; dashboards on 429s and `x-ratelimit-remaining-*`
- [ ] PTU: capacity confirmed before cut-over; old PTU deployment kept until the new one serves
- [ ] Old deployments deleted after cut-over to free quota

## Next Steps

- **[Migration Execution Guide](migration-execution-guide.md)**: phased rollout, gates and rollback
- **[Model Router](model-router.md)**: design-time model pool and gateway aliasing
- **[Lifecycle Best Practices](llm-upgrade-lifecycle-best-practices.md)**: side-by-side deployment and clean-up
- **[Migration Feasibility Assessment](migration-feasibility-assessment.md)**: regional and quota feasibility
