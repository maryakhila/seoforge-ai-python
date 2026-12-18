
import streamlit as st
import pandas as pd

from services.supabase_service import get_supabase_client

st.title("📊 Reports & Analytics")
st.caption("Agency performance and AI employee reports.")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection not configured.")
    st.stop()


AGENTS = {
    "AGT-01": "Lead Generator",
    "AGT-02": "Project Manager & Proposal",
    "AGT-03": "Agency Web Developer",
    "AGT-04": "SEO Specialist / Coordinator",
    "AGT-05": "Technical SEO",
    "AGT-06": "SEO Content Strategist & Writer",
    "AGT-07": "Link Building & Digital PR",
    "AGT-08": "AI Search (AEO/GEO) & Local",
}


def fetch_data(table):
    result = supabase.table(table).select("*").execute()
    return result.data or []


def normalize_status(value):
    value = (value or "").strip().lower()

    if value in ["completed", "done", "finished"]:
        return "Finished"

    if value in ["in progress", "in_progress"]:
        return "In Progress"

    return "Pending"


# LOAD DATABASE DATA

try:
    tasks = fetch_data("agent_tasks")
    clients = fetch_data("clients")
    leads = fetch_data("leads")
    projects = fetch_data("projects")
except Exception as e:
    st.error(f"Could not load reports: {e}")
    st.stop()


# DATE FILTER

st.subheader("📅 Report Period")

date_filter = st.selectbox(
    "Select Report Period",
    [
        "All Time",
        "Last 30 Days",
        "Last 7 Days"
    ]
)

if date_filter != "All Time":
    from datetime import datetime, timedelta, timezone

    days = 30 if date_filter == "Last 30 Days" else 7
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    filtered_tasks = []

    for task in tasks:
        created = task.get("created_at")

        if not created:
            continue

        try:
            created_date = datetime.fromisoformat(
                created.replace("Z", "+00:00")
            )

            if created_date >= cutoff:
                filtered_tasks.append(task)

        except (ValueError, TypeError):
            continue

    tasks = filtered_tasks


st.divider()


# TASK METRICS

finished = [
    t for t in tasks
    if normalize_status(t.get("status")) == "Finished"
]

in_progress = [
    t for t in tasks
    if normalize_status(t.get("status")) == "In Progress"
]

pending = [
    t for t in tasks
    if normalize_status(t.get("status")) == "Pending"
]


st.subheader("📌 Agency Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Clients", len(clients))
c2.metric("Total Leads", len(leads))
c3.metric("Total Projects", len(projects))
c4.metric("Total Tasks", len(tasks))


st.subheader("🗂️ Task Performance")

c1, c2, c3 = st.columns(3)

c1.metric("Finished Tasks", len(finished))
c2.metric("In Progress", len(in_progress))
c3.metric("Pending Tasks", len(pending))


st.divider()


# TASK STATUS CHART

st.subheader("📈 Task Status Distribution")

task_chart_data = pd.DataFrame({
    "Status": ["Finished", "In Progress", "Pending"],
    "Tasks": [
        len(finished),
        len(in_progress),
        len(pending)
    ]
})

st.bar_chart(
    task_chart_data,
    x="Status",
    y="Tasks"
)


st.divider()


# EMPLOYEE PERFORMANCE

st.subheader("🤖 AI Employee Performance")

employee_rows = []

for agent_id, agent_name in AGENTS.items():

    agent_tasks = [
        t for t in tasks
        if t.get("agent_id") == agent_id
    ]

    agent_finished = sum(
        1 for t in agent_tasks
        if normalize_status(t.get("status")) == "Finished"
    )

    agent_in_progress = sum(
        1 for t in agent_tasks
        if normalize_status(t.get("status")) == "In Progress"
    )

    agent_pending = sum(
        1 for t in agent_tasks
        if normalize_status(t.get("status")) == "Pending"
    )

    employee_rows.append({
        "Agent ID": agent_id,
        "Employee": agent_name,
        "Total Tasks": len(agent_tasks),
        "Finished": agent_finished,
        "In Progress": agent_in_progress,
        "Pending": agent_pending
    })


employee_df = pd.DataFrame(employee_rows)

st.dataframe(
    employee_df,
    use_container_width=True,
    hide_index=True
)


st.subheader("📊 Employee Task Completion")

employee_chart = employee_df[
    ["Employee", "Finished"]
].set_index("Employee")

st.bar_chart(employee_chart)


st.divider()


# LEAD REPORT

st.subheader("🎯 Lead Performance")

lead_statuses = {}

for lead in leads:
    status = lead.get("status") or "Unknown"
    lead_statuses[status] = lead_statuses.get(status, 0) + 1

lead_df = pd.DataFrame(
    list(lead_statuses.items()),
    columns=["Lead Status", "Count"]
)

if not lead_df.empty:
    st.dataframe(
        lead_df,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No lead records available.")


st.divider()


# CLIENT REPORT

st.subheader("👥 Client Performance")

client_statuses = {}

for client in clients:
    status = client.get("status") or "Unknown"
    client_statuses[status] = client_statuses.get(status, 0) + 1

client_df = pd.DataFrame(
    list(client_statuses.items()),
    columns=["Client Status", "Count"]
)

if not client_df.empty:
    st.dataframe(
        client_df,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No client records available.")


st.divider()


# PROJECT REPORT

st.subheader("📁 Project Performance")

project_statuses = {}

for project in projects:
    status = project.get("status") or "Unknown"
    project_statuses[status] = project_statuses.get(status, 0) + 1

project_df = pd.DataFrame(
    list(project_statuses.items()),
    columns=["Project Status", "Count"]
)

if not project_df.empty:
    st.dataframe(
        project_df,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No project records available.")


st.divider()

if st.button("🔄 Refresh Reports"):
    st.rerun()

st.caption(
    "SEOForge AI | Reports & Analytics | "
    "Data retrieved from Supabase."
)
