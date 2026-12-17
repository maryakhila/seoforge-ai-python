
import json
import re

from services.gemini_service import generate_text


AGENT_RESPONSIBILITIES = {
    "AGT-01": "SEO Director: coordinate the project, review the plan, monitor progress and identify dependencies.",
    "AGT-02": "Lead Generator: research relevant potential customers and target businesses.",
    "AGT-03": "SEO Strategist: keyword research, competitor research and SEO strategy.",
    "AGT-04": "Analytics Specialist: analyze available website analytics and identify performance opportunities.",
    "AGT-05": "SEO Executive: identify on-page SEO improvements and optimization tasks.",
    "AGT-06": "Technical SEO: audit crawlability, indexing, site structure and technical issues.",
    "AGT-07": "Content Writer: create content plans, briefs and SEO-friendly content.",
    "AGT-08": "Link Building Specialist: research relevant backlink and digital PR opportunities."
}


def create_work_plan(client, website, objective, deadline):
    agent_details = "\n".join(
        f"{agent_id}: {role}"
        for agent_id, role in AGENT_RESPONSIBILITIES.items()
    )

    prompt = f"""
You are the central orchestrator of SEOForge AI.

Create an autonomous SEO project work plan.

CLIENT: {client}
WEBSITE: {website}
OBJECTIVE: {objective}
DEADLINE: {deadline}

EXACTLY 8 AI EMPLOYEES:
{agent_details}

Rules:
1. Assign tasks based on each employee's responsibilities.
2. Create at least one relevant task for every employee.
3. Include dependencies where necessary.
4. Do not invent website audit results or analytics data.
5. Research tasks must be marked as requiring data collection.
6. Do not perform external actions or publish anything.
7. AGT-01 coordinates the project; it is not a ninth employee.
8. Return valid JSON only, without markdown.

Required JSON format:
{{
  "project_summary": "Short project summary",
  "tasks": [
    {{
      "task_id": "TASK-01",
      "title": "Task title",
      "description": "Detailed task instructions",
      "owner": "AGT-01",
      "depends_on": [],
      "priority": "High",
      "status": "Proposed"
    }}
  ]
}}

Use only the eight employee IDs listed above.
"""

    response = generate_text(prompt)

    # Extract JSON even if the model adds code fences
    match = re.search(r"\{.*\}", response, re.DOTALL)

    if not match:
        raise ValueError("AI did not return valid JSON.")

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
