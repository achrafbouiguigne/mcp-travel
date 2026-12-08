import asyncio
import os
import re
import sys
from contextlib import AsyncExitStack
from pathlib import Path

from langchain.agents import create_agent
from langchain_core.callbacks import AsyncCallbackHandler
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_ollama import ChatOllama
from pydantic import BaseModel

SCRIPT = str(Path(__file__).with_name("travel_tools.py"))
SERVICES = {"finance": {"transport": "streamable_http", "url": "http://127.0.0.1:3333/mcp"}}
for service in ("search", "weather", "currency", "calculator"):
    SERVICES[service] = {"transport": "stdio", "command": sys.executable, "args": [SCRIPT, service]}


class Review(BaseModel):
    accepted: bool
    feedback: str


class Trace(AsyncCallbackHandler):
    def __init__(self, display):
        self.display = display

    async def on_tool_start(self, serialized, input_str, **kwargs):
        self.display(f"{serialized['name']}({input_str})")

    async def on_tool_end(self, output, **kwargs):
        self.display(f"Result: {getattr(output, 'content', output)}")


async def run_travel_agent(request, destination, days, limit=None, display=print):
    model = ChatOllama(model=os.getenv("OLLAMA_MODEL", "qwen3.5:4b"), temperature=0, reasoning=False)
    client = MultiServerMCPClient(SERVICES)
    config = {"callbacks": [Trace(display)], "recursion_limit": 20}
    async with AsyncExitStack() as stack:
        async def connect(name):
            session = await stack.enter_async_context(client.session(name))
            return await load_mcp_tools(session)

        # MCP sessions must open and close in the same asyncio task.
        tools = []
        for name in SERVICES:
            tools.extend(await connect(name))
        budget = next(t for t in tools if t.name == "estimate_budget")
        terms = ""
        if limit is not None:
            for style in ("standard", "economy"):
                result = await budget.ainvoke({"destination": destination, "days": days, "style": style}, config)
                price = float(result[0]["text"])
                if price <= limit:
                    break
                display(f"{style.title()} estimate USD {price:.2f} exceeds the cap.")
            else:
                return f"No feasible plan at the lab rates. Economy costs USD {price:.2f} for {days} days. Your cap is USD {limit:.2f}."
            terms = f"Use the {style} tier. Approved ground-cost estimate USD {price:.2f}. Cap USD {limit:.2f}. Exclude paid extras."
        agent = create_agent(model, tools, system_prompt=(
            "Plan one traveler's itinerary. Use the destination guide and budget tools for factual estimates. "
            "When another currency is requested, call convert_currency with the USD estimate and use its exact result. "
            "For seasonal outdoor advice call typical_weather. Use calculate for explicit arithmetic. "
            "Label sample prices and climate data. "
            "Give a concise day-by-day plan. Ground costs exclude flights. Respect the supplied budget terms."
        ))
        critic = model.with_structured_output(Review, method="json_schema")
        brief = f"Destination: {destination}. Duration: {days} days. Preferences: {request}. {terms}"
        currency_codes = {"eur": "EUR", "euro": "EUR", "euros": "EUR", "mad": "MAD", "dirhams": "MAD",
                          "gbp": "GBP", "pounds": "GBP"}
        requested = re.search(r"\b(eur|euros?|mad|dirhams|gbp|pounds)\b", request.lower())
        summary = ""
        if requested:
            if limit is None:
                result = await budget.ainvoke({"destination": destination, "days": days}, config)
                price = float(result[0]["text"])
            code = currency_codes[requested.group()]
            converter = next(t for t in tools if t.name == "convert_currency")
            result = await converter.ainvoke({"amount_usd": price, "currency_code": code}, config)
            summary = f"Estimated ground cost: USD {price:.2f} / {code} {float(result[0]['text']):.2f}."
            brief += f" Verified tool result: {summary} The app displays that total separately. Omit monetary figures from the itinerary."
        feedback = ""
        for attempt in range(2):
            state = await agent.ainvoke({"messages": [("user", brief + feedback)]}, config)
            draft = state["messages"][-1].text
            evidence = [(m.name, m.content) for m in state["messages"] if m.type == "tool"]
            review = await critic.ainvoke([
                ("system", "Review duration, preferences and totals using the supplied lab tool results. "
                 "Ground costs include lodging, meals, local transport and activities. Flights are excluded. "
                 "Use only the lab exchange rate. Require a conversion tool result for foreign-currency totals. "
                 "Accept a matching estimate within the cap. Give feedback in one sentence."),
                ("user", f"Trip details: {brief}\nTool results: {evidence}\nDraft: {draft}"),
            ])
            display(f"Critic: {review.feedback}")
            if review.accepted:
                return f"{summary}\n\n{draft}".strip()
            feedback = f"\nRevise this prior draft: {draft}\nRequired changes: {review.feedback}"
        return f"The critic could not validate the revised itinerary. {review.feedback}"
