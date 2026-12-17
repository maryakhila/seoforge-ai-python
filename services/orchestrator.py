
import json
import re

from services.gemini_service import generate_text


AGENT_RESPONSIBILITIES = {
    "AGT-01": "SEO Director: coordinate the project and monitor progress.",
    "AGT-02": "Lead Generator: research potential customers and businesses.",
    "AGT-03": "SEO Strategist: keyword and competitor research.",
    "AGT-04": "Analytics Specialist: analyze website analytics.",
    "AGT-05": "SEO Executive: identify on-page SEO improvements.",
    "AGT-06": "Technical SEO: audit indexing, crawling and technical issues.",
    "AGT-07": "Content Writer: create SEO content and content plans.",
    "AGT-08": "Link Building Specialist: research backlink opportunities."
}


def create_work_plan(client, website, objective, deadline):

    agent_details = "\n".join(
        f"{agent_id}: {role}"
        for agent_id, role in AGENT_RESPONSIBILITIES.items()
    )

    prompt = f"""
You are an autonomous SEO agency project planner.

Client: {client}
Website: {website}
Objective: {objective}
Deadline: {deadline}

Available employees:
{agent_details}

Create a realistic SEO project work plan.

Return valid JSON only, in this format:

{{
    "project_summary": "Project summary",
    "tasks": [
        {{
            "task_id": "T001",
            "title": "Task title",
            "description": "Detailed task",
            "owner": "AGT-01",
            "priority": "High",
            "depends_on": []
        }}
    ]
}}

Create at least 8 tasks and use only the 8 employee IDs listed above.
Do not claim that website audits or analytics have been completed.
"""

    response = generate_text(prompt)

    match = re.search(r"\{.*\}", response, re.DOTALL)

    if not match:
        raise ValueError("Gemini did not return valid JSON.")

    plan = json.loads(match.group())

    valid_ids = set(AGENT_RESPONSIBILITIES.keys())
    tasks = plan.get("tasks", [])

    if not tasks:
        raise ValueError("No tasks were generated.")

    for task in tasks:
        if task.get("owner") not in valid_ids:
            raise ValueError(
                f"Invalid employee ID: {task.get('owner')}"
            )

        task["status"] = "Proposed"

    return plan
