
import os
import html
import base64

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from email.mime.text import MIMEText

from supabase import create_client
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build


TZ = ZoneInfo("Europe/Riga")

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send"
]


def main():

    now = datetime.now(TZ)

    # Manual run: allow testing at any time.
    # Scheduled run: only at 6 PM Riga time.
    if (
        now.hour != 18
        and os.getenv("GITHUB_EVENT_NAME") != "workflow_dispatch"
    ):
        print(f"Not report time in Riga: {now}")
        return

    # Connect to Supabase
    supabase = create_client(
        os.environ["SUPABASE_URL"],
        os.environ["SUPABASE_SERVICE_KEY"]
    )

    # Get Gmail refresh token from Supabase
    result = (
        supabase.table("gmail_integrations")
        .select("refresh_token")
        .eq("id", 1)
        .limit(1)
        .execute()
    )

    if not result.data:
        raise RuntimeError("Gmail is not connected in Supabase.")

    refresh_token = result.data[0]["refresh_token"]

    # Gmail authentication
    credentials = Credentials(
        token=None,
        refresh_token=refresh_token,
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

    # Get connected Gmail account
    profile = (
        gmail.users()
        .getProfile(userId="me")
        .execute()
    )

    manager_email = profile["emailAddress"]

    # Get employee tasks from Supabase
    response = (
        supabase.table("agent_tasks")
        .select(
            "agent_id,client_id,task_type,title,priority,status,"
            "created_at,started_at,completed_at"
        )
        .execute()
    )

    tasks = response.data or []

    today = now.date()

    # Check whether a task belongs to today
    def belongs_to_today(task):

        for field in (
            "created_at",
            "started_at",
            "completed_at"
        ):

            value = task.get(field)

            if not value:
                continue

            parsed = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

            if parsed.tzinfo is None:
                parsed = parsed.replace(
                    tzinfo=timezone.utc
                )

            if parsed.astimezone(TZ).date() == today:
                return True

        return False

    daily_tasks = [
        task for task in tasks
        if belongs_to_today(task)
    ]

    # Task summary
    completed = sum(
        1 for task in daily_tasks
        if (task.get("status") or "").lower() == "complete"
    )

    planned = sum(
        1 for task in daily_tasks
        if (task.get("status") or "").lower() == "planned"
    )

    progress = sum(
        1 for task in daily_tasks
        if (task.get("status") or "").lower() == "progress"
    )

    total = len(daily_tasks)

    # Build HTML table
    rows = ""

    for task in daily_tasks:

        rows += f"""
        <tr>
            <td>{html.escape(str(task.get('agent_id') or '-'))}</td>
            <td>{html.escape(str(task.get('title') or '-'))}</td>
            <td>{html.escape(str(task.get('task_type') or '-'))}</td>
            <td>{html.escape(str(task.get('priority') or '-'))}</td>
            <td>{html.escape(str(task.get('status') or '-'))}</td>
            <td>{html.escape(str(task.get('created_at') or '-'))}</td>
            <td>{html.escape(str(task.get('completed_at') or '-'))}</td>
        </tr>
        """

    if not rows:

        rows = """
        <tr>
            <td colspan="7">No tasks recorded today.</td>
        </tr>
        """

    # Create daily report
    report = f"""
    <html>
    <body>

        <h2>SEOForge AI - Daily Employee Report</h2>

        <p>
            <b>Date:</b>
            {today.strftime('%d-%m-%Y')}
        </p>

        <h3>Daily Summary</h3>

        <ul>
            <li>Total Tasks: {total}</li>
            <li>Completed: {completed}</li>
            <li>Pending (Planned): {planned}</li>
            <li>In Progress: {progress}</li>
        </ul>

        <h3>Task Details</h3>

        <table border="1" cellpadding="7" cellspacing="0">

            <tr>
                <th>Agent ID</th>
                <th>Task</th>
                <th>Task Type</th>
                <th>Priority</th>
                <th>Status</th>
                <th>Created At</th>
                <th>Completed At</th>
            </tr>

            {rows}

        </table>

        <br>

        <p>
            Generated automatically by SEOForge AI.
        </p>

    </body>
    </html>
    """

    # Prepare email
    message = MIMEText(
        report,
        "html",
        "utf-8"
    )

    message["to"] = manager_email

    message["subject"] = (
        f"SEOForge AI Daily Report - "
        f"{today.strftime('%d-%m-%Y')}"
    )

    encoded = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    # Send email
    gmail.users().messages().send(
        userId="me",
        body={"raw": encoded}
    ).execute()

    print(
        f"Daily report sent successfully to {manager_email}"
    )


if __name__ == "__main__":
    main()
