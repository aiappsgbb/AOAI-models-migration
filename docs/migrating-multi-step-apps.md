# Migrating Multi-Step Applications

> Last verified: December 2026

Single-call migrations—swap the model, run an A/B eval, ship—work well when your application makes one LLM call per request. Most production systems don't. A RAG pipeline chains four or more model calls. An agent workflow may loop through a planner, tool-caller, and summarizer. When you migrate these systems, you need a methodology that tells you not just *whether* quality changed, but *where* the change originated.

This guide covers that methodology.

## Why Single-Call Evaluation Isn't Enough

Consider a standard RAG pipeline:

```mermaid
flowchart LR
    Q[User query] --> R["Rephrase (LLM)"] --> E["Embed (embedding model)"] --> V["Retrieve (vector DB)"] --> G["Generate (LLM)"]
```

You upgrade the embedding model from `text-embedding-ada-002` to `text-embedding-3-large`. The new model produces better embeddings—objectively, a win. But "better" embeddings surface *different* documents. The generation model now receives context it has never seen during your testing. The final answer changes. Your end-to-end quality score drops 8%.

Where did it break? Not in the embedding step—that improved. Not in the generation step—it produced a reasonable answer given its context. The regression is *emergent*: it only appears when the steps interact.

Single-call evaluation would miss this entirely. You'd test the embedding model in isolation (better scores), test the generation model in isolation (same scores), and ship—only to discover the regression in production.

**You need two layers of evaluation: one that catches regressions, and one that localizes them.**

## The Hybrid Evaluation Methodology

### Prerequisites: Golden Test Data

Before running any evaluation, you need a golden dataset — representative queries with expected outcomes. **Don't build this from scratch.** Mine it from production traffic:

- **APIM / AI Gateway logs** → capture request/response pairs at the gateway level
- **Application-level logging and traces** → instrument your pipeline to log intermediate steps (Application Insights / OpenTelemetry)
- **Previously exported stored completions** → reuse JSONL you already exported; the Stored Completions API itself retired on 2026-10-15 ([migrate from stored completions](https://learn.microsoft.com/azure/foundry-classic/openai/how-to/stored-completions-retirement))

See [Building Golden Datasets](building-golden-datasets.md) for step-by-step extraction, PII redaction, and dataset maintenance as production traffic evolves.

> **Key insight:** Golden datasets are reusable across every migration cycle. Build once, reuse for every model swap. This is what makes incremental cost near-zero.

### End-to-End Evaluation (Monitoring Layer)

Run the full pipeline against a set of golden test cases and score the **final output only**.

**What to measure:**
- Groundedness (does the answer stick to the retrieved context?)
- Relevance (does the answer address the original query?)
- Correctness (does the answer match the expected reference answer?)
- Latency (did the total pipeline time change significantly?)

**How to run it:**
```python
from azure.ai.evaluation import GroundednessEvaluator, RelevanceEvaluator

# Run the full pipeline for each test case
for test_case in golden_dataset:
    result = pipeline.run(test_case["query"])

    # Score the final output
    groundedness = groundedness_evaluator(
        query=test_case["query"],
        context=result["retrieved_context"],
        response=result["answer"]
    )
    relevance = relevance_evaluator(
        query=test_case["query"],
        response=result["answer"]
    )
```

**When to run:** Every deployment, every nightly build, after any model or config change. This is your smoke test.

**Effort:** For 15 golden test cases comparing two model configurations: ~30 pipeline runs + ~30 LLM-as-judge calls. Runs in minutes.

**What it tells you:** "Overall quality changed." It does **not** tell you which step caused the change.

### Task-Level Evaluation (Diagnostic Layer)

Test each step in isolation by feeding it known-good inputs and scoring its output independently.

**Retrieval evaluation:**
```python
# Feed the retriever a known query with known relevant documents
retrieved_docs = retriever.retrieve(query="What is the refund policy?")

# Compare against expected documents
precision_at_k = len(expected_docs & retrieved_docs) / len(retrieved_docs)
recall_at_k = len(expected_docs & retrieved_docs) / len(expected_docs)
```
No LLM calls needed. Pure computation against your golden dataset's expected document IDs.

**Generation evaluation (isolated):**
```python
# Feed the generator the CORRECT context (bypass retrieval)
answer = generator.generate(
    query=test_case["query"],
    context=test_case["expected_context"]  # known-good context
)

# Score the answer
groundedness = groundedness_evaluator(
    query=test_case["query"],
    context=test_case["expected_context"],
    response=answer
)
```
By providing the expected context directly, you isolate the generation model from retrieval quality. If the score drops here, the generation model is the problem.

**Rephrase evaluation:**
```python
# Compare rephrased queries for intent preservation
original_query = "How do I get my money back?"
rephrased = rephraser.rephrase(original_query)

# Score: does the rephrased query preserve the original intent?
# Use semantic similarity or LLM-as-judge
intent_score = judge.evaluate(
    original=original_query,
    rephrased=rephrased,
    criteria="Does the rephrased query preserve the user's intent?"
)
```

**When to run:** Only when end-to-end evaluation detects a regression. Task-level evaluation is your debugging tool, not your monitoring tool.

**Effort:** Retrieval evaluation requires zero LLM calls (pure computation). Generation and rephrase evaluation adds a few dozen calls per comparison.

### When to Use Which

| Scenario | End-to-End | Task-Level |
|----------|-----------|------------|
| Routine model update | ✅ Primary | Only if regression found |
| Critical or regulated use case | ✅ Required | ✅ Required |
| Debugging a regression | Initial detection | ✅ Root cause analysis |
| New model family (e.g., GPT-4o → GPT-5.1) | ✅ Required | ✅ Recommended |
| Embedding model change | ✅ Required | ✅ Required (retrieval focus) |
| Prompt template change only | ✅ Required | Targeted at changed step |

**Rule of thumb:** If your end-to-end scores hold, you don't need task-level evaluation. If they don't, task-level evaluation tells you where to look.

## Migration Strategy: One Model at a Time

Never swap all models simultaneously. You'll have no way to attribute regressions. Follow this sequence:

### Step 1: Inventory

List every model your pipeline uses and its role.

| Step | Current Model | Role | Migration Priority |
|------|--------------|------|--------------------|
| Rephrase | gpt-4o-mini | Query rewriting | Low (but retires 2027-04-14) |
| Embed | text-embedding-ada-002 | Vector embedding | Medium |
| Generate | gpt-4o | Answer generation | High |
| Judge | gpt-6-luna | Evaluation scoring | Keep fixed during the upgrade; must differ from the target |

### Step 2: Prioritize

Start with the model that has the **biggest impact on output quality**—usually the generator. Migrate lower-impact models (rephraser, classifier) afterward.

Exception: if a model is approaching its retirement date, prioritize it regardless of impact. Check [Retirement Timeline](retirement-timeline.md) for current dates.

> **📝 Note:** Keep the judge model fixed while you swap pipeline models, so score changes reflect the pipeline, not the judge. If you must change the judge, re-score the baseline with the new judge first.

### Step 3: Baseline

Run end-to-end evaluation with **all current models**. Save every score. This is your comparison point.

```bash
# Example: baseline run (current generator)
python -m samples.rag_pipeline.evaluate_pipeline \
    --kb-path samples/rag_pipeline/data/documents.json \
    --golden-path samples/rag_pipeline/data/golden_tests.jsonl \
    --generator-model gpt-4o
```

### Step 4: Swap One Model

Change exactly one model deployment. Run end-to-end evaluation again. Compare.

```bash
# Example: swap generator from gpt-4o to gpt-6.2-sol (same judge, same data)
python -m samples.rag_pipeline.evaluate_pipeline \
    --kb-path samples/rag_pipeline/data/documents.json \
    --golden-path samples/rag_pipeline/data/golden_tests.jsonl \
    --generator-model gpt-6.2-sol
```

Or set `RAG_SOURCE_MODEL` / `RAG_TARGET_MODEL` in `.env` and run `python samples/rag_pipeline/test_e2e.py`, which runs both and exports a JSON audit trail.

### Step 5: Diagnose if Needed

If end-to-end scores dropped, run task-level evaluation on the swapped step only.

- **If task-level scores also dropped:** The new model underperforms for this task. Adjust the prompt, tune parameters, or choose a different target model.
- **If task-level scores are fine:** The regression is an interaction effect. The swapped step now produces slightly different outputs that downstream steps handle poorly. Adjust the downstream prompt or consider migrating the downstream model at the same time.

### Step 6: Lock and Move On

Once the swapped model passes both end-to-end and task-level evaluation (if needed), lock in that change. Update your baseline. Move to the next model.

### Step 7: Final Regression Suite

After all models are migrated, run the full end-to-end evaluation one more time against the original baseline (all old models vs. all new models). This catches interaction effects that only appear when multiple models change together.

## Common Multi-Step Patterns

### RAG Pipeline

```
Query → Rephrase → Embed → Retrieve → Generate → Answer
```

**Migration order:**
1. **Generator** (highest impact on answer quality)
2. **Rephraser** (low risk—intent preservation is easy to validate)
3. **Embedding model** (migrate last—changes retrieval results, which affects everything downstream)

**Watch out for:** Embedding model changes require re-indexing your entire vector store ("You can't upgrade between embedding models", [models page](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)). text-embedding-3-large, text-embedding-3-small and ada-002 all retire 2028-02-09, so the generator usually comes first. Plan for the indexing cost and time. A partial re-index is worse than no re-index.

**Task-level metrics:**
- Rephrase: intent preservation score (LLM-as-judge)
- Retrieval: precision@5, recall@5, MRR
- Generation: groundedness, relevance, correctness

### Agentic Applications

Agentic apps use LLMs to reason about requests, call tools, and take autonomous actions. Unlike RAG pipelines (which have a fixed step sequence), agent behavior is dynamic — the model decides what to do at each turn. This makes them both easier to migrate (model = one config value) and harder to validate (behavior can change subtly).

#### Model Swap = Config Change

Regardless of the framework you use, the model is always a configuration property. Migration means changing one value:

```bash
# .env — the ONLY change needed to swap the model
AZURE_OPENAI_DEPLOYMENT=gpt-4o          # before
AZURE_OPENAI_DEPLOYMENT=gpt-6.2-sol     # after (or model-router)
```

**Foundry Agent Service** (`azure-ai-projects` 2.x) — model is a property of `PromptAgentDefinition` ([migrate classic agents](https://learn.microsoft.com/azure/foundry/agents/how-to/migrate)):
```python
# Foundry: model is a config property, swap = change one value
from azure.ai.projects.models import PromptAgentDefinition

agent = project_client.agents.create_version(
    agent_name="my-agent",
    definition=PromptAgentDefinition(
        model=os.environ["AZURE_OPENAI_DEPLOYMENT"],  # ← from .env
        instructions="You are a helpful assistant...",
        tools=[...],
    ),
)
```

**Microsoft Agent Framework** (successor to Semantic Kernel + AutoGen) — Python, Azure OpenAI through the Responses client ([Agent Framework OpenAI provider](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/openai)):
```python
# Agent Framework: model is a constructor parameter
from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient  # Responses API
from azure.identity import AzureCliCredential

agent = Agent(
    client=OpenAIChatClient(
        model=os.environ["AZURE_OPENAI_CHAT_MODEL"],  # ← deployment name from .env
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
        credential=AzureCliCredential(),
    ),
    name="MyAgent",
    instructions="...",
)
```

**LangChain / LangGraph**:
```python
# LangChain: model is a constructor parameter
from langchain_openai import AzureChatOpenAI
llm = AzureChatOpenAI(
    azure_deployment=os.environ["AZURE_OPENAI_DEPLOYMENT"],  # ← from .env
)
agent = create_react_agent(model=llm, tools=tools)
```

#### What Actually Breaks When You Swap the Model

The risk is NOT in the code change (it's trivial). The risk is in **behavior change**:

| Risk | What Happens | How to Detect |
|------|-------------|---------------|
| **Tool-calling behavior** | New model selects different tools or calls them in a different order | Compare tool selections against golden expected tool sequences |
| **Parameter extraction** | New model extracts different values from the same user input | Validate extracted parameters against expected values |
| **Instruction adherence** | Model follows system/developer instructions more literally or more loosely | E2E test: compare final answers before/after swap |
| **Structured output stability** | Function call schemas or JSON outputs parsed differently | Schema validation: does the call conform to the tool's JSON schema? |
| **Reasoning changes** | GPT-5+ models use `developer` role instead of `system`, `max_completion_tokens` instead of `max_tokens` | Use the parameter adaptation in [`src/clients.py`](../src/clients.py) (`call_model()`) and the capability registry in [`src/config.py`](../src/config.py) |
| **Tool calls fail outright** | gpt-6-astra, gpt-6.1-sol and gpt-6.2-* fail on any Chat Completions request with tools; gpt-6-sol, gpt-6-luna and gpt-6.1-terra need `reasoning_effort: none` there | Move tool calls to the Responses API ([Responses API Migration](responses-api-migration.md)); `call_model()` does it automatically |
| **Higher multi-turn token use** | GPT-5.6 and GPT-6 default `reasoning.context` to `all_turns` | Compare tokens per conversation; set `current_turn` to keep the earlier behavior ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)) |

> **📝 Note on reasoning models (GPT-5.x, GPT-6.x):** These models reason before answering, which can change agent behavior significantly. They may produce better tool selections but take different paths to get there. Use `reasoning_effort` to tune the tradeoff between quality and latency; with function calls on the Responses API, pass reasoning items back with `previous_response_id` or replay them ([reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)).

#### Agent Frameworks: Client Type and Conversation State

Apps built on Microsoft Agent Framework, other agent SDKs or custom code hide two decisions that matter more than the model name: **which API the framework calls** and **where conversation state lives**.

**1. Chat Completions client or Responses client.** Agent Framework has two Azure OpenAI client types. "Responses is the recommended primary client: it supports the full set of hosted tools"; Chat Completion is for "broad model compatibility" or an existing Chat Completions integration ([Agent Framework: Azure OpenAI](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/azure-openai)). Code interpreter, file search and hosted MCP tools are Responses-only there.

| Python class | API | Model env var |
|---|---|---|
| `OpenAIChatClient` | **Responses** | `AZURE_OPENAI_CHAT_MODEL` |
| `OpenAIChatCompletionClient` | Chat Completions | `AZURE_OPENAI_CHAT_COMPLETION_MODEL` |

Source: [Agent Framework OpenAI provider](https://learn.microsoft.com/agent-framework/integrations/by-component/model-providers/openai). Note the naming: in Python, the class called *ChatClient* is the Responses client.

> **⚠️ Important:** An agent with function tools on `OpenAIChatCompletionClient` breaks when you upgrade it to gpt-6-astra, gpt-6.1-sol or gpt-6.2-*: those models fail on any Chat Completions request with tools, and gpt-6-sol, gpt-6-luna and gpt-6.1-terra need `reasoning_effort: none` there ([Reasoning models](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)). Switch the agent to the Responses client as part of the upgrade, and test the client switch separately from the model switch.

**2. Conversation state and memory.** Agent Framework stores history either locally in the session (`InMemoryHistoryProvider`, full history resent each run) or in the service (`service_session_id`, for example a Responses `resp_*` ID used as `previous_response_id`, or a `conv_*` conversation ID) ([storage](https://learn.microsoft.com/agent-framework/concepts/agents/conversations/storage), [session](https://learn.microsoft.com/agent-framework/concepts/agents/conversations/session)). Moving from Chat Completions to Responses can therefore also move history from your app into the service. Things to check:

- **Restore sessions with the same configuration.** "Treat AgentSession as an opaque state object and restore it with the same agent/provider configuration that created it" ([storage](https://learn.microsoft.com/agent-framework/concepts/agents/conversations/storage)). A session saved under the Chat Completions client isn't documented as resumable under the Responses client: plan the cut-over at conversation boundaries.
- **Upgrade framework packages together.** "Upgrade core, providers, adapters, and hosts together, and don't run mixed old and new workers against the same session or history store after a new runtime has written records" ([storage](https://learn.microsoft.com/agent-framework/concepts/agents/conversations/storage)). During a canary, keep old and new workers on separate session stores.
- **Retention and isolation.** Stored responses are retained for 30 days by default, and `previous_response_id` needs stored responses ([Responses API Migration](responses-api-migration.md#store-and-data-retention)). Service-side IDs are scoped to the backing key or project; in multi-user apps, keep them in trusted server-side storage and verify ownership ([session](https://learn.microsoft.com/agent-framework/concepts/agents/conversations/session)).
- **Model changes mid-conversation.** Whether a stored conversation created on one model continues correctly on another isn't documented; see [Switching Models Mid-Conversation](responses-api-migration.md#switching-models-mid-conversation-canary-rollback).

> **📝 Note:** Other agent SDKs and custom code face the same two questions. Find where the SDK picks the API (Chat Completions vs Responses) and where it keeps history (client-side list, `previous_response_id`, conversation object), then treat a change to either as part of the upgrade and evaluate it on whole conversations ([multi-turn evaluation](evaluation-guide.md#multi-turn-conversation-level-evaluation)).

#### Evaluation Strategy for Agentic Apps

The same **dual-layer methodology** applies, with agentic-specific metrics:

**Layer 1: End-to-End** — Run the agent on golden requests, compare final answers:
- Groundedness, Relevance, Correctness (same LLM-as-judge rubric as RAG)
- This catches regressions in the overall experience

**Layer 2: Task-Level** — Inspect intermediate behavior:

| What to Check | Metric | LLM Judge Needed? |
|---------------|--------|-------------------|
| Tool selection | Does the model call the expected tools? | No — deterministic match |
| Parameter accuracy | Are extracted parameters correct? | No — exact/fuzzy match |
| Schema compliance | Do function calls conform to tool schemas? | No — schema validation |
| Response quality | Is the final response grounded and relevant? | Yes — LLM-as-judge |
| Business rules | Does the agent follow your policies and workflow? | Yes — [rubric evaluator](rubric-evaluation.md) (task-level rubrics can carry per-row criteria) |

For whole conversations, Foundry multi-turn (conversation-level) evaluation is GA ([Ignite 2026 update](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026)); see [Cloud evaluation of conversations](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation-conversations).

#### Tool-Sequence Stability

A key challenge with agentic apps: a new model may choose a _different_ sequence of tools but arrive at the _same correct result_. Your evaluation must distinguish:

- **Different path, same result** → acceptable variation (don't flag as regression)
- **Different path, different result** → investigate (may be better or worse)
- **Wrong tools chosen** → regression (model cannot solve the task)

To handle this, golden datasets should include **alternative acceptable tool paths**:

```jsonl
{"user_request": "What's the weather in Paris tomorrow?", "expected_tools": ["weather.forecast"], "expected_params": {"city": "Paris", "days": 1}, "expected_answer": "Tomorrow in Paris: 18°C, partly cloudy", "alt_tool_paths": [["weather.search", "weather.get_forecast"]]}
{"user_request": "Book a meeting with John next Tue 2pm", "expected_tools": ["calendar.check_availability", "calendar.create_event"], "expected_params": {"attendee": "John", "day": "Tuesday", "time": "14:00"}, "expected_answer": "Meeting booked for Tuesday at 2:00 PM with John", "alt_tool_paths": [["calendar.search", "calendar.create_event"]]}
```

Evaluation logic: if the actual tool sequence matches `expected_tools` OR any entry in `alt_tool_paths`, mark as pass. Otherwise, flag for review — but also check if the _final answer_ is correct (a new valid path the golden dataset didn't anticipate).

#### Agentic Migration Checklist

- [ ] Identify the model config: where is the deployment name set? (.env, portal config, YAML, constructor)
- [ ] Build golden dataset: requests + expected tool calls + expected parameters + expected answers
- [ ] Include alternative acceptable tool paths for tasks with multiple valid approaches
- [ ] Swap the model in config — verify the app still starts and handles basic requests
- [ ] Run E2E evaluation: compare final answers before/after
- [ ] Run task-level evaluation: check tool selections, parameter accuracy, schema compliance
- [ ] For reasoning models (GPT-5+): verify `developer` role and `max_completion_tokens` handling
- [ ] For gpt-6-astra, gpt-6.1-sol, gpt-6.2-*: move tool calls to the Responses API (in Agent Framework, use the Responses client)
- [ ] Check where conversation state lives (local history vs service-managed `previous_response_id` / conversation) and plan the cut-over at conversation boundaries
- [ ] For Foundry agents: consider [Agent Optimizer](agent-optimizer.md) to re-tune instructions and tool descriptions for the new model (use read-only tools during optimization runs)
- [ ] Monitor post-migration: track tool-calling patterns and answer quality over time

### Classification + Generation

```
User input → Classifier (route/categorize) → Generator (produce output)
```

**Migration order:**
1. **Generator** (produces the user-visible output)
2. **Classifier** (usually a smaller, cheaper model—migrate second)

**Watch out for:** Classifier changes can shift the distribution of inputs reaching the generator. If your classifier starts routing 20% more queries to the "complex" category, your generator sees harder inputs. End-to-end scores drop even though both models individually improved.

**Task-level metrics:**
- Classifier: accuracy, F1 score, confusion matrix vs. golden labels
- Generator: per-category quality scores (evaluate each category separately)

## Practical Example

The `samples/rag_pipeline/` directory contains a working implementation of this methodology:

```python
from samples.rag_pipeline.knowledge_base import KnowledgeBase

# 1. Build or load your knowledge base
kb = KnowledgeBase()

# 2. Run end-to-end evaluation (monitoring layer)
# See samples/rag_pipeline/ for the full pipeline implementation

# 3. If regression detected, run task-level evaluation (diagnostic layer)
# Isolate retrieval: compare retrieved docs against expected docs
# Isolate generation: feed known-good context, score the answer
```

See `samples/rag_pipeline/` for the full walkthrough, including golden test data and evaluation scripts.

For the evaluation methodology itself—building golden datasets, choosing metrics, setting regression thresholds—see:
- [Building Golden Datasets](building-golden-datasets.md)
- [Evaluation Guide](evaluation-guide.md)

## Evaluation Effort

For a typical RAG pipeline with **15 golden test cases**, here's what a full A/B evaluation cycle involves:

| Evaluation Layer | What It Does | LLM Calls |
|-----------------|-------------|-----------|
| End-to-end eval | 15 test cases × 2 configs (old + new) | 30 pipeline runs |
| Task-level: Retrieval | Precision/recall vs. expected docs | 0 (pure computation) |
| Task-level: Generation | 15 isolated generation calls × 2 models | 30 generation calls |
| LLM-as-judge scoring | 30 judgments × ~500 tokens each | 30 judge calls |
| **Total** | | **~120 API calls** |

The evaluation is lightweight enough to run on every model change, every prompt update, every config tweak.

Effort scales linearly with golden dataset size. For most applications, 15–30 cases provide sufficient signal — see [Building Golden Datasets](building-golden-datasets.md) for guidance on dataset sizing.

| Golden Test Cases | API Calls (approx.) | Typical Runtime |
|-------------------|---------------------|-----------------|
| 15 (smoke test) | ~166 | ~5 min |
| 50 (standard) | ~550 | ~15 min |
| 100 (thorough) | ~1,100 | ~30 min |
| 500 (critical) | ~5,500 | ~2 hrs |

**Dataset building is a one-time effort**, reused across every migration cycle.
A golden dataset built for gpt-4o → gpt-5.1 works unchanged for gpt-5.1 → gpt-6.2-sol, or for evaluating model router.

## Adapt to Your Application

The RAG pipeline sample demonstrates the methodology. Here's how to apply it to **your** multi-step application:

### Step 1: Map Your Pipeline

Identify every model call in your application and its role:

```
# Example: RAG-based Q&A
User query → Rephraser (gpt-4o) → Embedder (text-embedding-3-large) → Retrieve → Generator (gpt-4o)

# Example: Agentic app (Foundry Agent Service / Agent Framework / LangChain)
User query → Agent (gpt-4o) → [Tool calls: search, calculate, ...] → Response (gpt-4o)

# Example: Document processing
Document → OCR/extraction → Summarizer (gpt-4o) → Classifier (gpt-4o-mini) → Quality check (gpt-4o)
```

For agentic apps: the model is typically ONE deployment used for reasoning + tool calling + response. The swap is a single config change (see [Agentic Applications](#agentic-applications) above). The challenge is validating that tool-calling behavior and instruction adherence remain consistent.

### Step 2: Build Your Golden Dataset

For each pipeline, create test cases with:
- Input query/document
- Expected output (or reference answer)
- Expected intermediate results (e.g., correct tool call, correct classification)
- For agentic apps: expected tool calls, expected parameters, and acceptable alternative tool paths (see [Agentic Applications](#agentic-applications) above)

Mine real data from gateway logs or application traces — see [Building Golden Datasets](building-golden-datasets.md). (`store=True` stored completions retired on 2026-10-15.)

### Step 3: Wire Into the Evaluation Framework

```bash
# Point test_e2e.py at YOUR data:
python samples/rag_pipeline/test_e2e.py \
    --golden-path path/to/your/golden_tests.jsonl \
    --docs-path path/to/your/documents.json \
    --results-dir path/to/your/results/
```

Or adapt the evaluation code directly — the key pattern is:
1. Run pipeline with **source** model → collect outputs
2. Run pipeline with **target** model → collect outputs
3. Score both with an **independent judge** model
4. Compare scores side-by-side

### Step 4: Automate

Add the evaluation to your CI/CD pipeline — see `.github/workflows/eval-on-schedule.yml` for a ready-to-use GitHub Actions workflow that runs nightly and flags regressions.

### Architecture Patterns Beyond RAG

| Pattern | Models to Test | Key Metrics |
|---------|---------------|-------------|
| **RAG** | Embedder, rephraser, generator | Recall@k, groundedness, correctness |
| **Classification** | Classifier model | Accuracy, F1, confusion matrix |
| **Agentic / Tool calling** | Planner, tool-caller, summarizer | Plan correctness, tool-selection accuracy, parameter fidelity, tool-sequence stability |
| **Translation** | Translation model | BLEU, semantic similarity, fluency |
| **Summarization** | Summarizer | ROUGE, faithfulness, compression ratio |

For all patterns, the dual-layer approach applies: E2E catches regressions, task-level pinpoints which step broke.

## Checklist

Before declaring a multi-step migration complete:

- [ ] All models in the pipeline inventoried with roles and current versions
- [ ] Golden test cases cover representative queries for each pipeline path
- [ ] Baseline end-to-end scores recorded with all original models
- [ ] Each model migrated individually with end-to-end eval after each swap
- [ ] Task-level evaluation run for any step that showed regression
- [ ] Final end-to-end eval comparing all-old vs. all-new configuration
- [ ] Scores documented and stored for future reference
- [ ] Rollback plan in place (can revert to previous model deployments)

## Remediation Playbook

When evaluation detects a regression, use this decision tree to identify the root cause and fix it.

### Scenario 1: E2E score drops, task-level generation is fine

**Diagnosis:** Retrieval changed — the model gets different context than before.

| Signal | Action |
|--------|--------|
| Recall dropped | New embedding model retrieves different docs → re-embed the KB and validate recall before proceeding |
| Precision dropped | Rephraser rewords queries differently → test with the original query (bypass rephrase) to isolate |
| Scores inconsistent across categories | The model handles some topics worse → check per-category breakdown with `drift_analysis.py` |

**Fix:** Adjust retrieval (top-k, similarity threshold) or roll back the embedding/rephraser change.

### Scenario 2: E2E score drops AND isolated generation drops

**Diagnosis:** The generation model itself produces worse answers, even with correct context.

| Signal | Action |
|--------|--------|
| Groundedness dropped | Model hallucinates more → add stricter system prompt ("Only use provided context") |
| Correctness dropped | Model misinterprets instructions → adapt prompt for the new model's style (see `docs/api-changes-by-model.md`) |
| Relevance dropped | Model produces off-topic responses → check token limits (reasoning models need at least 25,000 tokens for reasoning and output) and that dropped sampling parameters didn't hide a prompt dependency |

**Fix:** Tune the generation prompt or parameters. If scores don't recover, this model version is not suitable — try the next candidate.

### Scenario 3: Scores stable, but latency regressed

**Diagnosis:** The new model is slower. This is common with larger models.

| Signal | Action |
|--------|--------|
| Generation step slower | Expected for more capable models → evaluate whether quality improvement justifies latency |
| Embedding step slower | Check if batch embedding is available → batch calls reduce wall-clock time |
| All steps slower | Network or throttling issue → check APIM / rate limits before blaming the model |

**Fix:** If latency is unacceptable, lower `reasoning_effort` (`none` where the model supports it), try a smaller variant (for example `gpt-5.4-mini`) or a model that accepts `none` (for example `gpt-6-luna`), or evaluate [model router](model-router.md) in Balanced or Cost mode.

### Scenario 4: One category regresses, others are fine

**Diagnosis:** The model handles certain topic types differently.

| Signal | Action |
|--------|--------|
| Security/compliance topics drop | New model may be more conservative on sensitive topics → test with explicit "answer from context" instructions |
| Negation queries fail | New model handles negation differently → ensure golden test set includes negation cases |
| Long-context queries degrade | Context window handling differs → check if chunking strategy needs adjustment |

**Fix:** Add category-specific test cases, adjust prompts per category if needed, or use different models for different use-case categories.

### Drift Over Time

Run `drift_analysis.py` after each evaluation cycle to track trends:

```bash
python samples/rag_pipeline/drift_analysis.py --results-dir data/results/
```

This shows:
- **Timeline**: All evaluation runs with aggregate scores
- **Per-model trends**: How each model's scores evolved across runs
- **Per-category cluster analysis**: Which categories regressed, improved, or stayed stable
- **Retrieval stability**: Whether retrieval behavior is consistent across model changes

## See Also

- [Building Golden Datasets](building-golden-datasets.md) — How to create test data for your pipeline
- [Evaluation Guide](evaluation-guide.md) — Metrics, thresholds, and scoring methodology
- [Migration Paths](migration-paths.md) — Choosing target models for each step
- [API Changes by Model](api-changes-by-model.md) — Parameter differences across model families
- [Responses API Migration](responses-api-migration.md) — Moving tool calls off Chat Completions
- [Rubric Evaluation](rubric-evaluation.md) and [Agent Optimizer](agent-optimizer.md) — encoding your quality bar and re-tuning agents
- [Retirement Timeline](retirement-timeline.md) — Deadlines that may force your migration order
