
import streamlit as st
import base64

from email.mime.text import MIMEText
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from services.supabase_service import get_supabase_client

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send"
]


def get_oauth_config():
    return {
        "web": {
            "client_id": st.secrets["gmail"]["client_id"],
            "client_secret": st.secrets["gmail"]["client_secret"],
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [
                st.secrets["gmail"]["redirect_uri"]
            ]
        }
    }




def create_auth_url():
    redirect_uri = st.secrets["gmail"]["redirect_uri"]

    flow = Flow.from_client_config(
        get_oauth_config(),
        scopes=SCOPES,
        redirect_uri=redirect_uri
    )

    url, state = flow.authorization_url(
        access_type="offline",
        prompt="consent",
        include_granted_scopes="true"
    )

    st.session_state["gmail_oauth_state"] = state
    st.session_state["gmail_oauth_code_verifier"] = flow.code_verifier

    return url





def complete_auth(code, state):
    saved_state = st.session_state.get("gmail_oauth_state")
    code_verifier = st.session_state.get(
        "gmail_oauth_code_verifier"
    )

    if not saved_state or state != saved_state:
        raise ValueError(
            "OAuth session expired. Please click Connect Gmail again."
        )

    if not code_verifier:
        raise ValueError(
            "OAuth code verifier missing. Please reconnect Gmail."
        )

    flow = Flow.from_client_config(
        get_oauth_config(),
        scopes=SCOPES,
        state=state,
        redirect_uri=st.secrets["gmail"]["redirect_uri"],
        code_verifier=code_verifier
    )

    flow.fetch_token(code=code)

    credentials = flow.credentials

    if not credentials.refresh_token:
        raise ValueError("Refresh token not received")

    return credentials.refresh_token



def get_gmail_service():
    config = st.secrets["gmail"]

    credentials = Credentials(
        token=None,
        refresh_token=config["refresh_token"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=config["client_id"],
        client_secret=config["client_secret"],
        scopes=SCOPES
    )

    credentials.refresh(Request())

    return build(
        "gmail",
        "v1",
        credentials=credentials
    )


def send_email(to_email, subject, body):
    service = get_gmail_service()

    message = MIMEText(body, "plain", "utf-8")
    message["to"] = to_email
    message["subject"] = subject

    encoded = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    return service.users().messages().send(
        userId="me",
        body={"raw": encoded}
    ).execute()



def integration_status():
    try:
        if st.secrets["gmail"].get("refresh_token"):
            return "Connected — Gmail credentials configured."

        return "Not connected — Gmail authorization required."

    except Exception as e:
        return f"Not connected — Error: {e}"

