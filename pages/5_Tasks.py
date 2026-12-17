
import streamlit as st
from services.orchestrator import create_work_plan

st.title("🗂️ Autonomous Task & Deliverable Management")

st.write(
    "Create a project objective. The AI Orchestrator "
    "will prepare tasks for all 8 AI employees."
)

if "autonomous_plan" not in st.session_state:
    st.session_state.autonomous_plan = None

if "plan_approved" not in st.session_state:
    st.session_state.plan_approved = False

st.header("Create SEO Project")

client = st.text_input("Client name")
website = st.text_input("Website URL")

objective = st.text_area(
    "Project objective",
    placeholder="Example: Improve organic search visibility and increase qualified website traffic."
)

deadline = st.text_input(
    "Project deadline",
    placeholder="Example: 30 days"
)

if st.button("🧠 Generate Autonomous Work Plan", type="primary"):
    if not client.strip() or not website.strip() or not objective.strip():
        st.warning("Please complete client, website and objective.")
    else:
        try:
            with st.spinner("Orchestrator is planning work for all employees..."):
                plan = create_work_plan(
                    client,
                    website,
                    objective,
                    deadline
                )

            st.session_state.autonomous_plan = plan
            st.session_state.plan_approved = False
            st.success("Autonomous work plan generated!")

        except Exception as e:
            st.error(f"Planning error: {e}")

plan = st.session_state.autonomous_plan

if plan:
    st.divider()
    st.header("📋 AI-Generated Project Plan")

    st.write(plan.get("project_summary", ""))

    tasks = plan.get("tasks", [])

    st.metric("Tasks generated", len(tasks))

    for item in tasks:
        with st.container(border=True):
            st.subheader(item.get("title", "Untitled task"))
            st.write(item.get("description", ""))

            st.write(f"**Task ID:** {item.get('task_id', '-')}")
            st.write(f"**Assigned employee:** {item.get('owner', '-')}")
            st.write(f"**Priority:** {item.get('priority', '-')}")
            st.write(f"**Dependencies:** {item.get('depends_on', [])}")

            if st.session_state.plan_approved:
                st.success("Approved for execution")
            else:
                st.info("Proposed – Awaiting admin approval")

    if not st.session_state.plan_approved:
        if st.button("✅ Approve Project Work Plan", type="primary"):
            st.session_state.plan_approved = True
            st.rerun()

    else:
        st.success(
            "Work plan approved. Individual task execution "
            "will be enabled in the next development stage."
        )

st.caption(
    "Central Orchestrator coordinates exactly 8 AI employees. "
    "Admin approval is required before execution."
)
