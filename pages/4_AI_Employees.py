
import streamlit as st

from agents import (
    seo_director,
    lead_generator,
    agency_web_developer,
    seo_strategist,
    technical_seo,
    content_writer,
    link_builder,
    aeo_local_seo,
)

from services.supabase_service import get_supabase_client

st.title("🤖 AI Employee Management")
st.caption("Employee details and task summary")

agents = [
    lead_generator,
    seo_director,
    agency_web_developer,
    seo_strategist,
    technical_seo,
    content_writer,
    link_builder,
    aeo_local_seo,
]

agents = sorted(agents, key=lambda a: a.AGENT_ID)

# GET TASK COUNTS FROM SUPABASE

task_counts = {}

try:
    supabase = get_supabase_client()

    if supabase is None:
        st.warning("Supabase connection is not configured.")
    else:
        result = (
            supabase.table("agent_tasks")
            .select("agent_id, status")
            .execute()
        )

        for agent in agents:
            agent_tasks = [
                task for task in (result.data or [])
                if task.get("agent_id") == agent.AGENT_ID
            ]

            completed = sum(
                1 for task in agent_tasks
                if (task.get("status") or "").strip().lower()
                in ["completed", "done"]
            )

            not_finished = len(agent_tasks) - completed

            task_counts[agent.AGENT_ID] = {
                "completed": completed,
                "not_finished": not_finished
            }

except Exception as e:
    st.error(f"Could not load employee task counts: {e}")

st.success(f"Total AI Employees: {len(agents)}")

st.divider()

# EMPLOYEE DETAILS

for agent in agents:
    counts = task_counts.get(
        agent.AGENT_ID,
        {"completed": 0, "not_finished": 0}
    )

    with st.container(border=True):
        st.subheader(f"👤 {agent.NAME}")

        st.write(f"**Employee ID:** {agent.AGENT_ID}")

        st.write("**Role & Responsibilities:**")
        st.write(agent.ROLE)

        col1, col2 = st.columns(2)

        col1.metric(
            "Tasks Completed",
            counts["completed"]
        )

        col2.metric(
            "Tasks Not Finished",
            counts["not_finished"]
        )

st.divider()
st.caption("SEOForge AI | 8 AI Employees")
