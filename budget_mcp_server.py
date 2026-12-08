from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import Field

server = FastMCP("finance-mcp", port=3333)
RATES = {"Barcelona": 100, "Paris": 140, "Marrakesh": 70}


@server.tool()
def estimate_budget(destination: str, days: Annotated[int, Field(gt=0)],
                    style: Literal["standard", "economy"] = "standard") -> float:
    """Return illustrative USD ground costs for one traveler, excluding flights."""
    rate = RATES.get(destination.strip().title(), 100)
    return round(rate * days * (0.7 if style == "economy" else 1), 2)


if __name__ == "__main__":
    server.run(transport="streamable-http")
