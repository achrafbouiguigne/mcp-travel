import asyncio

import streamlit as st

from travel_agent import run_travel_agent

st.title("Agentic Travel Planner")
with st.form("trip"):
    destination = st.text_input("Destination", "Barcelona")
    days = st.number_input("Days", 1, 60, 5)
    request = st.text_area("Describe your trip", "Suggest activities for a five-day trip in June and estimate the cost in EUR.")
    limit = st.number_input("Optional ground budget in USD (one traveler)", min_value=0.0, value=None)
    submit = st.form_submit_button("Plan my trip")
if submit:
    if not destination.strip():
        st.error("Enter a destination.")
        st.stop()
    trace = st.expander("Tool calls and critic feedback", expanded=True)
    try:
        with st.spinner("Planning your trip"):
            answer = asyncio.run(run_travel_agent(request, destination.strip(), days, limit, trace.write))
        st.subheader("Travel plan")
        st.write(answer)
    except Exception as exc:
        st.error("Planning stopped. Check that the budget server and Ollama are running.")
        st.exception(exc)
