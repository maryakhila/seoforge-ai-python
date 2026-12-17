
import streamlit as st
from agents import (
    seo_director,
    lead_generator,
    seo_strategist,
    analytics_specialist,
    seo_executive,
    technical_seo,
    content_writer,
    link_builder,
)

st.title("🤖 AI Employee Management")
st.write("Select an AI employee to view their profile.")

agents = [
    seo_director,
    lead_generator,
    seo_strategist,
    analytics_specialist,
    seo_executive,
    technical_seo,
    content_writer,
    link_builder,
]

# Initialize selected employee
if "selected_agent" not in st.session_state:
    st.session_state.selected_agent = None

# Display clickable employee list
for agent in agents:
    with st.container(border=True):
        col1, col2 = st.columns([4, 1])

        with col1:
            st.subheader(f"{agent.AGENT_ID} · {agent.NAME}")
            st.write(agent.ROLE)

        with col2:
            if st.button(
                "View Profile",
                key=f"view_{agent.AGENT_ID}",
                use_container_width=True
            ):
                st.session_state.selected_agent = agent.AGENT_ID

# Show selected employee profile
selected = next(
    (
        agent for agent in agents
        if agent.AGENT_ID == st.session_state.selected_agent
    ),
    None
)

if selected:
    st.divider()
    st.header("👤 Employee Profile")

    st.subheader(selected.NAME)
    st.write(f"**Employee ID:** {selected.AGENT_ID}")
    st.write(f"**Role:** {selected.ROLE}")

    st.info("Employee selected successfully.")

    task = st.text_area(
        "Assign a task",
        placeholder="Enter the task you want this AI employee to perform..."
    )

    st.caption(
        "Task execution with Gemini will be connected in the next step."
    )

st.caption(
    "Exactly 8 AI employees. Proposal and billing are system modules, not employees."
)
