import argparse
import operator
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import Field

search = FastMCP("travel-search-mcp")
weather = FastMCP("weather-mcp")
currency = FastMCP("currency-mcp")
calculator = FastMCP("calculator-mcp")

# Small offline datasets keep lab results reproducible.
PLACES = {
    "barcelona": ["Sagrada Familia exterior walk (free, no admission)", "Gothic Quarter walk", "Picasso Museum (ticketed)", "Barceloneta beach", "Montjuic gardens", "Passeig de Gracia architecture walk"],
    "paris": ["Louvre Museum", "Seine riverside walk", "Montmartre", "Luxembourg Gardens"],
    "marrakesh": ["Jemaa el-Fnaa", "Bahia Palace", "Medina walk", "Jardin Majorelle"],
}
CLIMATE = {
    "barcelona": ["Cool, sometimes wet", "Mild, occasional rain", "Hot and sunny", "Mild with autumn showers"],
    "paris": ["Cold and damp", "Mild with showers", "Warm with occasional storms", "Cool and rainy"],
    "marrakesh": ["Mild days and cool nights", "Warm and mostly dry", "Very hot and dry", "Warm days and cooler evenings"],
}


@search.tool()
def search_destination(destination: str) -> list[str]:
    """Look up activities in the offline Barcelona, Paris and Marrakesh guide."""
    return PLACES.get(destination.strip().lower(), ["No entry in the lab guide."])


@weather.tool()
def typical_weather(destination: str, month: Annotated[int, Field(ge=1, le=12)]) -> str:
    """Return typical seasonal conditions, not a live forecast."""
    seasons = CLIMATE.get(destination.strip().lower())
    return seasons[month % 12 // 3] if seasons else "No climate entry for this destination."


@currency.tool()
def convert_currency(amount_usd: float, currency_code: Literal["USD", "EUR", "MAD", "GBP"]) -> float:
    """Convert USD using illustrative fixed lab rates, not market quotes."""
    return round(amount_usd * {"USD": 1, "EUR": 0.92, "MAD": 10, "GBP": 0.78}[currency_code], 2)


@calculator.tool()
def calculate(left: float, operation: Literal["add", "subtract", "multiply", "divide"], right: float) -> float:
    """Perform one arithmetic operation on two numbers."""
    return {"add": operator.add, "subtract": operator.sub, "multiply": operator.mul,
            "divide": operator.truediv}[operation](left, right)


if __name__ == "__main__":
    services = {"search": search, "weather": weather, "currency": currency, "calculator": calculator}
    parser = argparse.ArgumentParser()
    parser.add_argument("service", choices=services)
    services[parser.parse_args().service].run(transport="stdio")
