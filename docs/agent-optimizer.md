# Agent Optimizer and Prompt Optimizer in Model Upgrades — Microsoft Foundry

> **Last verified:** December 2026 · **Audience:** teams that upgrade the model behind a Foundry agent or prompt and need to re-tune instructions for the new model before rollout.
>
> Status labels and model lists below come from the official pages under [References](#references). Where official sources disagree, both are shown and the conflict is left open.

A prompt tuned for one model is rarely optimal for its successor. Newer models follow instructions more literally, change output length, and call tools differently. The usual fix is manual prompt engineering, which is slow and hard to compare. Foundry offers two tools that automate part of this loop:

| Tool | What it is | Where it runs |
|---|---|---|
| **Agent Optimizer** | Evaluation-driven optimizer for **prompt agents** and **hosted agents**. Generates candidate configurations, scores them on your dataset and evaluators, and recommends the best. | Cloud job, started from the portal (prompt agents) or from `azd` / the Python SDK (hosted agents) |
| **Prompt Optimizer** | Interactive rewrite of system instructions with paragraph-level reasoning. No dataset, no scoring. | Foundry portal only |

> **📝 Note:** Neither tool replaces evaluation. The optimizer's own score uses the evaluators you give it. Validate the winning candidate with your golden dataset and [rubric evaluators](rubric-evaluation.md) before promotion, as described in [the upgrade workflow](#use-the-optimizer-in-a-model-upgrade).

---

## What Agent Optimizer does

From the [Agent Optimizer overview](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview) (2026-11-10): the optimizer "automatically improves prompt agents and hosted agents by evaluating their behavior and generating better configurations." The loop:

```mermaid
graph LR
    B["Baseline<br/>(agent version or config)"] --> E1["Evaluate baseline<br/>on dataset + evaluators"]
    E1 --> G["Generate candidates<br/>(optimization model)"]
    G --> E2["Evaluate each candidate<br/>(eval model)"]
    E2 --> R["Rank by composite score 0–1<br/>★ = best"]
    R --> A["You apply the candidate<br/>(never automatic)"]
```

### Optimization targets

| Target | Prompt agent | Hosted agent |
|---|---|---|
| **Instruction tuning** — rewrites the system prompt | Yes | Yes (needs an `instructions.md` baseline) |
| **Tool optimization** — improves function-tool and parameter descriptions (not types, defaults or required fields) | Yes | Yes (needs `tools.json`; function tools only) |
| **Model selection** — runs the agent on several model deployments and ranks quality against token cost | Yes (pick candidate models in the wizard) | Yes (`model_search_space` in the run configuration) |
| **Skill improvement** — refines `SKILL.md` bodies | No | Yes (needs a `skills/` directory) |

Source: [Agent Optimizer overview](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview).

Three newer capabilities extend the loop:

- **Skill optimization (preview):** reads Application Insights traces and proposes versioned, plain-text Agent Skills. "It doesn't touch model weights, tools, or your system prompt." ([Optimize skills from traces](https://learn.microsoft.com/azure/foundry/agents/how-to/optimize-skills-from-traces))
- **Insights → Agent Optimizer (preview):** sends a recurring production issue found by [Insights](https://learn.microsoft.com/azure/foundry/observability/how-to/agent-insights) to an optimization run that generates and tests candidate fixes ([Fix insights with agent optimizer](https://learn.microsoft.com/azure/foundry/agents/how-to/optimize-agents-from-insights)).
- **Cost optimization (preview):** "looks for cheaper configurations, such as a smaller model, that still meet your quality bar" ([Ignite 2026 announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)).

### Status

| Capability | Status | Source |
|---|---|---|
| Agent Optimizer (evaluation-driven loop) | **GA per devblog only — not stated on Learn** (see below) | — |
| Skill optimization | Preview | [Agent Optimizer overview](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview) |
| Insights → Agent Optimizer | Preview | [Fix insights with agent optimizer](https://learn.microsoft.com/azure/foundry/agents/how-to/optimize-agents-from-insights) |
| Cost optimization | Preview | [Ignite 2026 announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) |

> **⚠️ Important — GA status is documented only in a blog.** The [Ignite 2026 announcement](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) (2026-11-24) says "Agent Optimizer has been GA since October." The [Learn overview](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview) (2026-11-10) has **no preview label but doesn't state GA either**, and the [October 2026 What's new](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-october-2026) post doesn't announce a GA. The same Ignite post also says "new Agent Optimizer capabilities are in preview." Treat the core loop's GA as **unconfirmed on Learn** and the new capabilities as preview.

---

## Models

The optimizer uses two models, both deployed in your Foundry project ([Agent Optimizer overview](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview)):

| Role | CLI flag | Supported models (as documented) |
|---|---|---|
| **Eval model** — scores each response against your criteria | `--eval-model` | Any chat-completion model |
| **Optimization model** — generates candidates | `--optimize-model` | gpt-5, gpt-5.1, gpt-5.2, gpt-5.4, gpt-5.5, DeepSeek-V4-Pro, DeepSeek-V-3.2 |

> **⚠️ Important — newer optimization models aren't documented.** GPT-5.6, GPT-6, GPT-6.1 and GPT-6.2 are **not** in the optimization-model list. The hosted-agent quickstart says only "gpt-5 family or DeepSeek" ([Quickstart: optimize a hosted agent](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-optimize-hosted-agent)). Use a listed model for `--optimize-model`. The model **under test** (the agent's own model) can be your new target, for example `gpt-6-luna`; that's a separate setting.

> **💡 Tip:** Use a generative (LLM) judge, not Microsoft-Decision-1, for the evaluators that drive an optimizer run. The optimizer passes each judge's written reasons to its reflection model, and Decision-1 writes none, so the optimizer would get scores only ([Microsoft-Decision-1 as a judge](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/microsoft-decision-1-as-a-judge-in-foundry-evaluations/4572676)).

---

## Inputs and outputs

**Inputs** ([Agent Optimizer overview](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview)):

- **Baseline** — a prompt-agent version, or the hosted-agent configuration your code loads at runtime.
- **Dataset** — representative tasks: a local JSONL file or a dataset registered in the project, including datasets generated from agent traces.
- **Evaluators** — built-in or custom evaluators, including [rubric evaluators](rubric-evaluation.md).

**Outputs:**

- Candidates ranked by a **composite score from 0.0 to 1.0** (each evaluator rescaled to 0–1, flipped where lower is better, then averaged). ★ marks the best.
- Per-evaluator results, a before/after view of instructions, model and tool descriptions, and post-run token usage.

How to read score deltas, per the same page:

| Improvement | Interpretation |
|---|---|
| < 0.03 | Noise, not a meaningful improvement |
| 0.03 – 0.10 | Moderate improvement |
| 0.10 – 0.20 | Significant improvement |
| > 0.20 | Major improvement, likely from a poor baseline |

> **⚠️ Important — runs execute your agent's tools.** "If your agent's tools can modify production systems, optimization runs can cause unintended or irreversible changes." Point tools at read-only access or isolated test resources before you start. The optimizer never changes production by itself; you apply a candidate explicitly ([Agent Optimizer overview](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview)).

> **📝 Note — token trade-off.** Optimized instructions are often longer, which can raise per-response token usage. Weigh the score gain against the token increase. For prompt agents the portal shows a pre-run cost estimate; it isn't a spending limit ([Agent optimizer costs](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-costs)).

### Limitations

- Prompt-agent optimization starts in the portal (agent → **Optimize** tab) and supports agents **without** the Microsoft Copilot harness.
- Hosted-agent optimization requires the **Responses protocol** and isn't available in Norway East.
- Hosted agents must be made optimizer-ready: the agent loads its configuration with `load_config()`, which returns the baseline normally and the candidate during a run ([Make your agent optimizer-ready](https://learn.microsoft.com/azure/foundry/agents/how-to/make-agent-optimizer-ready)).

---

## Run it

### Prompt agent (portal)

Open the agent, select **Optimize**, and follow the wizard: agent version → dataset (from traces, existing, or uploaded) → evaluation criteria → optimization models. When the run finishes, promote the selected candidate to a new agent version ([Quickstart: optimize a prompt agent](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-optimize-prompt-agent)).

### Hosted agent (CLI)

Verbatim from [Quickstart: optimize a hosted agent](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-optimize-hosted-agent) (2026-12-06) and [Optimize agent targets](https://learn.microsoft.com/azure/foundry/agents/how-to/optimize-agent-targets):

```bash
azd ai agent optimize \
  --eval optimize-check \
  --max-candidates 2 \
  --eval-model <eval-deployment> \
  --optimize-model <optimization-deployment>
```

```bash
azd ai agent optimize status <operation-id> --watch
azd ai agent optimize list
azd ai agent optimize cancel <operation-id>
```

```bash
azd ai agent optimize apply --candidate <candidate-id>
azd deploy
```

`--eval` reuses an evaluation created with the `azd ai eval` commands (`azd ai eval generate`, `azd ai eval init`), which come from the `azure.ai.evaluations` azd extension. The quickstart states that `azd ai agent optimize` **doesn't support the legacy agent `eval.yaml` file**.

> **📝 Note — the pages differ on configuration files.** The [Optimize agent targets](https://learn.microsoft.com/azure/foundry/agents/how-to/optimize-agent-targets) page still documents `azd ai agent optimize --config eval.yaml`, including `model_search_space` for model selection. The [hosted-agent quickstart](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-optimize-hosted-agent) says the legacy agent `eval.yaml` isn't supported and points to `azd ai eval init` (it accepts `--eval-config evals/azure.eval.yaml`). Check which applies to your installed extension version.

### Hosted agent (Python SDK)

Install with `pip install "azure-ai-projects>=2.5.0" azure-ai-agentserver-optimization python-dotenv`, then submit a job with `project_client.agents.begin_create_optimization_job(...)`. Verbatim excerpt from the [hosted-agent quickstart](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-optimize-hosted-agent) (the full sample also polls the job and lists candidates):

```python
    job_request = AgentOptimizationJob(
        target_configuration=AgentOptimizationFoundryAgentTargetConfiguration(
            name=agent_name
        ),
        optimization_model_configuration=AgentOptimizationModelConfiguration(
            model=optimization_model
        ),
        optimization_configuration=AgentOptimizationConfiguration(
            evaluation_configuration=AgentOptimizationEvaluationConfiguration(
                training_set=AgentOptimizationTargetCompletionEvaluationSet(
                    source=AgentOptimizationTargetCompletionDatasetReferenceDataSource(
                        name=dataset_name,
                        version=dataset_version,
                    )
                ),
                evaluators=[AgentOptimizationEvaluator(name=evaluator_name)],
                evaluation_model=EvaluationModelConfiguration(model=eval_model),
            ),
            candidate_search_configuration=AgentOptimizationCandidateSearchConfiguration(
                max_candidates=2
            ),
            baseline_agent_configuration=baseline_configuration,
            agent_optimization_space=AgentOptimizationSpace(
                target_attributes=target_attributes
            ),
        ),
    )

    if existing_job_id:
        job_id = existing_job_id
    else:
        poller = project_client.agents.begin_create_optimization_job(
            job=job_request,
            polling=False,
        )
        job_id = poller.details.get("job_id")
```

---

## Prompt Optimizer

[Prompt Optimizer](https://learn.microsoft.com/azure/foundry/observability/how-to/prompt-optimizer) (2026-08-28) is the pencil-with-sparkle button (✏️✨) next to the **Instructions** field of an agent, also available in the model playground wherever there's a system-instructions field. It rewrites the instructions using prompt-engineering best practices, shows the reasoning for every changed paragraph, and lets you add a suggestion and re-optimize in a loop.

Constraints from the same page:

- **Portal only** — no SDK or CLI.
- **Results aren't stored** permanently; copy what you accept.
- Available in a limited set of regions (the page lists 15, including East US 2 and Sweden Central).

The [Foundry model migration process](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration) places both tools in its **Adapt** phase ("Prompt Optimizer (Foundry only): the Optimize button under system instructions in the Agent playground", plus Agent optimization), before **Validate** with the Azure AI Evaluation SDK and portal evaluation.

> **💡 Tip:** Prompt Optimizer has no scoring. Use it for a quick first rewrite when moving instructions to a new model, then measure the result with your evaluators. Use Agent Optimizer when you need candidates ranked on a dataset.

---

## Use the optimizer in a model upgrade

The migration process on Learn runs Discover → Assess → Adapt → Validate → Roll out → Retire ([Model migration](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration)). The optimizer belongs in **Adapt**. Validation stays separate.

```mermaid
graph TD
    A["1. Baseline on current model<br/>golden + rubric evals"] --> B["2. Switch the agent's model<br/>to the target (e.g. gpt-6-luna)"]
    B --> C["3. Evaluate as-is<br/>same dataset, judge, rubric"]
    C -->|"meets the bar"| F["6. Validate & roll out"]
    C -->|"regressions"| D["4. Re-optimize for the new model<br/>Agent Optimizer or Prompt Optimizer"]
    D --> E["5. Re-validate the chosen candidate<br/>golden + rubric evals, human review"]
    E -->|"meets the bar"| F
    E -->|"still regressing"| G["Revisit target model<br/>or routing option"]
```

1. **Baseline.** Run your [golden dataset](building-golden-datasets.md) and [rubric evaluators](rubric-evaluation.md) on the current model and record the run ([Cloud Eval Tracking](cloud-eval-tracking-across-models.md)).
2. **Switch the model** of the agent (prompt agent: new version with the new model; hosted agent: the deployment it loads).
3. **Evaluate as-is.** If it meets the bar, skip optimization. Don't add prompt churn you don't need.
4. **Re-optimize for the new model.** Run Agent Optimizer with the new model as the agent's model, your rubric and built-in evaluators, and a supported optimization model. Turn on **model selection** if you want to compare several target deployments (for example two sizes of the same family) in one run. Use read-only tools.
5. **Re-validate independently.** Apply the ★ candidate in a non-production version, then re-run the **same** golden and rubric evals with the **same** judge you used in step 1. Ignore deltas below 0.03 on the optimizer score; look at per-dimension rubric results and failed rows.
6. **Roll out** with your usual canary process ([Lifecycle Best Practices](llm-upgrade-lifecycle-best-practices.md)).

> **⚠️ Important — avoid evaluating on the data you optimized on.** The optimizer tunes candidates against its dataset. Keep a held-out slice of your golden dataset (or a separate validation dataset) for step 5, so the final gate measures generalization, not fit to the optimization set.

---

## References

- [Agent Optimizer overview](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-overview) · [Make your agent optimizer-ready](https://learn.microsoft.com/azure/foundry/agents/how-to/make-agent-optimizer-ready) · [Optimize agent targets](https://learn.microsoft.com/azure/foundry/agents/how-to/optimize-agent-targets) · [Costs and token usage](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-optimizer-costs)
- [Quickstart: optimize a hosted agent](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-optimize-hosted-agent) · [Quickstart: optimize a prompt agent](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-optimize-prompt-agent)
- [Optimize skills from traces](https://learn.microsoft.com/azure/foundry/agents/how-to/optimize-skills-from-traces) · [Fix insights with agent optimizer](https://learn.microsoft.com/azure/foundry/agents/how-to/optimize-agents-from-insights) · [Insights](https://learn.microsoft.com/azure/foundry/observability/how-to/agent-insights)
- [Prompt Optimizer](https://learn.microsoft.com/azure/foundry/observability/how-to/prompt-optimizer) · [Model migration process](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/model-migration)
- [What's new in Microsoft Foundry — Ignite 2026](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026) · [Foundry Agent Service at Ignite 2026](https://devblogs.microsoft.com/foundry/whats-new-in-foundry-agent-service-at-ignite-2026)
- In this repo: [Rubric Evaluation](rubric-evaluation.md) · [Evaluation Guide](evaluation-guide.md) · [Model Router](model-router.md) · [Lifecycle Best Practices](llm-upgrade-lifecycle-best-practices.md)
