
import streamlit as st
import uuid
import json
import re
from datetime import date

from services.supabase_service import get_supabase_client
from services.gemini_service import generate_text, is_gemini_configured
from services.orchestrator import AGENT_RESPONSIBILITIES, VALID_PRIORITIES


# ==================================================
# PAGE CONFIG
# ==================================================

st.set_page_config(
    page_title="Project Manager - Work Plans",
    page_icon="📋",
    layout="wide"
)

st.title("📋 Work Plans & Task Assignment")
st.caption("Generate, review, edit and assign AI Employee tasks.")


# ==================================================
# DATABASE CONNECTION
# ==================================================

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection is not configured.")
    st.stop()


# ==================================================
# AVAILABLE AI EMPLOYEES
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
    agent_id: AGENT_NAMES[agent_id]
    for agent_id in AGENT_NAMES
    if agent_id in AGENT_RESPONSIBILITIES
}

if not AVAILABLE_AGENTS:
    AVAILABLE_AGENTS = AGENT_NAMES.copy()

PRIORITIES = ["Low", "Medium", "High", "Urgent"]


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
    """Extract JSON from Gemini response."""

    if isinstance(response, dict):
        return response

    if not isinstance(response, str):
        raise ValueError("Gemini returned an invalid response.")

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
        raise ValueError("Gemini response does not contain valid JSON.")

    return json.loads(cleaned[start:end + 1])


def get_agent_name(agent_id):
    return AGENT_NAMES.get(agent_id, "Unknown Agent")


def validate_tasks(tasks):
    """Validate generated work plan tasks."""

    if not isinstance(tasks, list) or not tasks:
        raise ValueError("No tasks were generated.")

    task_ids = set()

    for index, task in enumerate(tasks):
        if not isinstance(task, dict):
            raise ValueError(f"Task {index + 1} is invalid.")

        task_id = str(task.get("task_id", "")).strip()
        title = str(task.get("title", "")).strip()
        description = str(task.get("description", "")).strip()
        agent_id = str(task.get("agent_id", "")).strip()

        if not task_id:
            task_id = f"TASK-{index + 1}"
            task["task_id"] = task_id

        if task_id in task_ids:
            raise ValueError(f"Duplicate task ID: {task_id}")

        task_ids.add(task_id)

        if not title:
            raise ValueError(f"Task {task_id} has no title.")

        if not description:
            raise ValueError(f"Task {task_id} has no description.")

        if agent_id not in AVAILABLE_AGENTS:
            raise ValueError(
                f"Task {task_id} has an invalid AI Employee: {agent_id}"
            )

        priority = str(task.get("priority", "Medium")).title()

        if priority not in PRIORITIES:
            priority = "Medium"

        task["priority"] = priority
        task["agent_id"] = agent_id
        task["title"] = title
        task["description"] = description

        dependencies = task.get("depends_on", [])

        if not isinstance(dependencies, list):
            dependencies = []

        task["depends_on"] = [
            str(item) for item in dependencies
        ]

    for task in tasks:
        for dependency in task["depends_on"]:
            if dependency not in task_ids:
                raise ValueError(
                    f"Task {task['task_id']} depends on "
                    f"unknown task {dependency}."
                )

            if dependency == task["task_id"]:
                raise ValueError(
                    f"Task {task['task_id']} cannot depend on itself."
                )

    return tasks


def generate_plan_with_gemini(
    client_name,
    website,
    objective,
    deadline
):
    """Generate an SEO work plan using Gemini."""

    agent_information = "\n".join(
        [
            f"{agent_id}: {agent_name}"
            for agent_id, agent_name in AVAILABLE_AGENTS.items()
        ]
    )

    prompt = f"""
You are an expert SEO Project Manager.

Create a detailed SEO project work plan.

CLIENT:
{client_name}

WEBSITE:
{website}

PROJECT OBJECTIVE:
{objective}

DEADLINE:
{deadline}

AVAILABLE AI EMPLOYEES:
{agent_information}

Create practical tasks and assign each task to the most suitable
AI Employee.

IMPORTANT:
- Do not create or assign AGT-02.
- Use only the available agent IDs listed above.
- Give every task a unique task_id such as TASK-01.
- Use only Low, Medium, High or Urgent priorities.
- Add dependencies only when genuinely necessary.
- Keep descriptions clear and actionable.
- Return valid JSON only.
- Do not include Markdown code fences.

Required JSON format:

{{
    "project_summary": "Short project summary",
    "tasks": [
        {{
            "task_id": "TASK-01",
            "agent_id": "AGT-04",
            "title": "SEO audit",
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
        raise ValueError("Gemini response does not contain tasks.")

    result["tasks"] = validate_tasks(result["tasks"])

    return result


# ==================================================
# LOAD CLIENTS
# ==================================================

st.subheader("1. Select Client")

try:
    clients_response = (
        supabase
        .table("clients")
        .select("id, company_name, website")
        .order("company_name")
        .execute()
    )

    clients = clients_response.data or []

except Exception as error:
    st.error(f"Could not load clients: {error}")
    st.stop()


if not clients:
    st.warning("No clients found. Please add a client first.")
    st.stop()


client_options = {
    f"{client.get('company_name', 'Unnamed Client')} "
    f"({client.get('website') or 'No website'})": client
    for client in clients
}

selected_client_label = st.selectbox(
    "Choose a client",
    options=list(client_options.keys())
)

selected_client = client_options[selected_client_label]

client_id = str(selected_client["id"])
client_name = selected_client.get("company_name", "")
website = selected_client.get("website", "")


# ==================================================
# PROJECT OBJECTIVE
# ==================================================

st.subheader("2. Project Details")

objective = st.text_area(
    "SEO Project Objective",
    placeholder=(
        "Example: Improve Google rankings, increase organic traffic, "
        "fix technical SEO issues and generate qualified leads."
    ),
    height=120,
    key="objective_input"
)

deadline = st.date_input(
    "Project Deadline",
    value=date.today(),
    min_value=date.today()
)


# ==================================================
# GENERATE WORK PLAN
# ==================================================

st.subheader("3. Generate AI Work Plan")

if not is_gemini_configured():
    st.warning(
        "Gemini API is not configured. Please check Streamlit Secrets."
    )

if st.button(
    "✨ Generate Work Plan",
    type="primary",
    use_container_width=True,
    disabled=not is_gemini_configured()
):

    if not objective.strip():
        st.error("Please enter a project objective.")

    else:
        with st.spinner("Gemini is preparing your SEO work plan..."):

            try:
                plan = generate_plan_with_gemini(
                    client_name=client_name,
                    website=website,
                    objective=objective,
                    deadline=str(deadline)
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
                st.error(f"Work plan generation failed: {error}")


# ==================================================
# DISPLAY AND EDIT GENERATED WORK PLAN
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
        f"**Summary:** {plan.get('project_summary', 'SEO Work Plan')}"
    )

    tasks = plan.get("tasks", [])

    editor_rows = []

    for task in tasks:
        editor_rows.append({
            "task_id": task.get("task_id", ""),
            "agent_id": task.get("agent_id", ""),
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
            "agent_id": st.column_config.SelectboxColumn(
                "AI Employee",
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

    st.caption(
        "You can edit task details, change the assigned AI Employee, "
        "change priority, or add/remove tasks."
    )

    # Keep original dependencies for existing tasks.
    original_tasks = {
        str(task.get("task_id")): task
        for task in tasks
    }

    updated_tasks = []

    for index, row in enumerate(edited_rows):

        task_id = str(row.get("task_id", "")).strip()

        if not task_id:
            task_id = f"TASK-NEW-{index + 1}"

        old_task = original_tasks.get(task_id, {})

        updated_tasks.append({
            "task_id": task_id,
            "agent_id": row.get("agent_id", ""),
            "title": row.get("title", ""),
            "description": row.get("description", ""),
            "priority": row.get("priority", "Medium"),
            "depends_on": old_task.get("depends_on", [])
        })

    # The editor may return edited data. Use it for saving.
    if st.button("💾 Save Review Changes", use_container_width=True):

        try:
            plan["tasks"] = validate_tasks(updated_tasks)
            st.session_state.generated_work_plan = plan
            st.session_state.work_plan_assigned = False
            st.success("Your changes have been saved.")

        except Exception as error:
            st.error(f"Please correct the tasks: {error}")

    st.divider()

    # ==================================================
    # ASSIGN ALL TASKS
    # ==================================================

    st.subheader("5. Assign Tasks to AI Employees")

    if st.session_state.work_plan_assigned:
        st.success("This work plan has already been assigned.")

    else:

        st.info(
            "Review all tasks before assigning. "
            "Tasks will be saved in Supabase with Planned status."
        )

        if st.button(
            "🚀 Assign All Tasks",
            type="primary",
            use_container_width=True
        ):

            try:
                current_plan = st.session_state.generated_work_plan

                if not current_plan:
                    raise ValueError("No generated work plan found.")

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

                    stable_id = str(
                        uuid.uuid5(
                            uuid.NAMESPACE_URL,
                            f"{work_plan_id}:{original_id}"
                        )
                    )

                    task_id_map[original_id] = stable_id

                rows_to_insert = []

                for task in current_tasks:

                    original_id = str(task["task_id"])

                    mapped_dependencies = [
                        task_id_map[dependency]
                        for dependency in task.get("depends_on", [])
                    ]

                    agent_id = str(task["agent_id"])

                    task_row = {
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
                        },
                        "priority": task["priority"],
                        "status": "Planned",
                        "depends_on": mapped_dependencies,
                    }

                    rows_to_insert.append(task_row)

                # Prevent duplicate assignment.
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
                    str(row["task_id"])
                    for row in (existing_response.data or [])
                }

                new_rows = [
                    row for row in rows_to_insert
                    if row["task_id"] not in existing_ids
                ]

                if not new_rows:

                    st.warning(
                        "These tasks already exist in the database. "
                        "No duplicate tasks were inserted."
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
                            "Not all tasks were confirmed as inserted."
                        )

                    st.session_state.work_plan_assigned = True

                    st.success(
                        f"Successfully assigned {inserted_count} tasks!"
                    )

                    st.info(
                        "Tasks are saved with Planned status. "
                        "An AI task execution worker is still required "
                        "to execute them automatically."
                    )

            except Exception as error:
                st.error(f"Task assignment failed: {error}")


# ==================================================
# EXISTING TASKS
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

    if recent_tasks:

        for task in recent_tasks:

            agent_name = get_agent_name(
                task.get("agent_id", "")
            )

            with st.expander(
                f"{task.get('title', 'Untitled Task')} "
                f"— {task.get('status', 'Unknown')}"
            ):

                st.write(f"**AI Employee:** {agent_name}")
                st.write(f"**Agent ID:** {task.get('agent_id')}")
                st.write(f"**Priority:** {task.get('priority')}")
                st.write(f"**Status:** {task.get('status')}")
                st.write(f"**Task ID:** {task.get('task_id')}")

    else:
        st.info("No tasks have been assigned yet.")

except Exception as error:
    st.warning(f"Could not load recent tasks: {error}")
