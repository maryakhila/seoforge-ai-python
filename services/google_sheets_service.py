
import streamlit as st
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build


SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def get_sheets_service():
    config = dict(st.secrets["google_sheets"])

    # Spreadsheet ID credentials-ൽ നിന്ന് ഒഴിവാക്കുക
    config.pop("spreadsheet_id", None)

    credentials = service_account.Credentials.from_service_account_info(
        config,
        scopes=SCOPES
    )

    return build("sheets", "v4", credentials=credentials)


def save_task_to_sheet(task):
    try:
        spreadsheet_id = st.secrets["google_sheets"]["spreadsheet_id"]
        service = get_sheets_service()

        values = [[
            task.get("task_id", ""),
            task.get("agent_id", ""),
            task.get("title", ""),
            task.get("task_type", ""),
            task.get("priority", ""),
            task.get("status", ""),
            task.get("output_summary", ""),
            json.dumps(task.get("output_payload", {}), ensure_ascii=False),
            task.get("completed_at", "")
        ]]

        service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range="Sheet1!A:I",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": values}
        ).execute()

        return True, "Task saved to Google Sheets."

    except Exception as e:
        return False, str(e)
