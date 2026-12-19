
import streamlit as st
import uuid
import json
import re
from datetime import date

from services.supabase_service import get_supabase_client
from services.gemini_service import generate_text, is_gemini_configured
from services.orchestrator import AGENT_RESPONSIBILITIES


# ==================================================
# PAGE CONFIG
# ==================================================

st.set_page_config(
    page_title="Project Manager - Work Plans",
    page_icon="📋",
    layout="wide"
)

st.title("📋 Work Plans & Task Assignment")
st.caption("Generate, review, edit and assign tasks to AI Employees.")


# ==================================================
# AI EMPLOYEES
# ==================================================

AGENT_NAMES = {
    "AGT-01": "Lead Generator Agent",
    "AGT-03": "Agency Web Developer Agent",
    "AGT-04": "SEO Specialist / Coordinator Agent",
    "AGT-05": "Technical SEO Agent",
    "AGT-06": "SEO Content Strategist & Writer Agent",
    "AGT-07": "Link Building & Digital PR Agent",
    "AGT-08": "AI Search (AEO/GEO) & Local SEO Agent",
}

AVAILABLE_AGENTS = {
    agent_id: name
    for agent_id, name in AGENT_NAMES.items()
    if agent_id in AGENT_RESPONSIBILITIES
}

if not AVAILABLE_AGENTS:
    AVAILABLE_AGENTS = AGENT_NAMES.copy()

PRIORITIES = ["Low", "Medium", "High", "Urgent"]


# ==================================================
# SUPABASE
# ==================================================

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection is not configured.")
    st.stop()


# ==================================================
# SESSION STATE
# ==================================================

DEFAULT_STATE = {
    "generated_work_plan": None,
    "work_plan_client_id": None,
    "work_plan_client_name": None,
    "work_plan_website": None,
    "work_plan_objective": None,
    "work_plan_deadline": None,
    "work_plan_id": None,
    "work_plan_assigned": False,
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def extract_json(response):

    if isinstance(response, dict):
        return response

    if not isinstance(response, str):
        raise ValueError("Invalid Gemini response.")

    cleaned = response.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE
    )

    cleaned = re.sub(r"\s*```$", "", cleaned)

    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("Gemini did not return valid JSON.")

    return json.loads(cleaned[start:end + 1])


def validate_tasks(tasks):

    if not isinstance(tasks, list) or not tasks:
        raise ValueError("No tasks found in work plan.")

    task_ids = set()

    for index, task in enumerate(tasks):

        if not isinstance(task, dict):
            raise ValueError(f"Invalid task at row {index + 1}.")

        task_id = str(
            task.get("task_id") or f"TASK-{index + 1}"
        ).strip()

        title = str(task.get("title", "")).strip()
        description = str(task.get("description", "")).strip()
        agent_id = str(task.get("agent_id", "")).strip()

        if not title:
            raise ValueError(f"{task_id}: Task title is missing.")

        if not description:
            raise ValueError(f"{task_id}: Description is missing.")

        if agent_id not in AVAILABLE_AGENTS:
            raise ValueError(
                f"{task_id}: Please select a valid AI Employee."
            )

        if task_id in task_ids:
            raise ValueError(f"Duplicate task ID: {task_id}")

        task_ids.add(task_id)

        priority = str(task.get("priority", "Medium")).title()

        if priority not in PRIORITIES:
            priority = "Medium"

        dependencies = task.get("depends_on", [])

        if not isinstance(dependencies, list):
            dependencies = []

        task["task_id"] = task_id
        task["title"] = title
        task["description"] = description
        task["agent_id"] = agent_id
        task["priority"] = priority
        task["depends_on"] = [
            str(item) for item in dependencies
        ]

    for task in tasks:

        for dependency in task["depends_on"]:

            if dependency not in task_ids:
                raise ValueError(
                    f"{task['task_id']} depends on unknown task "
                    f"{dependency}."
                )

            if dependency == task["task_id"]:
                raise ValueError(
                    f"{task['task_id']} cannot depend on itself."
                )

    return tasks


def generate_work_plan(client_name, website, objective, deadline):

    employee_list = "\n".join(
        [
            f"{agent_id}: {name}"
            for agent_id, name in AVAILABLE_AGENTS.items()
        ]
    )

    prompt = f"""
You are an expert SEO Project Manager.

Create a detailed SEO work plan for this client.

Client: {client_name}
Website: {website}
Objective: {objective}
Deadline: {deadline}

Available AI Employees:
{employee_list}

Instructions:
1. Assign every task to one suitable AI Employee.
2. Use only the employee IDs listed above.
3. Never use AGT-02.
4. Give each task a unique task_id.
5. Use Low, Medium, High or Urgent priority.
6. Include dependencies where necessary.
7. Make tasks practical and actionable.
8. Return valid JSON only, without Markdown.

JSON format:

{{
    "project_summary": "SEO project summary",
    "tasks": [
        {{
            "task_id": "TASK-01",
            "agent_id": "AGT-04",
            "title": "SEO Audit",
            "description": "Perform a complete SEO audit.",
            "priority": "High",
            "depends_on": []
        }}
    ]
}}
"""

    response = generate_text(prompt)
    result = extract_json(response)

    if "tasks" not in result:
        raise ValueError("Gemini response has no tasks.")

    result["tasks"] = validate_tasks(result["tasks"])

    return result


def editor_records(data):

    if hasattr(data, "to_dict"):
        return data.to_dict("records")

    return list(data)


# ==================================================
# LOAD CLIENTS
# ==================================================

st.subheader("1. Select Client")

try:

    response = (
        supabase
        .table("clients")
        .select("id, company_name, website")
        .order("company_name")
        .execute()
    )

    clients = response.data or []

except Exception as error:

    st.error(f"Could not load clients: {error}")
    st.stop()


if not clients:
    st.warning("Please add a client before creating a work plan.")
    st.stop()


client_options = {
    (
        f"{client.get('company_name', 'Unnamed Client')} "
        f"({client.get('website') or 'No website'})"
    ): client
    for client in clients
}

selected_label = st.selectbox(
    "Choose Client",
    list(client_options.keys())
)

selected_client = client_options[selected_label]

client_id = str(selected_client["id"])
client_name = selected_client.get("company_name", "")
website = selected_client.get("website") or ""


# ==================================================
# PROJECT DETAILS
# ==================================================

st.subheader("2. Project Details")

objective = st.text_area(
    "SEO Project Objective",
    placeholder=(
        "Example: Improve Google rankings, increase organic traffic, "
        "fix technical SEO issues and generate more leads."
    ),
    height=120
)

deadline = st.date_input(
    "Project Deadline",
    value=date.today(),
    min_value=date.today()
)


# ==================================================
# GENERATE PLAN
# ==================================================

st.subheader("3. Generate AI Work Plan")

if not is_gemini_configured():
    st.warning("Gemini is not configured. Check Streamlit Secrets.")

if st.button(
    "✨ Generate Work Plan",
    type="primary",
    use_container_width=True,
    disabled=not is_gemini_configured()
):

    if not objective.strip():

        st.error("Please enter a project objective.")

    else:

        with st.spinner("Gemini is generating the work plan..."):

            try:

                plan = generate_work_plan(
                    client_name,
                    website,
                    objective,
                    str(deadline)
                )

                plan_id = str(uuid.uuid4())
                plan["_work_plan_id"] = plan_id

                st.session_state.generated_work_plan = plan
                st.session_state.work_plan_id = plan_id
                st.session_state.work_plan_client_id = client_id
                st.session_state.work_plan_client_name = client_name
                st.session_state.work_plan_website = website
                st.session_state.work_plan_objective = objective
                st.session_state.work_plan_deadline = str(deadline)
                st.session_state.work_plan_assigned = False

                st.success("Work plan generated successfully!")

            except Exception as error:

                st.error(f"Generation failed: {error}")


# ==================================================
# REVIEW WORK PLAN
# ==================================================

plan = st.session_state.generated_work_plan

if plan:

    st.divider()
    st.subheader("4. Review and Edit Work Plan")

    st.write(
        f"**Client:** {st.session_state.work_plan_client_name}"
    )

    st.write(
        f"**Website:** {st.session_state.work_plan_website or 'Not provided'}"
    )

    st.write(
        f"**Deadline:** {st.session_state.work_plan_deadline}"
    )

    st.write(
        f"**Summary:** {plan.get('project_summary', '')}"
    )

    tasks = plan.get("tasks", [])

    # Prepare rows with both employee ID and employee name.
    editor_rows = []

    for task in tasks:

        agent_id = task.get("agent_id", "")

        if agent_id not in AVAILABLE_AGENTS:
            agent_id = list(AVAILABLE_AGENTS.keys())[0]

        editor_rows.append({
            "task_id": task.get("task_id", ""),
            "employee_id": agent_id,
            "title": task.get("title", ""),
            "description": task.get("description", ""),
            "priority": task.get("priority", "Medium"),
        })

    edited_rows = st.data_editor(
        editor_rows,
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        disabled=["task_id"],
        column_config={
            "task_id": st.column_config.TextColumn(
                "Task ID",
                disabled=True
            ),
            "employee_id": st.column_config.SelectboxColumn(
                "Employee ID",
                options=list(AVAILABLE_AGENTS.keys()),
                required=True
            ),
            "title": st.column_config.TextColumn(
                "Task Title",
                required=True
            ),
            "description": st.column_config.TextColumn(
                "Task Description",
                required=True
            ),
            "priority": st.column_config.SelectboxColumn(
                "Priority",
                options=PRIORITIES,
                required=True
            ),
        },
        key="work_plan_editor"
    )

    # Show the assigned employee name for each edited task.
    st.markdown("### Assigned AI Employees")

    display_rows = editor_records(edited_rows)

    for index, row in enumerate(display_rows):

        selected_agent = row.get("employee_id", "")
        employee_name = AVAILABLE_AGENTS.get(
            selected_agent,
            "Please select an employee"
        )

        st.write(
            f"**{row.get('task_id') or f'TASK-NEW-{index + 1}'}** "
            f"→ `{selected_agent}` — {employee_name}"
        )

    st.caption(
        "Employee ID dropdown change cheythal athinte employee name "
        "ivide automatic aayi update aakum."
    )

    # ==================================================
    # SAVE REVIEWED TASKS
    # ==================================================

    st.divider()

    if st.button(
        "💾 Save Review Changes",
        use_container_width=True
    ):

        try:

            records = editor_records(edited_rows)

            original_tasks = {
                str(task.get("task_id")): task
                for task in tasks
            }

            updated_tasks = []

            for index, row in enumerate(records):

                task_id = str(
                    row.get("task_id") or f"TASK-NEW-{index + 1}"
                ).strip()

                old_task = original_tasks.get(task_id, {})

                updated_tasks.append({
                    "task_id": task_id,
                    "agent_id": row.get("employee_id", ""),
                    "title": row.get("title", ""),
                    "description": row.get("description", ""),
                    "priority": row.get("priority", "Medium"),
                    "depends_on": old_task.get("depends_on", [])
                })

            plan["tasks"] = validate_tasks(updated_tasks)

            st.session_state.generated_work_plan = plan
            st.session_state.work_plan_assigned = False

            st.success("Review changes saved successfully!")
            st.rerun()

        except Exception as error:

            st.error(f"Could not save changes: {error}")

    # ==================================================
    # ASSIGN TASKS
    # ==================================================

    st.divider()
    st.subheader("5. Assign Tasks to AI Employees")

    if st.session_state.work_plan_assigned:

        st.success("This work plan has already been assigned.")

    else:

        st.info(
            "After reviewing and saving your changes, click "
            "Assign All Tasks."
        )

        if st.button(
            "🚀 Assign All Tasks",
            type="primary",
            use_container_width=True
        ):

            try:

                current_plan = st.session_state.generated_work_plan

                current_tasks = validate_tasks(
                    current_plan.get("tasks", [])
                )

                current_client_id = (
                    st.session_state.work_plan_client_id
                )

                work_plan_id = (
                    st.session_state.work_plan_id
                    or current_plan.get("_work_plan_id")
                )

                if not current_client_id:
                    raise ValueError("Client ID is missing.")

                if not work_plan_id:
                    raise ValueError("Work plan ID is missing.")

                # Create stable database task IDs.
                task_id_map = {}

                for task in current_tasks:

                    original_id = str(task["task_id"])

                    task_id_map[original_id] = str(
                        uuid.uuid5(
                            uuid.NAMESPACE_URL,
                            f"{work_plan_id}:{original_id}"
                        )
                    )

                rows_to_insert = []

                for task in current_tasks:

                    original_id = str(task["task_id"])

                    dependencies = [
                        task_id_map[item]
                        for item in task.get("depends_on", [])
                    ]

                    agent_id = task["agent_id"]

                    rows_to_insert.append({
                        "task_id": task_id_map[original_id],
                        "client_id": current_client_id,
                        "agent_id": agent_id,
                        "task_type": "SEO",
                        "title": task["title"],
                        "description": task["description"],
                        "input_payload": {
                            "work_plan_id": work_plan_id,
                            "original_task_id": original_id,
                            "client_name": (
                                st.session_state.work_plan_client_name
                            ),
                            "website": (
                                st.session_state.work_plan_website
                            ),
                            "objective": (
                                st.session_state.work_plan_objective
                            ),
                            "deadline": (
                                st.session_state.work_plan_deadline
                            ),
                            "assigned_employee_name": (
                                AVAILABLE_AGENTS[agent_id]
                            )
                        },
                        "priority": task["priority"],
                        "status": "Planned",
                        "depends_on": dependencies
                    })

                # Check for previously inserted tasks.
                existing_response = (
                    supabase
                    .table("agent_tasks")
                    .select("task_id")
                    .in_(
                        "task_id",
                        list(task_id_map.values())
                    )
                    .execute()
                )

                existing_ids = {
                    str(item["task_id"])
                    for item in (existing_response.data or [])
                }

                new_rows = [
                    row for row in rows_to_insert
                    if row["task_id"] not in existing_ids
                ]

                if not new_rows:

                    st.warning(
                        "These tasks already exist in Supabase."
                    )

                else:

                    insert_response = (
                        supabase
                        .table("agent_tasks")
                        .insert(new_rows)
                        .execute()
                    )

                    inserted_count = len(
                        insert_response.data or []
                    )

                    if inserted_count != len(new_rows):

                        raise ValueError(
                            "Could not verify that all tasks were inserted."
                        )

                    st.session_state.work_plan_assigned = True

                    st.success(
                        f"Successfully assigned {inserted_count} tasks!"
                    )

                    st.info(
                        "Tasks are saved in Supabase with Planned status. "
                        "Automatic AI task execution is not yet connected."
                    )

            except Exception as error:

                st.error(f"Task assignment failed: {error}")


# ==================================================
# RECENT TASKS
# ==================================================

st.divider()
st.subheader("6. Recently Assigned Tasks")

try:

    recent_response = (
        supabase
        .table("agent_tasks")
        .select(
            "task_id, agent_id, title, priority, status, created_at"
        )
        .order("created_at", desc=True)
        .limit(20)
        .execute()
    )

    recent_tasks = recent_response.data or []

    if not recent_tasks:

        st.info("No tasks assigned yet.")

    else:

        for task in recent_tasks:

            agent_id = task.get("agent_id", "")
            employee_name = AVAILABLE_AGENTS.get(
                agent_id,
                AGENT_NAMES.get(agent_id, "Unknown Employee")
            )

            with st.expander(
                f"{task.get('title', 'Untitled')} — "
                f"{task.get('status', 'Unknown')}"
            ):

                st.write(f"**Employee ID:** {agent_id}")
                st.write(f"**Employee Name:** {employee_name}")
                st.write(f"**Priority:** {task.get('priority')}")
                st.write(f"**Status:** {task.get('status')}")
                st.write(f"**Task ID:** {task.get('task_id')}")

except Exception as error:

    st.warning(f"Could not load recent tasks: {error}")
