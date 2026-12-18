
import streamlit as st

from services.supabase_service import get_supabase_client
from services.gemini_service import is_gemini_configured

st.title("⚙️ Agency Settings")
st.caption("Manage SEOForge AI agency configuration.")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection not configured.")
    st.stop()


# LOAD SETTINGS

def load_settings():
    result = (
        supabase.table("agency_settings")
        .select("*")
        .eq("id", 1)
        .execute()
    )

    if result.data:
        return result.data[0]

    return {
        "id": 1,
        "agency_name": "SEOForge AI",
        "agency_email": "",
        "agency_website": "",
        "timezone": "Europe/Riga",
        "currency": "EUR"
    }


def save_settings(data):
    supabase.table("agency_settings").upsert(
        data,
        on_conflict="id"
    ).execute()


try:
    settings = load_settings()
except Exception as e:
    st.error(f"Could not load settings: {e}")
    st.stop()


# AGENCY PROFILE

st.subheader("🏢 Agency Profile")

with st.form("agency_profile_form"):

    agency_name = st.text_input(
        "Agency Name",
        value=settings.get("agency_name") or "SEOForge AI"
    )

    agency_email = st.text_input(
        "Agency Email",
        value=settings.get("agency_email") or ""
    )

    agency_website = st.text_input(
        "Agency Website",
        value=settings.get("agency_website") or ""
    )

    st.divider()

    st.subheader("🌍 General Settings")

    timezone_options = [
        "Europe/Riga",
        "Europe/London",
        "Europe/Berlin",
        "Europe/Paris",
        "Asia/Kolkata",
        "America/New_York",
        "UTC"
    ]

    current_timezone = settings.get("timezone") or "Europe/Riga"

    timezone_index = (
        timezone_options.index(current_timezone)
        if current_timezone in timezone_options else 0
    )

    timezone = st.selectbox(
        "Timezone",
        timezone_options,
        index=timezone_index
    )

    currency = st.selectbox(
        "Default Currency",
        ["EUR", "USD", "GBP", "INR"],
        index=["EUR", "USD", "GBP", "INR"].index(
            settings.get("currency", "EUR")
        ) if settings.get("currency", "EUR") in [
            "EUR", "USD", "GBP", "INR"
        ] else 0
    )

    save_button = st.form_submit_button(
        "💾 Save Settings",
        use_container_width=True
    )

    if save_button:

        if not agency_name.strip():
            st.error("Agency name is required.")

        else:
            try:
                save_settings({
                    "id": 1,
                    "agency_name": agency_name.strip(),
                    "agency_email": agency_email.strip(),
                    "agency_website": agency_website.strip(),
                    "timezone": timezone,
                    "currency": currency
                })

                st.success("Agency settings saved successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Could not save settings: {e}")


st.divider()


# AI CONFIGURATION

st.subheader("🤖 AI Configuration")

st.write(
    "Gemini API:",
    "🟢 Configured" if is_gemini_configured()
    else "🔴 Not Configured"
)

st.metric("Configured AI Employees", 8)

st.caption(
    "AI employee configuration is currently managed "
    "through the application code."
)


st.divider()


# SYSTEM STATUS

st.subheader("🖥️ System Information")

try:
    supabase.table("user_profiles").select("id").limit(1).execute()
    st.success("Supabase Database: Connected")
except Exception as e:
    st.error(f"Supabase Database: Connection Error - {e}")


st.write("Application: SEOForge AI")
st.write("Dashboard: Admin")
st.write("Framework: Python + Streamlit")

st.divider()

if st.button("🔄 Refresh Settings"):
    st.rerun()

st.caption("SEOForge AI | Agency Settings")
