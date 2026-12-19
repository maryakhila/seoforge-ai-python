
import streamlit as st
import uuid
import re
from datetime import date

from services.supabase_service import get_supabase_client
from services.orchestrator import (
    create_work_plan,
    AGENT_RESPONSIBILITIES,
    VALID_PRIORITIES
)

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
    "work_plan_assignment_message": None,
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ==================================================
# EMPLOYEE NAMES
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

# ==================================================
# NORMALIZE AI EMPLOYEE ID
# ==================================================

def normalize_agent_id(owner):

    if owner is None:
        return None

    owner = str(owner).strip()

    if not owner:
        return None

    valid_agents = AGENT_RESPONSIBILITIES

    # Direct ID: AGT-06
    if owner in valid_agents:
        return owner

    # ID with employee name:
    # AGT-06 - SEO Content Writer
    match = re.search(r"AGT-\d+", owner.upper())

    if match:
        agent_id = match.group(0)

        if agent_id in valid_agents:
            return agent_id

    # Exact employee name matching
    normalized_name = owner.lower().strip()

    for agent_id, agent_name in AGENT_NAMES.items():

        if agent_id not in valid_agents:
            continue

        if normalized_name == agent_name.lower().strip():
            return agent_id

    # Partial employee name matching
    for agent_id, agent_name in AGENT_NAMES.items():

        if agent_id not in valid_agents:
            continue

        if (
            normalized_name in agent_name.lower()
            or agent_name.lower() in normalized_name
        ):
            return agent_id

    return None


def get_agent_name(agent_id):

    return AGENT_NAMES.get(
        agent_id,
        "Unknown / Unassigned Employee"
    )


# ==================================================
# LOAD CLIENTS
# ==================================================

def get_clients():

    try:

        result = (
            supabase.table("clients")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        return result.data or []

    except Exception as error:

        st.error(f"Could not load clients: {error}")
        return []


clients = get_clients()

# ==================================================
# VALIDATE TASKS
# ==================================================

def validate_tasks(tasks):

    if not tasks:
        return "There are no tasks in this work plan."

    task_ids = set()

    for task in tasks:

        task_id = str(task.get("task_id", "")).strip()

        if not task_id or task_id in task_ids:
            return "Task IDs must be unique and cannot be empty."

        task_ids.add(task_id)

        if not str(task.get("title", "")).strip():
            return f"{task_id}: Task title is required."

        if not str(task.get("description", "")).strip():
            return f"{task_id}: Task description is required."

        # Normalize employee ID before validation.
        normalized_owner = normalize_agent_id(
            task.get("owner")
        )

        if not normalized_owner:
            return (
                f"{task_id}: Select a valid AI Employee "
                "from the employee dropdown."
            )

        task["owner"] = normalized_owner

        if task.get("priority") not in VALID_PRIORITIES:
            return f"{task_id}: Invalid priority."

        dependencies = task.get("depends_on", [])

        if not isinstance(dependencies, list):
            return f"{task_id}: Invalid dependencies."

        if task_id in dependencies:
            return f"{task_id}: A task cannot depend on itself."

        if len(dependencies) != len(set(dependencies)):
            return f"{task_id}: Duplicate dependencies are not allowed."

    # Check dependency references.
    for task in tasks:

        for dependency in task.get("depends_on", []):

            if dependency not in task_ids:
                return (
                    f"{task['task_id']}: "
                    f"Unknown dependency {dependency}."
                )

    # Check circular dependencies.
    dependency_map = {
        task["task_id"]: task.get("depends_on", [])
        for task in tasks
    }

    visited = set()
    active = set()

    def visit(task_id):

        if task_id in active:
            raise ValueError("Circular dependencies detected.")

        if task_id in visited:
            return

        active.add(task_id)

        for dependency in dependency_map[task_id]:
            visit(dependency)

        active.remove(task_id)
        visited.add(task_id)

    try:

        for task_id in dependency_map:
            visit(task_id)

    except ValueError as error:
        return str(error)

    return None


# ==================================================
# ASSIGN ALL APPROVED TASKS
# ==================================================

def assign_all_tasks():

    plan = st.session_state.generated_work_plan

    if not isinstance(plan, dict):
        raise ValueError("No generated work plan found.")

    tasks = plan.get("tasks", [])

    validation_error = validate_tasks(tasks)

    if validation_error:
        raise ValueError(validation_error)

    client_id = st.session_state.work_plan_client_id
   work_plan_id = st.session_state.get("work_plan_id")

if not client_id:
    raise ValueError("Client ID is missing.")

# Automatically create an ID if it is missing.
if not work_plan_id:

    work_plan_id = str(uuid.uuid4())

    st.session_state.work_plan_id = work_plan_id

    st.warning(
        "A new Work Plan ID was generated automatically."
    )

    # Create stable database task IDs.
    task_id_map = {}

    for task in tasks:

        original_id = task["task_id"]

        task_id_map[original_id] = str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"SEOForge:{work_plan_id}:{original_id}"
            )
        )

    rows = []

    for task in tasks:

        database_task_id = task_id_map[task["task_id"]]

        database_dependencies = [
            task_id_map[dependency]
            for dependency in task.get("depends_on", [])
        ]

        rows.append({

            "task_id": database_task_id,

            "client_id": str(client_id),

            "agent_id": normalize_agent_id(task["owner"]),

            "task_type": "SEO project task",

            "title": task["title"],

            "description": task["description"],

            "input_payload": {
                "work_plan_id": work_plan_id,
                "original_task_id": task["task_id"],
                "client": st.session_state.work_plan_client_name,
                "website": st.session_state.work_plan_website,
                "objective": st.session_state.work_plan_objective,
                "deadline": st.session_state.work_plan_deadline,
                "project_summary": plan.get("project_summary", "")
            },

            "priority": task["priority"],

            "status": "Planned",

            "depends_on": database_dependencies
        })

    # Prevent duplicate assignment on retry.
    existing = (
        supabase.table("agent_tasks")
        .select("task_id")
        .in_("task_id", list(task_id_map.values()))
        .execute()
    )

    if existing.data:

        raise ValueError(
            "Some tasks from this work plan have already been assigned. "
            "Duplicate assignment was prevented."
        )

    # Insert all tasks.
    result = (
        supabase.table("agent_tasks")
        .insert(rows)
        .execute()
    )

    if not result.data or len(result.data) != len(rows):

        raise RuntimeError(
            "Could not confirm that all tasks were saved."
        )

    return len(result.data)


# ==================================================
# TABS
# ==================================================

tab1, tab2 = st.tabs([
    "Generate & Review Work Plan",
    "Saved Tasks"
])

# ==================================================
# TAB 1 - GENERATE WORK PLAN
# ==================================================

with tab1:

    st.subheader("Create New Work Plan")

    if not clients:

        st.warning(
            "No clients found. Add a client from Admin dashboard first."
        )

    else:

        client_options = {
            (
                f"{client.get('company_name', 'Unnamed Client')} "
                f"({client.get('id')})"
            ): client
            for client in clients
        }

        selected_client_name = st.selectbox(
            "Select Client",
            list(client_options.keys())
        )

        selected_client = client_options[selected_client_name]

        website = st.text_input(
            "Client Website",
            value=selected_client.get("website") or ""
        )

        objective = st.text_area(
            "Project Objective",
            placeholder=(
                "Example: Improve organic traffic, "
                "technical SEO and local search visibility."
            ),
            height=120
        )

        deadline = st.date_input(
            "Project Deadline",
            value=date.today()
        )

        if st.button(
            "✨ Generate Work Plan",
            type="primary",
            use_container_width=True
        ):

            if not website.strip() or not objective.strip():

                st.error(
                    "Please enter the website and project objective."
                )

            else:

                with st.spinner(
                    "Gemini is preparing your work plan..."
                ):

                    try:

                        plan = create_work_plan(
                            client=selected_client.get("company_name"),
                            website=website,
                            objective=objective,
                            deadline=str(deadline)
                        )

                        if not isinstance(plan, dict):
                            raise ValueError(
                                "Gemini returned an invalid work plan."
                            )

                        if not isinstance(plan.get("tasks"), list):
                            raise ValueError(
                                "Generated work plan has no valid task list."
                            )

                        # Normalize every generated employee ID.
                        # Unknown IDs become None so they can be
                        # manually assigned using the dropdown.
                        for task in plan["tasks"]:

                            task["owner"] = normalize_agent_id(
                                task.get("owner")
                            )

                        st.session_state.generated_work_plan = plan

                        st.session_state.work_plan_client_id = str(
                            selected_client.get("id")
                        )

                        st.session_state.work_plan_client_name = (
                            selected_client.get("company_name")
                        )

                        st.session_state.work_plan_website = website

                        st.session_state.work_plan_objective = objective

                        st.session_state.work_plan_deadline = str(deadline)

                        st.session_state.work_plan_id = str(uuid.uuid4())

                        st.session_state.work_plan_assigned = False

                        st.session_state.work_plan_assignment_message = None

                        st.success(
                            "Work plan generated! Review and edit every task below."
                        )

                    except Exception as error:

                        st.error(
                            f"Work plan generation failed: {error}"
                        )

    # ==================================================
    # GENERATED PLAN REVIEW
    # ==================================================

    plan = st.session_state.generated_work_plan

    if isinstance(plan, dict):

        st.divider()

        st.header("Generated Work Plan")

        st.write(
            f"**Client:** {st.session_state.work_plan_client_name}"
        )

        st.write(
            f"**Website:** {st.session_state.work_plan_website}"
        )

        st.write(
            f"**Deadline:** {st.session_state.work_plan_deadline}"
        )

        st.text_area(
            "Project Summary",
            value=plan.get("project_summary", ""),
            disabled=True,
            key="work_plan_summary"
        )

        tasks = plan.get("tasks", [])

        # ==================================================
        # EMPLOYEE ASSIGNMENT SUMMARY
        # ==================================================

        st.subheader("Employee Assignment Overview")

        agent_counts = {}

        unassigned_count = 0

        for task in tasks:

            agent_id = normalize_agent_id(
                task.get("owner")
            )

            if agent_id:

                agent_counts[agent_id] = (
                    agent_counts.get(agent_id, 0) + 1
                )

            else:
                unassigned_count += 1

        for agent_id, count in agent_counts.items():

            st.write(
                f"- {agent_id} - {get_agent_name(agent_id)}: {count} tasks"
            )

        if unassigned_count:

            st.warning(
                f"{unassigned_count} task(s) need an AI Employee assignment."
            )

        # ==================================================
        # EDIT EVERY TASK
        # ==================================================

        st.divider()

        st.subheader("Review & Edit Tasks")

        employee_options = list(AGENT_RESPONSIBILITIES.keys())

        for task in list(tasks):

            task_id = str(task.get("task_id", "UNKNOWN"))

            current_owner = normalize_agent_id(
                task.get("owner")
            )

            if current_owner:
                employee_label = (
                    f"{current_owner} - {get_agent_name(current_owner)}"
                )
            else:
                employee_label = "Needs employee assignment"

            with st.expander(
                f"{task_id} | {task.get('title', 'Untitled')} | {employee_label}",
                expanded=(current_owner is None)
            ):

                with st.form(
                    key=f"edit_task_{st.session_state.work_plan_id}_{task_id}"
                ):

                    title = st.text_input(
                        "Task Title",
                        value=task.get("title", "")
                    )

                    description = st.text_area(
                        "Task Description",
                        value=task.get("description", ""),
                        height=120
                    )

                    current_index = (
                        employee_options.index(current_owner)
                        if current_owner in employee_options
                        else 0
                    )

                    employee = st.selectbox(
                        "Assigned AI Employee",
                        employee_options,
                        index=current_index,
                        format_func=lambda value: (
                            f"{value} - {get_agent_name(value)}"
                        )
                    )

                    current_priority = task.get("priority", "Medium")

                    if current_priority not in VALID_PRIORITIES:
                        current_priority = VALID_PRIORITIES[0]

                    priority = st.selectbox(
                        "Priority",
                        VALID_PRIORITIES,
                        index=VALID_PRIORITIES.index(current_priority)
                    )

                    dependency_options = [
                        item["task_id"]
                        for item in tasks
                        if item.get("task_id") != task_id
                    ]

                    dependencies = st.multiselect(
                        "Depends On",
                        dependency_options,
                        default=[
                            item for item in task.get("depends_on", [])
                            if item in dependency_options
                        ]
                    )

                    save_task = st.form_submit_button(
                        "Save Task Changes",
                        use_container_width=True
                    )

                    if save_task:

                        task["title"] = title.strip()

                        task["description"] = description.strip()

                        task["owner"] = employee

                        task["priority"] = priority

                        task["depends_on"] = dependencies

                        st.session_state.generated_work_plan = plan

                        st.success("Task updated successfully.")

                        st.rerun()

                if st.button(
                    "🗑️ Delete Task",
                    key=f"delete_{st.session_state.work_plan_id}_{task_id}"
                ):

                    plan["tasks"] = [
                        item for item in plan["tasks"]
                        if item.get("task_id") != task_id
                    ]

                    # Remove deleted task from dependencies.
                    for item in plan["tasks"]:

                        item["depends_on"] = [
                            dependency
                            for dependency in item.get("depends_on", [])
                            if dependency != task_id
                        ]

                    st.session_state.generated_work_plan = plan

                    st.rerun()

        # ==================================================
        # ADD NEW TASK
        # ==================================================

        st.divider()

        st.subheader("➕ Add New Task")

        with st.form("add_new_work_plan_task"):

            new_title = st.text_input("New Task Title")

            new_description = st.text_area(
                "New Task Description"
            )

            new_agent = st.selectbox(
                "Assign To",
                employee_options,
                format_func=lambda value: (
                    f"{value} - {get_agent_name(value)}"
                )
            )

            new_priority = st.selectbox(
                "New Task Priority",
                VALID_PRIORITIES,
                index=1 if len(VALID_PRIORITIES) > 1 else 0
            )

            add_task = st.form_submit_button(
                "Add Task",
                use_container_width=True
            )

            if add_task:

                if not new_title.strip() or not new_description.strip():

                    st.error(
                        "Enter both task title and description."
                    )

                else:

                    existing_numbers = []

                    for item in tasks:

                        match = re.search(
                            r"(\d+)$",
                            str(item.get("task_id", ""))
                        )

                        if match:
                            existing_numbers.append(
                                int(match.group(1))
                            )

                    next_number = max(existing_numbers, default=0) + 1

                    new_task = {
                        "task_id": f"T{next_number:03d}",
                        "title": new_title.strip(),
                        "description": new_description.strip(),
                        "owner": new_agent,
                        "priority": new_priority,
                        "depends_on": [],
                        "status": "Planned"
                    }

                    plan["tasks"].append(new_task)

                    st.session_state.generated_work_plan = plan

                    st.success("New task added.")

                    st.rerun()

        # ==================================================
        # FINAL REVIEW & ASSIGNMENT
        # ==================================================

        st.divider()

        st.header("Final Review & Assignment")

        tasks = plan.get("tasks", [])

        st.metric("Total Tasks", len(tasks))

        validation_error = validate_tasks(tasks)

        if validation_error:

            st.error(validation_error)

        elif st.session_state.work_plan_assigned:

            st.success(
                st.session_state.work_plan_assignment_message
                or "This work plan has already been assigned."
            )

        else:

            st.success(
                "All tasks have valid employee assignments."
            )

            st.warning(
                "Review all tasks carefully. Clicking below "
                "will save the reviewed tasks to Supabase."
            )

            if st.button(
                "🚀 Approve & Assign All Tasks",
                type="primary",
                use_container_width=True,
                disabled=not tasks
            ):

                try:

                    with st.spinner(
                        "Assigning all tasks to AI Employees..."
                    ):

                        saved_count = assign_all_tasks()

                    st.session_state.work_plan_assigned = True

                    st.session_state.work_plan_assignment_message = (
                        f"Successfully assigned {saved_count} tasks!"
                    )

                    st.success(
                        f"Successfully assigned {saved_count} tasks!"
                    )

                    st.info(
                        "All tasks are saved with Planned status. "
                        "Automatic AI Employee execution is not yet implemented."
                    )

                except Exception as error:

                    st.error(
                        f"Task assignment failed: {error}"
                    )


# ==================================================
# TAB 2 - SAVED TASKS
# ==================================================

with tab2:

    st.subheader("Saved AI Employee Tasks")

    try:

        result = (
            supabase.table("agent_tasks")
            .select("*")
            .order("created_at", desc=True)
            .limit(100)
            .execute()
        )

        saved_tasks = result.data or []

        if saved_tasks:

            st.write(
                f"Showing {len(saved_tasks)} recent tasks."
            )

            status_filter = st.selectbox(
                "Filter by Status",
                [
                    "All",
                    "Planned",
                    "Pending",
                    "In Progress",
                    "Completed",
                    "Failed"
                ]
            )

            if status_filter != "All":

                saved_tasks = [
                    task for task in saved_tasks
                    if task.get("status") == status_filter
                ]

            for task in saved_tasks:

                agent_id = task.get("agent_id", "Unknown")

                agent_name = get_agent_name(agent_id)

                with st.expander(
                    f"{agent_id} - {agent_name} | "
                    f"{task.get('title', 'Untitled Task')}"
                ):

                    st.write(
                        "**Task ID:**",
                        task.get("task_id")
                    )

                    st.write(
                        "**Status:**",
                        task.get("status", "Unknown")
                    )

                    st.write(
                        "**Priority:**",
                        task.get("priority", "Normal")
                    )

                    st.write(
                        "**Description:**",
                        task.get("description") or "No description"
                    )

                    st.write(
                        "**Dependencies:**",
                        task.get("depends_on") or []
                    )

                    st.write(
                        "**Output:**",
                        task.get("output_summary") or "Not completed yet"
                    )

        else:

            st.info("No saved tasks available.")

    except Exception as error:

        st.error(
            f"Could not load saved tasks: {error}"
        )
