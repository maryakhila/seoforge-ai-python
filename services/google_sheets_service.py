
import streamlit as st
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build


SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def get_sheets_service():
    config = dict(st.secrets["google_sheets"])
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

        task_id = str(task.get("task_id", "")).strip()

        values = [[
            task_id,
            task.get("agent_id", ""),
            task.get("title", ""),
            task.get("task_type", ""),
            task.get("priority", ""),
            task.get("status", ""),
            task.get("output_summary", ""),
            json.dumps(
                task.get("output_payload", {}),
                ensure_ascii=False
            ),
            task.get("completed_at", "")
        ]]

        # നിലവിലുള്ള Task IDs വായിക്കുക
        result = service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range="Sheet1!A2:A"
        ).execute()

        existing_ids = result.get("values", [])

        # Task ID ഉണ്ടെങ്കിൽ നിലവിലുള്ള row കണ്ടെത്തുക
        matching_row = None

        if task_id:
            for index, row in enumerate(existing_ids):
                if row and str(row[0]).strip() == task_id:
                    matching_row = index + 2
                    break

        if matching_row:
            # നിലവിലുള്ള row update ചെയ്യുക
            service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=f"Sheet1!A{matching_row}:I{matching_row}",
                valueInputOption="USER_ENTERED",
                body={"values": values}
            ).execute()

            return True, "Existing task updated in Google Sheets."

        else:
            # Task ID ഇല്ലെങ്കിൽ പുതിയ row ചേർക്കുക
            service.spreadsheets().values().append(
                spreadsheetId=spreadsheet_id,
                range="Sheet1!A:I",
                valueInputOption="USER_ENTERED",
                insertDataOption="INSERT_ROWS",
                body={"values": values}
            ).execute()

            return True, "New task saved to Google Sheets."

    except Exception as e:
        return False, str(e)
