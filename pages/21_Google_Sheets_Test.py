
import streamlit as st
from services.google_sheets_service import get_sheets_service

st.title("Google Sheets Connection Test")

if st.button("Test Google Sheets Connection"):
    try:
        spreadsheet_id = st.secrets["google_sheets"]["spreadsheet_id"]
        service = get_sheets_service()

        result = service.spreadsheets().get(
            spreadsheetId=spreadsheet_id
        ).execute()

        st.success("Google Sheets Connected Successfully!")
        st.write("Spreadsheet:", result.get("properties", {}).get("title"))

        sheets = result.get("sheets", [])
        st.write("Available tabs:")
        for sheet in sheets:
            st.write(sheet["properties"]["title"])

    except Exception as e:
        st.error(f"Connection failed: {e}")
