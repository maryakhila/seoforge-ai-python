
import json
import re

from services.gemini_service import generate_text


# Professor's final 8-agent architecture
AGENT_RESPONSIBILITIES = {
    "AGT-01": (
        "Lead Generator Agent: researches Google Search and Maps, "
        "finds potential clients, evaluates SEO gaps and qualifies leads."
    ),
    "AGT-02": (
        "Project Manager and Proposal Agent: analyzes qualified leads, "
        "creates proposals, plans projects, assigns tasks and monitors delivery."
    ),
    "AGT-03": (
        "Agency Web Developer Agent: maintains the SEOForge agency website, "
        "monitors website health and prepares approved website improvements."
    ),
    "AGT-04": (
        "SEO Specialist and Coordinator Agent: performs keyword mapping, "
        "on-page SEO, title and meta optimization, internal linking, "
        "analytics analysis and monthly SEO reporting."
    ),
    "AGT-05": (
        "Technical SEO Agent: reviews crawling, indexing, broken links, "
        "redirects, Core Web Vitals and structured data."
    ),
    "AGT-06": (
        "SEO Content Strategist and Writer Agent: researches search intent, "
        "creates topic clusters, content briefs and SEO articles."
    ),
    "AGT-07": (
        "Link Building and Digital PR Agent: researches backlink opportunities, "
        "evaluates websites and prepares ethical outreach campaigns."
    ),
    "AGT-08": (
        "AEO/GEO and Local SEO Agent: improves AI search visibility, "
        "brand entities, Google Business Profile and local citations."
    ),
}


def create_work_plan(client, website, objective, deadline):

    agent_details = "\n".join(
        f"{agent_id}: {role}"
        for agent_id, role in AGENT_RESPONSIBILITIES.items()
    )

    prompt = f"""
You are AGT-02, the autonomous Project Manager of SEOForge AI.

Create a realistic SEO project work plan.

CLIENT INFORMATION
Client: {client}
Website: {website}
Objective: {objective}
Deadline: {deadline}

AVAILABLE AI EMPLOYEES
{agent_details}

REQUIREMENTS
1. Create at least 8 practical project tasks.
2. Assign every task to the most suitable employee.
3. Use only the eight employee IDs listed above.
4. Include task dependencies where necessary.
5. Give each task a realistic priority: High, Medium or Low.
6. Include a clear title and detailed description.
7. Do not claim that audits, outreach, publishing or analytics
   have already been completed.
8. Do not invent website metrics or client data.
9. Keep tasks relevant to the client's objective.
10. Include tasks for measurement and reporting where relevant.

Return valid JSON only, without Markdown code fences.

Use exactly this structure:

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

    # Extract JSON, including responses wrapped in Markdown fences
    match = re.search(r"\{[\s\S]*\}", response)

    if not match:
        raise ValueError("Gemini did not return valid JSON.")

    try:
        plan = json.loads(match.group())
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Could not parse Gemini workplan JSON: {error}"
        ) from error

    if not isinstance(plan, dict):
        raise ValueError("Invalid workplan format.")

    valid_ids = set(AGENT_RESPONSIBILITIES.keys())
    tasks = plan.get("tasks", [])

    if not isinstance(tasks, list) or not tasks:
        raise ValueError("No tasks were generated.")

    if len(tasks) < 8:
        raise ValueError("The workplan must contain at least 8 tasks.")

    task_ids = set()

    for task in tasks:

        if not isinstance(task, dict):
            raise ValueError("Invalid task format.")

        task_id = task.get("task_id")
        owner = task.get("owner")

        if not task_id or task_id in task_ids:
            raise ValueError(f"Missing or duplicate task ID: {task_id}")

        task_ids.add(task_id)

        if owner not in valid_ids:
            raise ValueError(f"Invalid employee ID: {owner}")

        if not task.get("title") or not task.get("description"):
            raise ValueError(f"Task {task_id} is missing details.")

        if task.get("priority") not in ["High", "Medium", "Low"]:
            raise ValueError(f"Invalid priority in task {task_id}.")

        dependencies = task.get("depends_on", [])

        if not isinstance(dependencies, list):
            raise ValueError(f"Invalid dependencies in task {task_id}.")

        task["status"] = "Planned"

    # Validate that dependencies refer to existing tasks
    for task in tasks:
        for dependency in task.get("depends_on", []):
            if dependency not in task_ids:
                raise ValueError(
                    f"Unknown dependency {dependency} "
                    f"in task {task['task_id']}."
                )

            if dependency == task["task_id"]:
                raise ValueError(
                    f"Task {task['task_id']} cannot depend on itself."
                )

    return plan
