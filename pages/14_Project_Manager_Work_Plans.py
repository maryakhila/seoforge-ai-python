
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
# AI EMPLOYEE DETAILS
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
# SUPABASE CONNECTION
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
# HELPER: EXTRACT JSON
# ==================================================

def extract_json(response):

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


# ==================================================
# HELPER: RECOMMEND EMPLOYEE BASED ON TASK
# ==================================================

def recommend_agent_for_task(task):

    text = (
        str(task.get("title", "")) + " " +
        str(task.get("description", ""))
    ).lower()

    rules = [
        (
            "AGT-05",
            [
                "technical seo", "crawl", "indexing", "indexation",
                "robots.txt", "sitemap", "canonical", "schema markup",
                "core web vitals", "page speed", "broken link",
                "404 error", "redirect", "site audit", "website audit",
                "https", "structured data"
            ]
        ),
        (
            "AGT-07",
            [
                "backlink", "link building", "outreach",
                "digital pr", "guest post", "guest posting",
                "link prospect", "publisher", "domain authority"
            ]
        ),
        (
            "AGT-08",
            [
                "local seo", "google business profile",
                "google maps", "local citation", "local ranking",
                "geo", "generative engine", "aeo",
                "answer engine", "ai search", "chatgpt visibility"
            ]
        ),
        (
            "AGT-06",
            [
                "content writing", "blog writing", "blog post",
                "article writing", "content strategy",
                "content calendar", "copywriting", "landing page content",
                "product description", "meta description",
                "keyword research", "content optimization"
            ]
        ),
        (
            "AGT-03",
            [
                "website development", "web development",
                "website design", "web design", "frontend",
                "backend", "landing page development",
                "website redesign", "website migration",
                "wordpress development", "website changes"
            ]
        ),
        (
            "AGT-01",
            [
                "lead generation", "find leads", "prospect research",
                "lead list", "business leads", "potential clients",
                "prospecting", "contact discovery"
            ]
        ),
        (
            "AGT-04",
            [
                "seo strategy", "seo planning", "seo coordination",
                "seo roadmap", "competitor analysis",
                "seo performance", "ranking analysis",
                "seo reporting", "seo campaign"
            ]
        ),
    ]

    for agent_id, keywords in rules:
        if agent_id in AVAILABLE_AGENTS:
            if any(keyword in text for keyword in keywords):
                return agent_id

    return None


# ==================================================
# HELPER: VALIDATE TASKS
# ==================================================

def validate_tasks(tasks):

    if not isinstance(tasks, list) or not tasks:
        raise ValueError("No tasks were generated.")

    task_ids = set()

    for index, task in enumerate(tasks):

        if not isinstance(task, dict):
            raise ValueError(f"Task {index + 1} is invalid.")

        task_id = str(
            task.get("task_id") or f"TASK-{index + 1:03d}"
        ).strip()

        title = str(task.get("title", "")).strip()
        description = str(task.get("description", "")).strip()

        if not title:
            raise ValueError(f"{task_id}: Task title is missing.")

        if not description:
            raise ValueError(f"{task_id}: Task description is missing.")

        if task_id in task_ids:
            raise ValueError(f"Duplicate task ID: {task_id}")

        task_ids.add(task_id)

        agent_id = str(task.get("agent_id", "")).strip()

        recommended_agent = recommend_agent_for_task(task)

        if recommended_agent:
            agent_id = recommended_agent

        if agent_id not in AVAILABLE_AGENTS:
            agent_id = recommended_agent or "AGT-04"

        if agent_id not in AVAILABLE_AGENTS:
            agent_id = list(AVAILABLE_AGENTS.keys())[0]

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


# ==================================================
# HELPER: GENERATE WORK PLAN
# ==================================================

def generate_work_plan(
    client_name,
    website,
    objective,
    deadline
):

    employee_information = "\n".join(
        [
            f"{agent_id}: {name}"
            for agent_id, name in AVAILABLE_AGENTS.items()
        ]
    )

    prompt = f"""
You are an expert SEO Project Manager.

Create a detailed SEO work plan for this client.

CLIENT:
{client_name}

WEBSITE:
{website}

OBJECTIVE:
{objective}

DEADLINE:
{deadline}

AVAILABLE AI EMPLOYEES:
{employee_information}

EMPLOYEE RESPONSIBILITIES:

AGT-01: Lead generation and prospect research.
AGT-03: Website development and website design.
AGT-04: SEO strategy, planning and coordination.
AGT-05: Technical SEO, crawling, indexing and website audits.
AGT-06: Keyword research, content strategy and content writing.
AGT-07: Backlinks, outreach and digital PR.
AGT-08: AEO, GEO, AI search and local SEO.

IMPORTANT ASSIGNMENT RULES:

1. Assign every task to the employee responsible for that work.
2. Do not assign all tasks to AGT-01.
3. Do not use AGT-02.
4. Use only the available employee IDs.
5. Technical SEO tasks must go to AGT-05.
6. Content writing tasks must go to AGT-06.
7. Backlink and outreach tasks must go to AGT-07.
8. Local SEO and AI search tasks must go to AGT-08.
9. Website development tasks must go to AGT-03.
10. SEO strategy and coordination tasks must go to AGT-04.
11. Lead generation tasks must go to AGT-01.
12. Use Low, Medium, High or Urgent priorities.
13. Give every task a unique task_id.
14. Include dependencies only when necessary.
15. Do not assign tasks randomly.

Return valid JSON only. No Markdown fences.

Required JSON format:

{{
    "project_summary": "SEO project summary",
    "tasks": [
        {{
            "task_id": "T001",
            "agent_id": "AGT-05",
            "title": "Technical SEO Audit",
            "description": "Perform a technical SEO audit.",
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
# HELPER: CONVERT EDITOR DATA
# ==================================================

def editor_records(data):

    if hasattr(data, "to_dict"):
        return data.to_dict("records")

    return list(data)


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
    st.warning("Please add a client before generating a work plan.")
    st.stop()


client_options = {
    (
        f"{client.get('company_name', 'Unnamed Client')} "
        f"({client.get('website') or 'No website'})"
    ): client
    for client in clients
}

selected_client_label = st.selectbox(
    "Choose Client",
    list(client_options.keys())
)

selected_client = client_options[selected_client_label]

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
# GENERATE WORK PLAN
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

        with st.spinner("Gemini is generating the SEO work plan..."):

            try:

                plan = generate_work_plan(
                    client_name=client_name,
                    website=website,
                    objective=objective,
                    deadline=str(deadline)
                )

                plan_id = str(uuid.uuid4())

                plan["_work_plan_id"] = plan_id
                plan["_client_id"] = client_id
                plan["_client_name"] = client_name
                plan["_website"] = website
                plan["_objective"] = objective
                plan["_deadline"] = str(deadline)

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
# REVIEW AND EDIT WORK PLAN
# ==================================================

plan = st.session_state.generated_work_plan

if plan:

    st.divider()

    st.subheader("4. Review and Edit Work Plan")

    display_client = (
        plan.get("_client_name")
        or st.session_state.work_plan_client_name
        or ""
    )

    display_website = (
        plan.get("_website")
        or st.session_state.work_plan_website
        or ""
    )

    display_deadline = (
        plan.get("_deadline")
        or st.session_state.work_plan_deadline
        or ""
    )

    st.write(f"**Client:** {display_client}")
    st.write(f"**Website:** {display_website or 'Not provided'}")
    st.write(f"**Deadline:** {display_deadline or 'Not provided'}")

    st.write(
        f"**Project Summary:** "
        f"{plan.get('project_summary', 'SEO Work Plan')}"
    )

    tasks = plan.get("tasks", [])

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

    st.markdown("### Assigned AI Employees")

    current_editor_rows = editor_records(edited_rows)

    for index, row in enumerate(current_editor_rows):

        selected_agent = row.get("employee_id", "")

        employee_name = AVAILABLE_AGENTS.get(
            selected_agent,
            "Please select an employee"
        )

        task_label = (
            row.get("task_id")
            or f"TASK-NEW-{index + 1:03d}"
        )

        st.write(
            f"**{task_label}** → `{selected_agent}` — {employee_name}"
        )

    st.caption(
        "Employee ID dropdown-il change cheythal "
        "assigned employee name ivide update aakum."
    )

    # ==================================================
    # SAVE REVIEW CHANGES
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
                    row.get("task_id")
                    or f"TASK-NEW-{index + 1:03d}"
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
            "Review the tasks and assigned employees before assigning."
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
                    current_plan.get("_client_id")
                    or st.session_state.work_plan_client_id
                )

                work_plan_id = (
                    current_plan.get("_work_plan_id")
                    or st.session_state.work_plan_id
                )

                if not current_client_id:
                    raise ValueError("Client ID is missing.")

                if not work_plan_id:
                    raise ValueError("Work plan ID is missing.")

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
                    agent_id = task["agent_id"]

                    dependencies = [
                        task_id_map[item]
                        for item in task.get("depends_on", [])
                    ]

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
                            "client_name": current_plan.get(
                                "_client_name", ""
                            ),
                            "website": current_plan.get(
                                "_website", ""
                            ),
                            "objective": current_plan.get(
                                "_objective", ""
                            ),
                            "deadline": current_plan.get(
                                "_deadline", ""
                            ),
                            "assigned_employee_name": (
                                AVAILABLE_AGENTS[agent_id]
                            )
                        },
                        "priority": task["priority"],
                        "status": "Planned",
                        "depends_on": dependencies
                    })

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
                        "These tasks already exist in Supabase. "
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
                            "Could not verify that all tasks were inserted."
                        )

                    st.session_state.work_plan_assigned = True

                    st.success(
                        f"Successfully assigned {inserted_count} tasks!"
                    )

                    st.info(
                        "Tasks are saved in Supabase with Planned status. "
                        "Automatic AI task execution still needs a "
                        "separate task execution worker."
                    )

            except Exception as error:

                st.error(f"Task assignment failed: {error}")


# ==================================================
# SECTION 6: MANUAL TASK ASSIGNMENT
# ==================================================

st.divider()

st.subheader("✍️ 6. Manual Task Assignment")

st.caption(
    "Manually assign a task to any available AI Employee."
)

employee_options = {
    f"{agent_id} - {name}": agent_id
    for agent_id, name in AVAILABLE_AGENTS.items()
}

with st.form("manual_task_assignment_form"):

    selected_employee = st.selectbox(
        "Assign To",
        options=list(employee_options.keys()),
        key="manual_assign_employee"
    )

    manual_task = st.text_area(
        "Task",
        placeholder="Enter the task details...",
        height=120,
        key="manual_task_description"
    )

    manual_deadline = st.date_input(
        "Deadline",
        value=date.today(),
        min_value=date.today(),
        key="manual_task_deadline"
    )

    manual_priority = st.selectbox(
        "Priority",
        options=PRIORITIES,
        index=1,
        key="manual_task_priority"
    )

    manual_submitted = st.form_submit_button(
        "➕ Submit Task",
        type="primary",
        use_container_width=True
    )


if manual_submitted:

    if not manual_task.strip():

        st.error("Please enter the task details.")

    elif not selected_employee:

        st.error("Please select an AI Employee.")

    else:

        selected_agent_id = employee_options[selected_employee]

        manual_task_id = str(uuid.uuid4())

        manual_task_data = {
            "task_id": manual_task_id,
            "client_id": client_id,
            "agent_id": selected_agent_id,
            "task_type": "Manual Assignment",
            "title": manual_task.strip(),
            "description": manual_task.strip(),
            "input_payload": {
                "assignment_method": "manual",
                "assigned_by": "Project Manager",
                "deadline": manual_deadline.isoformat(),
                "client_name": client_name,
                "website": website,
                "assigned_employee_name": AVAILABLE_AGENTS[
                    selected_agent_id
                ]
            },
            "priority": manual_priority,
            "status": "Planned",
            "depends_on": []
        }

        try:

            manual_insert_response = (
                supabase
                .table("agent_tasks")
                .insert(manual_task_data)
                .execute()
            )

            if manual_insert_response.data:

                st.success(
                    f"Task successfully assigned to "
                    f"{selected_employee}!"
                )

                st.write("**Task ID:**", manual_task_id)
                st.write("**Assigned Employee:**", selected_employee)
                st.write("**Deadline:**", manual_deadline.isoformat())
                st.write("**Priority:**", manual_priority)
                st.write("**Status:** Planned")

            else:

                st.error(
                    "Task could not be saved to Supabase. "
                    "No inserted record was returned."
                )

        except Exception as error:

            st.error(
                f"Manual task assignment failed: {error}"
            )


# ==================================================
# SECTION 7: RECENTLY ASSIGNED TASKS
# ==================================================

st.divider()

st.subheader("7. Recently Assigned Tasks")

try:

    recent_response = (
        supabase
        .table("agent_tasks")
        .select(
            "task_id, agent_id, title, priority, status, "
            "created_at, input_payload"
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
                f"{task.get('title', 'Untitled Task')} "
                f"— {task.get('status', 'Unknown')}"
            ):

                st.write(f"**Employee ID:** {agent_id}")
                st.write(f"**Employee Name:** {employee_name}")
                st.write(f"**Priority:** {task.get('priority')}")
                st.write(f"**Status:** {task.get('status')}")
                st.write(f"**Task ID:** {task.get('task_id')}")

                payload = task.get("input_payload") or {}

                if isinstance(payload, dict):

                    if payload.get("deadline"):
                        st.write(
                            "**Deadline:**",
                            payload.get("deadline")
                        )

                    if payload.get("assignment_method"):
                        st.write(
                            "**Assignment Method:**",
                            payload.get("assignment_method")
                        )

except Exception as error:

    st.warning(f"Could not load recent tasks: {error}")
