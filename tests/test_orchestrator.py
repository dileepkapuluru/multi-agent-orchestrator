from orchestrator import Agent, Tool, Orchestrator

def make(approve=lambda t, a: True):
    tools = [
        Tool("search", lambda q: [f"result for {q}"], schema={"q": str}),
        Tool("pay", lambda amount: f"paid {amount}", high_risk=True, schema={"amount": (int, float)}),
    ]
    return Orchestrator(tools, approve=approve)

def test_happy_path_and_trace():
    agent = Agent("planner", lambda goal, ctx: [("search", {"q": goal}), ("pay", {"amount": 100})])
    trace = make().run(agent, "invoice")
    assert [s.status for s in trace.steps] == ["ok", "ok"]
    assert trace.summary()["ok"] == 2

def test_human_gate_blocks_high_risk():
    agent = Agent("planner", lambda g, c: [("pay", {"amount": 999})])
    trace = make(approve=lambda t, a: False).run(agent, "pay")
    assert trace.steps[0].status == "rejected"

def test_guardrails_unknown_tool_and_bad_args():
    agent = Agent("planner", lambda g, c: [("delete_db", {}), ("search", {"q": 42})])
    trace = make().run(agent, "x")
    assert [s.status for s in trace.steps] == ["invalid", "invalid"]

def test_step_budget():
    agent = Agent("planner", lambda g, c: [("search", {"q": "a"})] * 50)
    orch = make(); orch.max_steps = 5
    assert len(orch.run(agent, "x").steps) == 5
