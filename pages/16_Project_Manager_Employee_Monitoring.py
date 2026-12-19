
import streamlit as st
import pandas as pd
from datetime import datetime, timezone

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


# ACCESS CONTROL

user = st.session_state.get("user", {})

if user.get("role") not in ["project_manager", "admin"]:
    st.error("Access denied. Manager access only.")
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
    if str(task.get("status", "")).lower()
    in ["planned", "pending"]
)

running_tasks = sum(
    1 for task in tasks
    if str(task.get("status", "")).lower()
    in ["in progress", "in_progress"]
)

completed_tasks = sum(
    1 for task in tasks
    if str(task.get("status", "")).lower()
    in ["completed", "done"]
)

failed_tasks = sum(
    1 for task in tasks
    if str(task.get("status", "")).lower() == "failed"
)


cols = st.columns(5)

cols[0].metric("Total Tasks", total_tasks)
cols[1].metric("Pending", pending_tasks)
cols[2].metric("In Progress", running_tasks)
cols[3].metric("Completed", completed_tasks)
cols[4].metric("Failed", failed_tasks)


st.divider()


# MANUAL TASK STATUS UPDATE - MANAGER ONLY

st.subheader("✏️ Manual Task Status Update")

if tasks:

    employee_options = sorted(set(
        task.get("agent_id")
        for task in tasks
        if task.get("agent_id")
    ))

    selected_update_employee = st.selectbox(
        "Select Employee",
        employee_options,
        format_func=lambda x: f"{x} - {EMPLOYEES.get(x, 'Employee')}",
        key="update_employee"
    )

    employee_tasks = [
        task for task in tasks
        if task.get("agent_id") == selected_update_employee
    ]

    if employee_tasks:

        selected_task = st.selectbox(
            "Select Assigned Task",
            employee_tasks,
            format_func=lambda x: (
                f"{x.get('title', 'Untitled')} "
                f"({x.get('status', 'Pending')})"
            ),
            key="update_task"
        )

        status_options = [
            "Pending",
            "In Progress",
            "Completed",
            "Failed"
        ]

        current_status = str(
            selected_task.get("status") or "Pending"
        ).lower().replace("_", " ")

        status_map = {
            "planned": "Pending",
            "pending": "Pending",
            "in progress": "In Progress",
            "completed": "Completed",
            "done": "Completed",
            "failed": "Failed"
        }

        default_status = status_map.get(
            current_status, "Pending"
        )

        selected_new_status = st.selectbox(
            "Update Task Status",
            status_options,
            index=status_options.index(default_status),
            key="new_task_status"
        )

        if st.button(
            "💾 Save Task Status",
            type="primary",
            use_container_width=True
        ):

            update_data = {
                "status": selected_new_status
            }

            now = datetime.now(timezone.utc).isoformat()

            if selected_new_status == "In Progress":
                update_data["started_at"] = now

            elif selected_new_status == "Completed":
                update_data["completed_at"] = now

            elif selected_new_status in ["Pending", "Failed"]:
                update_data["completed_at"] = None

            try:

                supabase.table("agent_tasks").update(
                    update_data
                ).eq(
                    "task_id",
                    selected_task["task_id"]
                ).execute()

                st.success("Task status updated successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Could not update task: {e}")

else:
    st.info("No tasks available for updating.")


st.divider()


# EMPLOYEE FILTER

st.subheader("Employee Task Monitoring")

employee_filter_options = [
    "All Employees"
] + list(EMPLOYEES.keys())

selected_employee = st.selectbox(
    "Filter by AI Employee",
    employee_filter_options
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

    if selected_status == "Pending":
        filtered_tasks = [
            task for task in filtered_tasks
            if str(task.get("status", "")).lower()
            in ["planned", "pending"]
        ]
    else:
        filtered_tasks = [
            task for task in filtered_tasks
            if str(task.get("status", "")).lower()
            == selected_status.lower()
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
            if str(task.get("status", "")).lower()
            in ["planned", "pending"]
        ),
        "In Progress": sum(
            1 for task in employee_tasks
            if str(task.get("status", "")).lower()
            in ["in progress", "in_progress"]
        ),
        "Completed": sum(
            1 for task in employee_tasks
            if str(task.get("status", "")).lower()
            in ["completed", "done"]
        ),
        "Failed": sum(
            1 for task in employee_tasks
            if str(task.get("status", "")).lower() == "failed"
        )
    })


if summary_rows:

    st.dataframe(
        pd.DataFrame(summary_rows),
        use_container_width=True,
        hide_index=True
    )


st.caption(
    "Task statuses are stored in Supabase. "
    "Manual updates are available to Admin and Project Manager."
)


if st.button("🔄 Refresh Monitoring", use_container_width=True):
    st.rerun()
