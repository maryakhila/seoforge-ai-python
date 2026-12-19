
import streamlit as st
import pandas as pd

from services.supabase_service import get_supabase_client


st.set_page_config(
    page_title="AI Employee Monitoring",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 AI Employee Monitoring")
st.caption("Monitor assigned tasks and employee progress.")


# DATABASE CONNECTION

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection is not configured.")
    st.stop()


# EMPLOYEE DETAILS

EMPLOYEES = {
    "AGT-01": "Lead Generator Agent",
    "AGT-03": "Agency Web Developer Agent",
    "AGT-04": "SEO Specialist / Coordinator Agent",
    "AGT-05": "Technical SEO Agent",
    "AGT-06": "SEO Content Strategist & Writer Agent",
    "AGT-07": "Link Building & Digital PR Agent",
    "AGT-08": "AI Search (AEO/GEO) & Local SEO Agent"
}


# LOAD TASKS

def load_tasks():

    result = (
        supabase.table("agent_tasks")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )

    return result.data or []


try:
    tasks = load_tasks()

except Exception as e:
    st.error(f"Could not load tasks: {e}")
    st.stop()


# METRICS

total_tasks = len(tasks)

pending_tasks = sum(
    1 for task in tasks
    if task.get("status") in ["Planned", "Pending"]
)

running_tasks = sum(
    1 for task in tasks
    if task.get("status") == "In Progress"
)

completed_tasks = sum(
    1 for task in tasks
    if task.get("status") in ["Completed", "Done"]
)

failed_tasks = sum(
    1 for task in tasks
    if task.get("status") == "Failed"
)


cols = st.columns(5)

cols[0].metric("Total Tasks", total_tasks)
cols[1].metric("Pending", pending_tasks)
cols[2].metric("In Progress", running_tasks)
cols[3].metric("Completed", completed_tasks)
cols[4].metric("Failed", failed_tasks)


st.divider()


# EMPLOYEE FILTER

st.subheader("Employee Task Monitoring")

employee_options = [
    "All Employees"
] + list(EMPLOYEES.keys())

selected_employee = st.selectbox(
    "Filter by AI Employee",
    employee_options
)

status_options = [
    "All Statuses",
    "Planned",
    "Pending",
    "In Progress",
    "Completed",
    "Done",
    "Failed"
]

selected_status = st.selectbox(
    "Filter by Task Status",
    status_options
)


filtered_tasks = tasks

if selected_employee != "All Employees":

    filtered_tasks = [
        task for task in filtered_tasks
        if task.get("agent_id") == selected_employee
    ]

if selected_status != "All Statuses":

    filtered_tasks = [
        task for task in filtered_tasks
        if task.get("status") == selected_status
    ]


st.write(f"Showing {len(filtered_tasks)} task(s)")


# TASK DETAILS

if filtered_tasks:

    for task in filtered_tasks:

        agent_id = task.get("agent_id", "Unknown")

        employee_name = EMPLOYEES.get(
            agent_id,
            "Unknown Employee"
        )

        with st.expander(
            f"{agent_id} - {employee_name} | "
            f"{task.get('title', 'Untitled Task')}"
        ):

            col1, col2 = st.columns(2)

            with col1:

                st.write("**Task ID:**", task.get("task_id"))
                st.write("**Status:**", task.get("status"))
                st.write("**Priority:**", task.get("priority"))
                st.write("**Task Type:**", task.get("task_type"))

            with col2:

                st.write("**Client ID:**", task.get("client_id"))
                st.write("**Created:**", task.get("created_at"))
                st.write("**Started:**", task.get("started_at"))
                st.write("**Completed:**", task.get("completed_at"))

            st.write("**Description:**")
            st.write(task.get("description") or "No description")

            st.write("**Output Summary:**")
            st.write(
                task.get("output_summary") or "No output available yet."
            )

            if task.get("output_payload"):
                st.write("**Output Details:**")
                st.json(task["output_payload"])

else:

    st.info("No tasks match the selected filters.")


st.divider()


# EMPLOYEE SUMMARY

st.subheader("Employee Summary")

summary_rows = []

for agent_id, employee_name in EMPLOYEES.items():

    employee_tasks = [
        task for task in tasks
        if task.get("agent_id") == agent_id
    ]

    summary_rows.append({
        "Agent ID": agent_id,
        "Employee": employee_name,
        "Total Tasks": len(employee_tasks),
        "Pending": sum(
            1 for task in employee_tasks
            if task.get("status") in ["Planned", "Pending"]
        ),
        "In Progress": sum(
            1 for task in employee_tasks
            if task.get("status") == "In Progress"
        ),
        "Completed": sum(
            1 for task in employee_tasks
            if task.get("status") in ["Completed", "Done"]
        )
    })


if summary_rows:

    st.dataframe(
        pd.DataFrame(summary_rows),
        use_container_width=True,
        hide_index=True
    )


st.caption(
    "Monitoring currently reads task records from Supabase. "
    "Live AI execution and automatic progress updates are not yet implemented."
)

if st.button("Refresh Monitoring", use_container_width=True):
    st.rerun()
