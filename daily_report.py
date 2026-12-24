
import os
import html
import json
import base64

from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo
from email.mime.text import MIMEText

from supabase import create_client
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build


TZ = ZoneInfo("Europe/Riga")

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def format_value(value):
    if value is None:
        return "-"

    if isinstance(value, (dict, list)):
        value = json.dumps(
            value,
            ensure_ascii=False,
            indent=2,
            default=str
        )

    return html.escape(str(value)).replace("\n", "<br>")


def main():

    now = datetime.now(TZ)

    # Scheduled execution only at 6 PM Riga time.
    # Manual GitHub workflow execution is allowed anytime.
    if (
        now.hour != 18
        and os.getenv("GITHUB_EVENT_NAME") != "workflow_dispatch"
    ):
        print(f"Not report time in Riga: {now}")
        return

    supabase = create_client(
        os.environ["SUPABASE_URL"],
        os.environ["SUPABASE_SERVICE_KEY"]
    )

    # Gmail refresh token
    result = (
        supabase.table("gmail_integrations")
        .select("refresh_token")
        .eq("id", 1)
        .limit(1)
        .execute()
    )

    if not result.data:
        raise RuntimeError("Gmail is not connected.")

    credentials = Credentials(
        token=None,
        refresh_token=result.data[0]["refresh_token"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["GMAIL_CLIENT_ID"],
        client_secret=os.environ["GMAIL_CLIENT_SECRET"],
        scopes=SCOPES
    )

    credentials.refresh(Request())

    gmail = build(
        "gmail",
        "v1",
        credentials=credentials
    )

    manager_email = os.environ["MANAGER_EMAIL"]

    # Today's date in Riga timezone
    today = now.date()

    start_local = datetime.combine(
        today, time.min, tzinfo=TZ
    )

    end_local = datetime.combine(
        today, time.max, tzinfo=TZ
    )

    start_utc = start_local.astimezone(
        timezone.utc
    ).isoformat()

    # Exclusive upper boundary: next midnight
    end_utc = (
        datetime.combine(
            today, time.min, tzinfo=TZ
        ).replace(day=today.day)
    )

    from datetime import timedelta
    end_utc = (
        start_local + timedelta(days=1)
    ).astimezone(timezone.utc).isoformat()

    # Fetch all columns for tasks updated today
    response = (
        supabase.table("agent_tasks")
        .select("*")
        .gte("updated_at", start_utc)
        .lt("updated_at", end_utc)
        .order("updated_at")
        .execute()
    )

    tasks = response.data or []

    # Status summary
    def normalize(value):
        return str(value or "").strip().lower().replace(" ", "_")

    completed = sum(
        1 for task in tasks
        if normalize(task.get("status")) in
        ("completed", "complete", "done")
    )

    pending = sum(
        1 for task in tasks
        if normalize(task.get("status")) in
        ("pending", "planned")
    )

    in_progress = sum(
        1 for task in tasks
        if normalize(task.get("status")) in
        ("in_progress", "progress")
    )

    # Include every column returned by Supabase
    columns = list(tasks[0].keys()) if tasks else [
        "task_id", "client_id", "agent_id",
        "task_type", "title", "description",
        "input_payload", "output_summary",
        "output_payload", "priority", "status",
        "depends_on", "api_cost", "created_at",
        "started_at", "completed_at", "updated_at"
    ]

    headers = "".join(
        f"<th>{html.escape(column)}</th>"
        for column in columns
    )

    rows = ""

    for task in tasks:
        cells = "".join(
            f"<td>{format_value(task.get(column))}</td>"
            for column in columns
        )

        rows += f"<tr>{cells}</tr>"

    if not rows:
        rows = (
            f'<tr><td colspan="{len(columns)}">'
            "No task updates recorded today."
            "</td></tr>"
        )

    report = f"""
    <html>
    <body>
        <h2>SEOForge AI - Daily Employee Report</h2>

        <p><b>Date:</b> {today.strftime('%d-%m-%Y')}</p>
        <p><b>Report Time:</b> {now.strftime('%I:%M %p')} Riga Time</p>

        <h3>Daily Summary</h3>

        <ul>
            <li>Total Updated Tasks: {len(tasks)}</li>
            <li>Completed: {completed}</li>
            <li>Pending: {pending}</li>
            <li>In Progress: {in_progress}</li>
        </ul>

        <h3>All Employee Task Details</h3>

        <table border="1" cellpadding="7"
               cellspacing="0"
               style="border-collapse:collapse;
                      font-size:12px;">
            <thead>
                <tr>{headers}</tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>

        <br>
        <p>Generated automatically by SEOForge AI.</p>
    </body>
    </html>
    """

    message = MIMEText(report, "html", "utf-8")
    message["to"] = manager_email
    message["subject"] = (
        f"SEOForge AI Daily Employee Report - "
        f"{today.strftime('%d-%m-%Y')}"
    )

    encoded = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    gmail.users().messages().send(
        userId="me",
        body={"raw": encoded}
    ).execute()

    print(
        f"Daily report sent successfully. "
        f"Tasks: {len(tasks)}"
    )


if __name__ == "__main__":
    main()
