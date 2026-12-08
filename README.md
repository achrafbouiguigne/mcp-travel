# MCP Travel · Local MCP travel planner

Plan a trip for one traveler with a local Ollama model, five Model Context Protocol (MCP) tools, and a Streamlit interface. Watch the tool calls as LangChain builds an itinerary and a critic reviews it. Once the dependencies and model are downloaded, the planner runs offline without API keys.

## Getting started on Windows

Install Python 3.12, Git, and Ollama. Start Ollama, then open PowerShell and clone the repository.

```powershell
git clone https://github.com/achrafbouiguigne/mcp-travel.git
cd mcp-travel
```

## 1. Prepare the environment

The project uses its own Python environment. These commands reproduce the setup on a fresh checkout.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
ollama list
```

The planner and critic use the local tool-capable model qwen3.5:4b. If it is missing, run `ollama pull qwen3.5:4b`. Set OLLAMA_MODEL to select another installed tool-capable model.

## 2. Start the budget server

```powershell
.\venv\Scripts\python.exe budget_mcp_server.py
```

Keep this terminal open. The finance service listens on port 3333 at /mcp. For Barcelona it estimates USD 100 per person per day at the standard tier and USD 70 at the economy tier. These are illustrative ground costs and exclude flights.

## 3. Connect the five tools

The client in [travel_agent.py](travel_agent.py) connects to the [budget server](budget_mcp_server.py) over HTTP. For each request it starts four local processes defined in [travel_tools.py](travel_tools.py), discovers their tools over standard input/output, and closes the sessions after planning.

| Tool | Data or operation |
| --- | --- |
| Destination search | Offline activity guides for Barcelona, Paris and Marrakesh |
| Budget estimator | Daily ground costs by destination and travel tier |
| Weather | Typical seasonal conditions for the requested month |
| Currency converter | Fixed teaching rates for USD, EUR, MAD and GBP |
| Calculator | Addition, subtraction, multiplication and division |

## 4. Create the coordinator and critic

In run_travel_agent, create_agent gives the coordinator the discovered tools. The model chooses calls from the trip brief. With a budget cap, Python checks the standard quote and retries at the economy rate if needed. If both exceed the cap, planning stops with the minimum estimate. A separate critic invocation checks the completed draft and can request one revision.

## 5. Run the interface

In a second PowerShell terminal run

```powershell
.\venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open http://127.0.0.1:8501 and select **Plan my trip**. Expand **Tool calls and critic feedback** to follow each call, result and review.

## 6. Try the exercises

- Choose Barcelona, five days and June. Ask for a daily itinerary, typical weather and a total in EUR. Inspect the trace to see which services the model selected.
- Set the USD cap to 400. The standard quote is 500 and the economy quote is 350. At the lab rate of 0.92 EUR per USD, the economy total is EUR 322.
- Lower the cap to 300. The app reports the lowest available quote and stops.
- Read the critic feedback. A rejected draft is revised once. If the critic rejects it again, the app reports the outstanding concern.

## 7. Discussion questions

**Why use MCP?** The coordinator discovers tool names, descriptions and input schemas through a shared protocol. A service can change its implementation while preserving that interface.

**Where does autonomy appear?** The coordinator chooses which tools to call and uses their results to compose the itinerary. The budget thresholds and maximum revision count are explicit application rules.

**What security issues matter?** Tool descriptions and results can contain misleading instructions. A connected service can receive trip details or perform actions with its own privileges. This lab limits the servers to local connections and gives the calculator four arithmetic operations. A production booking tool would need authentication, limited permissions and confirmation before purchases.
