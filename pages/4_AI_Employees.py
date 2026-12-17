
import streamlit as st
from agents import (
    seo_director, lead_generator, seo_strategist,
    analytics_specialist, seo_executive, technical_seo,
    content_writer, link_builder
)

st.title("🤖 AI Employee Management")

agents = [
    seo_director, lead_generator, seo_strategist,
    analytics_specialist, seo_executive, technical_seo,
    content_writer, link_builder
]

# Employee selection
agent_options = {
    f"{a.AGENT_ID} - {a.NAME}": a for a in agents
}

selected_name = st.selectbox(
    "Choose an AI Employee",
    options=list(agent_options.keys())
)

selected = agent_options[selected_name]

st.divider()
st.subheader(f"👤 {selected.NAME}")
st.write(f"**Employee ID:** {selected.AGENT_ID}")
st.write(f"**Role:** {selected.ROLE}")

st.success("Employee selected successfully!")

task = st.text_area("Assign a task")

if st.button("Run AI Task", type="primary"):
    if task.strip():
        st.info("Employee selected. Gemini task execution will be connected next.")
    else:
        st.warning("Please enter a task first.")

st.caption("Exactly 8 AI employees.")
