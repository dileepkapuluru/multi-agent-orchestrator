from orchestrator import Agent, Tool, Orchestrator

tools = [
    Tool("search_docs", lambda q: [f"doc about {q}"], schema={"q": str}),
    Tool("send_email", lambda to, body: f"sent to {to}", high_risk=True,
         schema={"to": str, "body": str}),
]
agent = Agent("assistant", lambda goal, ctx: [
    ("search_docs", {"q": goal}),
    ("send_email", {"to": "team@example.com", "body": f"Summary: {goal}"}),
])
orch = Orchestrator(tools, approve=lambda tool, args: input(f"Approve {tool.name} {args}? [y/N] ") == "y")
print(orch.run(agent, "quarterly eval results").summary())
