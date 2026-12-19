
import streamlit as st
import uuid

from services.supabase_service import get_supabase_client


st.set_page_config(
    page_title="Task Assignment",
    page_icon="📝",
    layout="wide"
)

st.title("📝 Task Assignment")
st.caption("Assign tasks to SEOForge AI Employees.")


# SUPABASE CONNECTION

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection is not configured.")
    st.stop()


# AI EMPLOYEES

AI_EMPLOYEES = {
    "AGT-01 - Lead Generator Agent": "AGT-01",
    "AGT-03 - Agency Web Developer Agent": "AGT-03",
    "AGT-04 - SEO Specialist / Coordinator Agent": "AGT-04",
    "AGT-05 - Technical SEO Agent": "AGT-05",
    "AGT-06 - SEO Content Strategist & Writer Agent": "AGT-06",
    "AGT-07 - Link Building & Digital PR Agent": "AGT-07",
    "AGT-08 - AI Search (AEO/GEO) & Local SEO Agent": "AGT-08",
}


# LOAD CLIENTS

try:
    clients_result = (
        supabase.table("clients")
        .select("id, company_name")
        .order("company_name")
        .execute()
    )

    clients = clients_result.data or []

except Exception as e:
    st.error(f"Could not load clients: {e}")
    st.stop()


# TASK ASSIGNMENT FORM

st.subheader("Create New Task")

with st.form("assign_task_form"):

    employee_name = st.selectbox(
        "Select AI Employee",
        list(AI_EMPLOYEES.keys())
    )

    client_options = {
        "No specific client": None
    }

    for client in clients:
        label = (
            f"{client.get('company_name', 'Unnamed Client')} "
            f"({client.get('id')})"
        )
        client_options[label] = str(client["id"])

    selected_client = st.selectbox(
        "Select Client",
        list(client_options.keys())
    )

    task_title = st.text_input(
        "Task Title",
        placeholder="Example: Perform website SEO audit"
    )

    task_type = st.selectbox(
        "Task Type",
        [
            "SEO Audit",
            "Keyword Research",
            "Content Writing",
            "Technical SEO",
            "Website Development",
            "Lead Generation",
            "Link Building",
            "AEO / GEO / Local SEO",
            "Other"
        ]
    )

    description = st.text_area(
        "Task Description",
        placeholder="Explain what the AI Employee needs to do..."
    )

    priority = st.selectbox(
        "Priority",
        ["Low", "Normal", "High", "Urgent"]
    )

    submitted = st.form_submit_button(
        "Assign Task",
        type="primary",
        use_container_width=True
    )


# SAVE TASK

if submitted:

    if not task_title.strip():
        st.error("Please enter a task title.")

    elif not description.strip():
        st.error("Please enter a task description.")

    else:

        task_data = {
            "task_id": str(uuid.uuid4()),
            "client_id": client_options[selected_client],
            "agent_id": AI_EMPLOYEES[employee_name],
            "task_type": task_type,
            "title": task_title.strip(),
            "description": description.strip(),
            "priority": priority,
            "status": "Planned",
            "depends_on": []
        }

        try:

            result = (
                supabase.table("agent_tasks")
                .insert(task_data)
                .execute()
            )

            if result.data:
                st.success(
                    f"Task successfully assigned to {employee_name}!"
                )

                st.info(
                    "Task saved with Planned status. "
                    "Automatic AI Employee execution is not yet implemented."
                )

                st.json(result.data[0])

            else:
                st.error(
                    "Task could not be saved. Please check the database."
                )

        except Exception as e:
            st.error(f"Task assignment failed: {e}")


# RECENT ASSIGNED TASKS

st.divider()
st.subheader("Recently Assigned Tasks")

try:

    result = (
        supabase.table("agent_tasks")
        .select("*")
        .order("created_at", desc=True)
        .limit(20)
        .execute()
    )

    tasks = result.data or []

    if tasks:

        for task in tasks:

            with st.expander(
                f"{task.get('agent_id', 'Agent')} — "
                f"{task.get('title', 'Untitled Task')}"
            ):

                st.write("**Task ID:**", task.get("task_id"))
                st.write("**Task Type:**", task.get("task_type"))
                st.write("**Priority:**", task.get("priority"))
                st.write("**Status:**", task.get("status"))
                st.write("**Description:**", task.get("description"))

    else:
        st.info("No tasks have been assigned yet.")

except Exception as e:
    st.error(f"Could not load tasks: {e}")
