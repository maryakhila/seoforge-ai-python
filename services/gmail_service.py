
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

    supabase = get_supabase_client()
    if supabase is None:
        raise RuntimeError("Supabase connection is not configured.")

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

    code_verifier = flow.code_verifier

    if not code_verifier:
        raise RuntimeError("OAuth code verifier was not generated.")

    supabase.table("gmail_oauth_states").insert({
        "state": state,
        "code_verifier": code_verifier
    }).execute()

    return url



def complete_auth(code, state):
    supabase = get_supabase_client()

    if supabase is None:
        raise RuntimeError("Supabase connection is not configured.")

    response = (
        supabase.table("gmail_oauth_states")
        .select("state, code_verifier")
        .eq("state", state)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError("OAuth session expired. Please connect Gmail again.")

    saved = response.data[0]

    flow = Flow.from_client_config(
        get_oauth_config(),
        scopes=SCOPES,
        state=state,
        redirect_uri=st.secrets["gmail"]["redirect_uri"],
        code_verifier=saved["code_verifier"]
    )

    flow.fetch_token(code=code)
    credentials = flow.credentials

    if not credentials.refresh_token:
        raise ValueError("Refresh token not received.")

    # Save Gmail token securely in Supabase
    supabase.table("gmail_integrations").upsert({
        "id": 1,
        "refresh_token": credentials.refresh_token
    }, on_conflict="id").execute()

    # Delete used OAuth state
    (
        supabase.table("gmail_oauth_states")
        .delete()
        .eq("state", state)
        .execute()
    )

    return "Gmail token saved successfully."



def get_gmail_service():
    supabase = get_supabase_client()

    if supabase is None:
        raise RuntimeError("Supabase connection is not configured.")

    response = (
        supabase.table("gmail_integrations")
        .select("refresh_token")
        .eq("id", 1)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError("Gmail is not connected. Connect Gmail first.")

    config = st.secrets["gmail"]

    credentials = Credentials(
        token=None,
        refresh_token=response.data[0]["refresh_token"],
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
        supabase = get_supabase_client()

        if supabase is None:
            return "Not connected — Supabase unavailable."

        response = (
            supabase.table("gmail_integrations")
            .select("id")
            .eq("id", 1)
            .limit(1)
            .execute()
        )

        if response.data:
            return "Connected — Gmail account successfully linked."

        return "Not connected — Please connect Gmail."

    except Exception as e:
        return f"Connection status error: {e}"
