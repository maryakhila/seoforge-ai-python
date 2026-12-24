import streamlit as st
import uuid
import json
import re

from services.supabase_service import get_supabase_client
from services.gemini_service import generate_text, is_gemini_configured


# ==================================================
# PAGE CONFIG
# ==================================================

st.set_page_config(
    page_title="Task Assignment",
    page_icon="📝",
    layout="wide"
)

st.title("📝 AI Task Assignment")
st.caption(
    "Generate SEO tasks automatically and assign them to AI Employees."
)


# ==================================================
# SUPABASE
# ==================================================

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection is not configured.")
    st.stop()


# ==================================================
# AI EMPLOYEES
# ==================================================

AI_EMPLOYEES = {
    "AGT-01": "Lead Generator Agent",
    "AGT-03": "Agency Web Developer Agent",
    "AGT-04": "SEO Specialist / Coordinator Agent",
    "AGT-05": "Technical SEO Agent",
    "AGT-06": "SEO Content Strategist & Writer Agent",
    "AGT-07": "Link Building & Digital PR Agent",
    "AGT-08": "AI Search (AEO/GEO) & Local SEO Agent",
}


# ==================================================
# TASK TYPE TO EMPLOYEE MAPPING
# ==================================================

TASK_AGENT_MAPPING = {
    "Lead Generation": "AGT-01",
    "Website Development": "AGT-03",
    "SEO Strategy": "AGT-04",
    "SEO Audit": "AGT-04",
    "Keyword Research": "AGT-04",
    "Technical SEO": "AGT-05",
    "Content Writing": "AGT-06",
    "Content Strategy": "AGT-06",
    "Link Building": "AGT-07",
    "Digital PR": "AGT-07",
    "AEO / GEO / Local SEO": "AGT-08",
}


# ==================================================
# LOAD PROJECTS
# ==================================================

try:
    projects_result = (
        supabase.table("projects")
        .select(
            "id, client_id, project_name, website, description, status"
        )
        .order("created_at", desc=True)
        .execute()
    )

    projects = projects_result.data or []

except Exception as e:
    st.error(f"Could not load projects: {e}")
    st.stop()


# ==================================================
# LOAD CLIENTS
# ==================================================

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


client_names = {
    str(client["id"]): client.get("company_name", "Unknown Client")
    for client in clients
}


# ==================================================
# HELPER: PARSE GEMINI JSON
# ==================================================

def parse_ai_json(response):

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
        raise ValueError("Could not find JSON in Gemini response.")

    return json.loads(cleaned[start:end + 1])


# ==================================================
# HELPER: GENERATE TASKS
# ==================================================

def generate_project_tasks(project):

    prompt = f"""
You are an expert SEO Agency Project Manager.

Create a detailed SEO project execution work plan.

PROJECT DETAILS:

Project Name: {project.get('project_name')}
Website: {project.get('website')}
Description: {project.get('description')}
Client: {client_names.get(str(project.get('client_id')), 'Unknown Client')}

AVAILABLE AI EMPLOYEES:

AGT-01: Lead Generator Agent
AGT-03: Agency Web Developer Agent
AGT-04: SEO Specialist / Coordinator Agent
AGT-05: Technical SEO Agent
AGT-06: SEO Content Strategist & Writer Agent
AGT-07: Link Building & Digital PR Agent
AGT-08: AI Search (AEO/GEO) & Local SEO Agent

TASK REQUIREMENTS:

1. Generate at least 8 useful SEO tasks.
2. Use only the employee IDs listed above.
3. Assign each task to the most suitable employee.
4. Include detailed task descriptions.
5. Include task_type, title, priority and dependencies.
6. Dependencies must refer to task IDs from this generated plan.
7. Use unique task IDs such as TASK-01, TASK-02.
8. Priority must be Low, Normal, High or Urgent.
9. Do not invent completed work.
10. Tasks should cover relevant SEO activities such as:
    SEO audit, keyword research, technical SEO,
    content strategy, content writing, backlinks,
    local SEO and AI search optimization.

RETURN ONLY VALID JSON.

Required JSON structure:

{{
    "project_summary": "Short project summary",
    "tasks": [
        {{
            "task_id": "TASK-01",
            "title": "Task title",
            "task_type": "SEO Audit",
            "agent_id": "AGT-04",
            "description": "Detailed task instructions",
            "priority": "High",
            "depends_on": []
        }}
    ]
}}
"""

    response = generate_text(prompt)

    return parse_ai_json(response)


# ==================================================
# SESSION STATE
# ==================================================

if "generated_tasks" not in st.session_state:
    st.session_state.generated_tasks = []

if "generated_project" not in st.session_state:
    st.session_state.generated_project = None


# ==================================================
# TABS
# ==================================================

automatic_tab, recent_tab = st.tabs(
    [
        "🤖 Automatic Task Generation",
        "📋 Assigned Tasks"
    ]
)


# ==================================================
# AUTOMATIC TASK GENERATION
# ==================================================

with automatic_tab:

    st.subheader("Generate Tasks Automatically")

    st.write(
        "Select a project. Gemini AI will create an SEO work plan "
        "and assign each task to a suitable AI Employee."
    )

    if not is_gemini_configured():

        st.warning(
            "Gemini AI is not configured. Please check Streamlit Secrets."
        )

    if not projects:

        st.info(
            "No projects found. Create a project first in My Projects."
        )

    else:

        project_options = {
            (
                f"{p.get('project_name', 'Unnamed Project')} "
                f"— {p.get('website') or 'No website'}"
            ): p
            for p in projects
        }

        selected_project_label = st.selectbox(
            "Select Project",
            list(project_options.keys()),
            key="auto_project_select"
        )

        selected_project = project_options[selected_project_label]

        st.markdown("#### Project Information")

        st.write(
            "**Project:**",
            selected_project.get("project_name")
        )

        st.write(
            "**Website:**",
            selected_project.get("website") or "Not provided"
        )

        st.write(
            "**Client:**",
            client_names.get(
                str(selected_project.get("client_id")),
                "Unknown Client"
            )
        )

        st.write(
            "**Description:**",
            selected_project.get("description") or "No description"
        )

        if st.button(
            "🤖 Generate SEO Tasks with Gemini AI",
            type="primary",
            use_container_width=True,
            disabled=not is_gemini_configured()
        ):

            with st.spinner(
                "Gemini AI is analyzing the project and generating tasks..."
            ):

                try:

                    plan = generate_project_tasks(selected_project)

                    tasks = plan.get("tasks", [])

                    if not isinstance(tasks, list) or len(tasks) < 8:
                        raise ValueError(
                            "Gemini must generate at least 8 tasks. "
                            "Please try again."
                        )

                    validated_tasks = []

                    valid_priorities = [
                        "Low",
                        "Normal",
                        "High",
                        "Urgent"
                    ]

                    task_ids = {
                        str(task.get("task_id"))
                        for task in tasks
                        if isinstance(task, dict)
                        and task.get("task_id")
                    }

                    if len(task_ids) != len(tasks):
                        raise ValueError(
                            "Generated task IDs are missing or duplicated."
                        )

                    for task in tasks:

                        if not isinstance(task, dict):
                            raise ValueError("Invalid task format.")

                        agent_id = str(task.get("agent_id", "")).strip()

                        if agent_id not in AI_EMPLOYEES:
                            raise ValueError(
                                f"Invalid AI Employee ID: {agent_id}"
                            )

                        title = str(task.get("title", "")).strip()
                        description = str(
                            task.get("description", "")
                        ).strip()

                        if not title or not description:
                            raise ValueError(
                                "A generated task has missing title or description."
                            )

                        priority = str(
                            task.get("priority", "Normal")
                        ).strip().title()

                        if priority not in valid_priorities:
                            priority = "Normal"

                        dependencies = task.get("depends_on", [])

                        if not isinstance(dependencies, list):
                            dependencies = []

                        dependencies = [
                            str(dep)
                            for dep in dependencies
                            if str(dep) in task_ids
                            and str(dep) != str(task.get("task_id"))
                        ]

                        validated_tasks.append({
                            "task_id": str(task["task_id"]),
                            "title": title,
                            "task_type": str(
                                task.get("task_type", "Other")
                            ),
                            "agent_id": agent_id,
                            "description": description,
                            "priority": priority,
                            "depends_on": dependencies
                        })

                    st.session_state.generated_tasks = validated_tasks

                    st.session_state.generated_project = {
                        "id": str(selected_project["id"]),
                        "client_id": (
                            str(selected_project["client_id"])
                            if selected_project.get("client_id")
                            else None
                        ),
                        "project_name": selected_project.get(
                            "project_name"
                        )
                    }

                    st.success(
                        f"{len(validated_tasks)} tasks generated successfully!"
                    )

                except Exception as e:

                    st.error(f"Task generation failed: {e}")
    # ==================================================
    # MANUAL TASK ASSIGNMENT
    # ==================================================

    st.divider()
    st.subheader("✍️ Manual Task Assignment")

    with st.form("manual_task_assignment_form"):

        employee_options = {
            f"{agent_id} - {name}": agent_id
            for agent_id, name in AI_EMPLOYEES.items()
        }

        selected_employee = st.selectbox(
            "Assign To",
            list(employee_options.keys())
        )

        manual_task = st.text_input(
            "Task",
            placeholder="Enter the task details..."
        )

        deadline = st.date_input(
            "Deadline"
        )

        submitted = st.form_submit_button(
            "Submit Task",
            type="primary"
        )

    if submitted:

        if not manual_task.strip():

            st.error("Please enter a task.")

        else:

            task_data = {
                "task_id": str(uuid.uuid4()),
                "agent_id": employee_options[selected_employee],
                "task_type": "Manual Assignment",
                "title": manual_task.strip(),
                "description": manual_task.strip(),
                "input_payload": {
                    "assignment_method": "manual",
                    "assigned_by": "Project Manager",
                    "deadline": deadline.isoformat()
                },
                "priority": "Normal",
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
                        f"Task assigned successfully to {selected_employee}!"
                    )
                else:
                    st.error("Task could not be saved.")

            except Exception as e:
                st.error(f"Task assignment failed: {e}")
    # ==================================================
    # GENERATED TASK PREVIEW
    # ==================================================

    if st.session_state.generated_tasks:

        st.divider()

        st.subheader("Generated Task Review")

        project_info = st.session_state.generated_project

        st.info(
            f"Project: {project_info['project_name']}"
        )

        st.caption(
            "Review the tasks before saving them to Supabase."
        )

        edited_tasks = []

        for index, task in enumerate(
            st.session_state.generated_tasks
        ):

            with st.expander(
                f"{task['task_id']} — {task['title']} "
                f"({task['agent_id']})",
                expanded=False
            ):

                title = st.text_input(
                    "Task Title",
                    value=task["title"],
                    key=f"auto_title_{index}"
                )

                agent_id = st.selectbox(
                    "Assigned AI Employee",
                    list(AI_EMPLOYEES.keys()),
                    index=list(AI_EMPLOYEES.keys()).index(
                        task["agent_id"]
                    ),
                    format_func=lambda x: f"{x} - {AI_EMPLOYEES[x]}",
                    key=f"auto_agent_{index}"
                )

                task_type = st.text_input(
                    "Task Type",
                    value=task["task_type"],
                    key=f"auto_type_{index}"
                )

                description = st.text_area(
                    "Description",
                    value=task["description"],
                    height=130,
                    key=f"auto_description_{index}"
                )

                priority = st.selectbox(
                    "Priority",
                    ["Low", "Normal", "High", "Urgent"],
                    index=["Low", "Normal", "High", "Urgent"].index(
                        task["priority"]
                    ),
                    key=f"auto_priority_{index}"
                )

                st.write(
                    "**Dependencies:**",
                    ", ".join(task["depends_on"]) or "None"
                )

                edited_tasks.append({
                    **task,
                    "title": title.strip(),
                    "agent_id": agent_id,
                    "task_type": task_type.strip(),
                    "description": description.strip(),
                    "priority": priority
                })

        st.divider()

        if st.button(
            "💾 Confirm & Assign All Tasks",
            type="primary",
            use_container_width=True
        ):

            if any(
                not task["title"] or not task["description"]
                for task in edited_tasks
            ):

                st.error(
                    "Every task must have a title and description."
                )

            else:

                project_info = st.session_state.generated_project

                database_tasks = []

                for task in edited_tasks:

                    database_tasks.append({
                        "task_id": str(uuid.uuid4()),
                        "client_id": project_info["client_id"],
                        "agent_id": task["agent_id"],
                        "task_type": task["task_type"],
                        "title": task["title"],
                        "description": task["description"],
                        "input_payload": {
                            "project_id": project_info["id"],
                            "project_name": project_info["project_name"],
                            "generated_task_id": task["task_id"]
                        },
                        "priority": task["priority"],
                        "status": "Planned",
                        "depends_on": task["depends_on"]
                    })

                try:

                    result = (
                        supabase.table("agent_tasks")
                        .insert(database_tasks)
                        .execute()
                    )

                    if result.data:

                        st.success(
                            f"{len(result.data)} tasks assigned successfully!"
                        )

                        st.info(
                            "Tasks saved with Planned status. "
                            "Actual AI Employee execution is not yet implemented."
                        )

                        st.session_state.generated_tasks = []
                        st.session_state.generated_project = None

                        st.rerun()

                    else:

                        st.error(
                            "Tasks were not saved. Please check Supabase."
                        )

                except Exception as e:

                    st.error(
                        f"Could not save generated tasks: {e}"
                    )


# ==================================================
# MANUAL TASK ASSIGNMENT - LEAD GENERATOR ONLY
# ==================================================

with manual_tab:

    st.subheader("Manual Task Assignment – Lead Generator")

    st.write(
        "Project Manager can manually assign a task "
        "to the Lead Generator AI Employee."
    )

    st.success(
        "Selected Employee: AGT-01 - Lead Generator Agent"
    )

    with st.form("manual_lead_generator_task_form"):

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
            list(client_options.keys()),
            key="manual_lead_client"
        )

        task_title = st.text_input(
            "Task Title",
            placeholder="Example: Generate leads for digital marketing agencies",
            key="manual_lead_title"
        )

        st.text_input(
            "Task Type",
            value="Lead Generation",
            disabled=True,
            key="manual_lead_task_type"
        )

        description = st.text_area(
            "Task Description",
            placeholder=(
                "Describe the target audience, industry, "
                "location and lead requirements..."
            ),
            height=150,
            key="manual_lead_description"
        )

        priority = st.selectbox(
            "Priority",
            ["Low", "Normal", "High", "Urgent"],
            index=2,
            key="manual_lead_priority"
        )

        submitted = st.form_submit_button(
            "Assign Task to Lead Generator",
            type="primary",
            use_container_width=True
        )

    if submitted:

        if not task_title.strip():

            st.error("Please enter a task title.")

        elif not description.strip():

            st.error("Please enter a task description.")

        else:

            task_data = {
                "task_id": str(uuid.uuid4()),
                "client_id": client_options[selected_client],
                "agent_id": "AGT-01",
                "task_type": "Lead Generation",
                "title": task_title.strip(),
                "description": description.strip(),
                "input_payload": {
                    "assignment_method": "manual",
                    "assigned_by": "Project Manager"
                },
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
                        "Task successfully assigned to Lead Generator!"
                    )

                    st.write(
                        "**Task ID:**",
                        task_data["task_id"]
                    )

                    st.write(
                        "**Employee:**",
                        "Lead Generator Agent (AGT-01)"
                    )

                    st.write(
                        "**Task Type:**",
                        "Lead Generation"
                    )

                    st.write(
                        "**Priority:**",
                        priority
                    )

                    st.write(
                        "**Status:**",
                        "Planned"
                    )

                else:

                    st.error(
                        "Task could not be saved to Supabase."
                    )

            except Exception as e:

                st.error(
                    f"Manual task assignment failed: {e}"
                )


# ==================================================
# RECENT ASSIGNED TASKS
# ==================================================

with recent_tab:

    st.subheader("Recently Assigned Tasks")

    try:

        result = (
            supabase.table("agent_tasks")
            .select("*")
            .order("created_at", desc=True)
            .limit(30)
            .execute()
        )

        tasks = result.data or []

        if tasks:

            for task in tasks:

                agent_id = task.get("agent_id", "Unknown")

                with st.expander(
                    f"{agent_id} — {task.get('title', 'Untitled Task')}"
                ):

                    st.write(
                        "**Task ID:**",
                        task.get("task_id")
                    )

                    st.write(
                        "**Employee:**",
                        AI_EMPLOYEES.get(agent_id, "Unknown Employee")
                    )

                    st.write(
                        "**Task Type:**",
                        task.get("task_type")
                    )

                    st.write(
                        "**Priority:**",
                        task.get("priority")
                    )

                    st.write(
                        "**Status:**",
                        task.get("status")
                    )

                    st.write(
                        "**Client:**",
                        client_names.get(
                            str(task.get("client_id")),
                            "No specific client"
                        )
                    )

                    st.write(
                        "**Description:**",
                        task.get("description")
                    )

                    st.write(
                        "**Dependencies:**",
                        task.get("depends_on") or []
                    )

        else:

            st.info("No tasks have been assigned yet.")

    except Exception as e:

        st.error(f"Could not load tasks: {e}")
