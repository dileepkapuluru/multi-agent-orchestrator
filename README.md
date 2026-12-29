# Multi-Agent Orchestrator

A small, dependency-free **Planner → Executor → Validator** orchestration
core for LLM agents — the pattern behind production multi-agent platforms,
distilled to the parts that actually keep agents safe and observable.

## Why
LLM planners are non-deterministic; production systems cannot be. This core
puts deterministic guardrails around the planner: an allow-listed tool
registry (MCP-style, with argument schemas), human-in-the-loop approval for
high-risk tools, a step budget, and a full run trace for evaluation.

## Features
- **Tool registry with schemas** — arguments validated before execution
- **Human-in-the-loop gates** — high-risk tools pause for approval
- **Guardrails** — unknown tools and bad arguments are rejected, not run
- **Run traces** — per-step status, output, detail and latency; failures are
  data for evals, not crashes
- **Step budget** — runaway plans are capped

## Quick start
```bash
pip install -e .
python examples/demo.py
python -m pytest -q
```

```python
from orchestrator import Agent, Tool, Orchestrator

tools = [Tool("search", lambda q: [f"result for {q}"], schema={"q": str}),
         Tool("pay", lambda amount: f"paid {amount}", high_risk=True,
              schema={"amount": (int, float)})]
agent = Agent("planner", lambda goal, ctx: [("search", {"q": goal}),
                                            ("pay", {"amount": 100})])
trace = Orchestrator(tools, approve=lambda t, a: True).run(agent, "invoice")
print(trace.summary())  # {'steps': 2, 'ok': 2, 'blocked': 0, ...}
```

## Design notes
- The planner is any callable `(goal, context) -> [(tool, args), ...]` —
  swap in an LLM planner (LangGraph, Bedrock, OpenAI) without touching the
  executor or guardrails.
- Approval is injected, so the same core works with CLI prompts, Slack
  approvals, or a review queue.

## Roadmap
- Async executor with parallel independent steps
- Retry/backoff policy per tool, circuit breaker
- Trace export to LangSmith/Langfuse-style JSONL
- LLM planner adapters (Bedrock, OpenAI) with structured outputs

## Author
Kapuluru Dileep — SDE-3, Senior Java & Agentic AI Platform Engineer.
Multi-tenant multi-agent platforms at 50K+ events/sec, Kafka, AWS,
LangGraph, MCP, RAG, LLM evals and guardrails.
