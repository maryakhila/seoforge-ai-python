import json
import re

from services.gemini_service import generate_text


# AGT-02 is intentionally excluded.
# Project Manager is a human role, not an AI Employee.

AGENT_RESPONSIBILITIES = {
    "AGT-01": (
        "Lead Generator Agent: researches potential clients, "
        "evaluates SEO opportunities and qualifies leads."
    ),
    "AGT-03": (
        "Agency Web Developer Agent: develops and improves "
        "approved website features and pages."
    ),
    "AGT-04": (
        "SEO Specialist / Coordinator Agent: performs keyword "
        "research, on-page SEO, analytics and reporting."
    ),
    "AGT-05": (
        "Technical SEO Agent: reviews crawling, indexing, "
        "redirects, Core Web Vitals and structured data."
    ),
    "AGT-06": (
        "SEO Content Strategist & Writer Agent: creates content "
        "strategies, briefs and SEO articles."
    ),
    "AGT-07": (
        "Link Building & Digital PR Agent: researches backlink "
        "opportunities and prepares ethical outreach campaigns."
    ),
    "AGT-08": (
        "AI Search (AEO/GEO) & Local SEO Agent: improves AI search "
        "visibility, Google Business Profile and local citations."
    ),
}


VALID_PRIORITIES = ["High", "Medium", "Low"]


def create_work_plan(
    client,
    website,
    objective,
    deadline
):
    """
    Generate and validate a work plan.

    IMPORTANT:
    This function does NOT save tasks to Supabase.
    The Project Manager must review and approve the plan first.
    """

    agent_details = "\n".join(
        f"{agent_id}: {role}"
        for agent_id, role in AGENT_RESPONSIBILITIES.items()
    )

    prompt = f"""
You are an SEO project planning assistant for SEOForge AI.

Create a realistic SEO project work plan.

CLIENT: {client}
WEBSITE: {website}
OBJECTIVE: {objective}
DEADLINE: {deadline}

AVAILABLE AI EMPLOYEES:
{agent_details}

REQUIREMENTS:
1. Create at least 8 practical project tasks.
2. Assign every task to the most suitable employee.
3. Use only the available employee IDs listed above.
4. Include dependencies where necessary.
5. Priority must be High, Medium or Low.
6. Include a clear title and detailed description.
7. Do not claim work has already been completed.
8. Do not invent website metrics or client data.
9. Include measurement and reporting tasks where relevant.
10. Use unique task IDs such as T001, T002, T003.
11. Dependencies must refer to task IDs in this plan.
12. Avoid circular dependencies.

Return valid JSON only, without Markdown fences.

Use this structure:

{{
    "project_summary": "Project summary",
    "tasks": [
        {{
            "task_id": "T001",
            "title": "Task title",
            "description": "Detailed task description",
            "owner": "AGT-04",
            "priority": "High",
            "depends_on": []
        }}
    ]
}}
"""

    response = generate_text(prompt)

    if isinstance(response, dict):
        plan = response

    else:
        response_text = str(response or "").strip()

        # Remove optional Markdown JSON fences.
        response_text = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response_text,
            flags=re.IGNORECASE
        )

        match = re.search(
            r"\{[\s\S]*\}",
            response_text
        )

        if not match:
            raise ValueError(
                "Gemini did not return valid JSON."
            )

        try:
            plan = json.loads(match.group())

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Could not parse Gemini work plan: {error}"
            ) from error

    if not isinstance(plan, dict):
        raise ValueError("Invalid work plan format.")

    tasks = plan.get("tasks", [])

    valid_agents = set(AGENT_RESPONSIBILITIES.keys())

    if not isinstance(tasks, list) or len(tasks) < 8:
        raise ValueError(
            "The work plan must contain at least 8 tasks."
        )

    task_ids = set()

    for index, task in enumerate(tasks, start=1):

        if not isinstance(task, dict):
            raise ValueError(
                f"Invalid task at position {index}."
            )

        task_id = str(
            task.get("task_id") or f"T{index:03d}"
        ).strip()

        if not task_id or task_id in task_ids:
            raise ValueError(
                f"Missing or duplicate task ID: {task_id}"
            )

        task_ids.add(task_id)

        owner = str(
            task.get("owner") or task.get("agent_id") or ""
        ).strip().upper()

        if owner not in valid_agents:
            raise ValueError(
                f"Invalid employee ID in task {task_id}: {owner}"
            )

        title = str(task.get("title") or "").strip()
        description = str(
            task.get("description") or ""
        ).strip()

        if not title or not description:
            raise ValueError(
                f"Task {task_id} is missing title or description."
            )

        priority = str(
            task.get("priority") or "Medium"
        ).strip().title()

        if priority not in VALID_PRIORITIES:
            raise ValueError(
                f"Invalid priority in task {task_id}."
            )

        dependencies = task.get("depends_on", [])

        if not isinstance(dependencies, list):
            raise ValueError(
                f"Invalid dependencies in task {task_id}."
            )

        dependencies = [
            str(item).strip()
            for item in dependencies
            if str(item).strip()
        ]

        task.update({
            "task_id": task_id,
            "title": title,
            "description": description,
            "owner": owner,
            "priority": priority,
            "depends_on": dependencies,
            "status": "Planned"
        })

    # Validate dependency references.
    for task in tasks:

        for dependency in task["depends_on"]:

            if dependency not in task_ids:
                raise ValueError(
                    f"Unknown dependency {dependency} "
                    f"in task {task['task_id']}."
                )

            if dependency == task["task_id"]:
                raise ValueError(
                    f"Task {task['task_id']} cannot depend on itself."
                )

    # Detect circular dependencies.
    dependency_map = {
        task["task_id"]: task["depends_on"]
        for task in tasks
    }

    visited = set()
    active = set()

    def check_cycle(task_id):

        if task_id in active:
            raise ValueError(
                "Circular task dependencies detected."
            )

        if task_id in visited:
            return

        active.add(task_id)

        for dependency in dependency_map[task_id]:
            check_cycle(dependency)

        active.remove(task_id)
        visited.add(task_id)

    for task_id in dependency_map:
        check_cycle(task_id)

    plan["tasks"] = tasks
    plan["project_summary"] = str(
        plan.get("project_summary") or ""
    )

    # No Supabase insert here.
    # Tasks are saved only after Project Manager approval.

    return plan
