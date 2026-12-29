from dataclasses import dataclass, field
from typing import Any, Callable
import time, uuid

@dataclass
class Tool:
    name: str
    fn: Callable[..., Any]
    description: str = ""
    high_risk: bool = False          # requires human approval before execution
    schema: dict = field(default_factory=dict)  # required argument names -> types

    def validate_args(self, args: dict) -> list[str]:
        errors = []
        for key, typ in self.schema.items():
            if key not in args:
                errors.append(f"missing argument: {key}")
            elif not isinstance(args[key], typ):
                errors.append(f"argument {key} must be {typ.__name__}")
        return errors

@dataclass
class StepResult:
    step: str
    tool: str
    status: str            # ok | blocked | invalid | error | rejected
    output: Any = None
    detail: str = ""
    latency_ms: float = 0.0

@dataclass
class RunTrace:
    run_id: str
    goal: str
    steps: list[StepResult] = field(default_factory=list)
    def summary(self) -> dict:
        return {"run_id": self.run_id, "goal": self.goal,
                "steps": len(self.steps),
                "ok": sum(s.status == "ok" for s in self.steps),
                "blocked": sum(s.status in ("blocked", "rejected") for s in self.steps)}

class Agent:
    """A role with a planner: goal -> ordered list of (tool_name, args)."""
    def __init__(self, name: str, planner: Callable[[str, dict], list[tuple[str, dict]]]):
        self.name, self.planner = name, planner

class Orchestrator:
    """Planner -> Executor -> Validator loop.

    - Tools are registered MCP-style with argument schemas.
    - High-risk tools pause for human approval (human-in-the-loop).
    - Guardrails: argument validation, step budget, allow-list of tools.
    - Every run produces a trace for observability/evaluation.
    """
    def __init__(self, tools: list[Tool], approve: Callable[[Tool, dict], bool] | None = None,
                 max_steps: int = 20):
        self.tools = {t.name: t for t in tools}
        self.approve = approve or (lambda tool, args: False)
        self.max_steps = max_steps

    def run(self, agent: Agent, goal: str, context: dict | None = None) -> RunTrace:
        trace = RunTrace(run_id=uuid.uuid4().hex[:12], goal=goal)
        plan = agent.planner(goal, context or {})
        for i, (tool_name, args) in enumerate(plan[: self.max_steps]):
            start = time.perf_counter()
            tool = self.tools.get(tool_name)
            if tool is None:
                trace.steps.append(StepResult(f"step-{i}", tool_name, "invalid",
                                              detail="unknown tool (allow-list)"))
                continue
            errors = tool.validate_args(args)
            if errors:
                trace.steps.append(StepResult(f"step-{i}", tool_name, "invalid",
                                              detail="; ".join(errors)))
                continue
            if tool.high_risk and not self.approve(tool, args):
                trace.steps.append(StepResult(f"step-{i}", tool_name, "rejected",
                                              detail="human approval denied"))
                continue
            try:
                output = tool.fn(**args)
                status, detail = "ok", ""
            except Exception as exc:  # validator: failures are data, not crashes
                output, status, detail = None, "error", str(exc)
            trace.steps.append(StepResult(f"step-{i}", tool_name, status, output, detail,
                                          (time.perf_counter() - start) * 1000))
        return trace
