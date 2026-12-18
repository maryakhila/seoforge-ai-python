
import streamlit as st
from services.supabase_service import get_supabase_client

st.title("🗂️ Task Monitoring")
st.caption("Monitor tasks assigned to all 8 AI employees.")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection not configured.")
    st.stop()


AGENTS = {
    "AGT-01": "Lead Generator Agent",
    "AGT-02": "Project Manager & Proposal Agent",
    "AGT-03": "Agency Web Developer Agent",
    "AGT-04": "SEO Specialist / Coordinator Agent",
    "AGT-05": "Technical SEO Agent",
    "AGT-06": "SEO Content Strategist & Writer Agent",
    "AGT-07": "Link Building & Digital PR Agent",
    "AGT-08": "AI Search (AEO/GEO) & Local SEO Agent",
}


def get_tasks():
    result = (
        supabase.table("agent_tasks")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return result.data or []


def show_date(value):
    if not value:
        return "—"
    return str(value).replace("T", " ")[:16]


def normalize_status(value):
    value = (value or "").strip().lower()

    if value in ["completed", "done", "finished"]:
        return "Finished"

    if value in ["in progress", "in_progress"]:
        return "In Progress"

    return "Pending"


# LOAD TASKS

try:
    tasks = get_tasks()
except Exception as e:
    st.error(f"Could not load tasks: {e}")
    st.stop()


# TASK OVERVIEW

completed = sum(
    1 for task in tasks
    if normalize_status(task.get("status")) == "Finished"
)

in_progress = sum(
    1 for task in tasks
    if normalize_status(task.get("status")) == "In Progress"
)

pending = sum(
    1 for task in tasks
    if normalize_status(task.get("status")) == "Pending"
)

st.subheader("Task Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Tasks", len(tasks))
c2.metric("Finished", completed)
c3.metric("In Progress", in_progress)
c4.metric("Pending", pending)

st.divider()


# SEARCH AND FILTER

st.subheader("All Tasks")

search = st.text_input(
    "🔍 Search Tasks",
    placeholder="Search task title or description..."
)

agent_filter = st.selectbox(
    "Filter by Employee",
    ["All Employees"] + list(AGENTS.keys()),
    format_func=lambda x: (
        x if x == "All Employees"
        else f"{x} - {AGENTS[x]}"
    )
)

status_filter = st.selectbox(
    "Filter by Status",
    ["All Statuses", "Pending", "In Progress", "Finished"]
)

priority_values = sorted({
    str(task.get("priority") or "Unknown")
    for task in tasks
})

priority_filter = st.selectbox(
    "Filter by Priority",
    ["All Priorities"] + priority_values
)


# APPLY FILTERS

filtered_tasks = []

for task in tasks:
    title = task.get("title") or ""
    description = task.get("description") or ""
    agent_id = task.get("agent_id") or ""
    status = normalize_status(task.get("status"))
    priority = str(task.get("priority") or "Unknown")

    if search.lower() not in (
        title + " " + description
    ).lower():
        continue

    if agent_filter != "All Employees" and agent_id != agent_filter:
        continue

    if status_filter != "All Statuses" and status != status_filter:
        continue

    if priority_filter != "All Priorities" and priority != priority_filter:
        continue

    filtered_tasks.append(task)


st.write(f"Showing {len(filtered_tasks)} tasks")


# DISPLAY TASKS

if not filtered_tasks:
    st.info("No tasks found.")

for task in filtered_tasks:
    task_id = task.get("task_id", "")
    agent_id = task.get("agent_id") or "Unknown"
    agent_name = AGENTS.get(agent_id, "Unknown Employee")
    status = normalize_status(task.get("status"))

    with st.container(border=True):

        st.subheader(task.get("title") or "Untitled Task")

        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**Task ID:** {task_id}")
            st.write(f"**Employee:** {agent_id} - {agent_name}")

        with col2:
            st.write(f"**Priority:** {task.get('priority') or '—'}")

            if status == "Finished":
                st.success("Finished")
            elif status == "In Progress":
                st.info("In Progress")
            else:
                st.warning("Pending")

        with st.expander("View Task Details"):

            st.write("**Description**")
            st.write(task.get("description") or "No description")

            st.write("**Task Type:**", task.get("task_type") or "—")

            st.write(
                "**Created:**",
                show_date(task.get("created_at"))
            )

            st.write(
                "**Started:**",
                show_date(task.get("started_at"))
            )

            st.write(
                "**Completed:**",
                show_date(task.get("completed_at"))
            )

            st.write("**Dependencies:**")
            st.json(task.get("depends_on") or [])

            st.write("**Output Summary:**")
            st.write(
                task.get("output_summary") or "Not submitted yet."
            )

            if task.get("output_payload"):
                st.write("**Output Details:**")
                st.json(task["output_payload"])


# REFRESH

st.divider()

if st.button("🔄 Refresh Tasks"):
    st.rerun()

st.caption(
    "SEOForge AI | Admin Task Monitoring | "
    "View and monitor all employee tasks."
)
