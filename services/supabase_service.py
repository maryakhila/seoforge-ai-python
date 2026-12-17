
import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


def get_supabase_client():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_KEY")

    if not url:
        try:
            url = st.secrets.get("SUPABASE_URL")
        except Exception:
            url = None

    if not key:
        try:
            key = st.secrets.get("SUPABASE_SERVICE_KEY")
        except Exception:
            key = None

    if not url or not key:
        return None

    from supabase import create_client

    return create_client(url, key)
