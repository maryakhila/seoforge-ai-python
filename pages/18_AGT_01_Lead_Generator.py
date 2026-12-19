
import streamlit as st
import pandas as pd

from services.supabase_service import get_supabase_client


st.title("🎯 AGT-01 Lead Generator")
st.caption("AI Employee Dashboard")

st.divider()

# --------------------------------
# DATABASE CONNECTION
# --------------------------------

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection failed.")
    st.stop()


# --------------------------------
# LOAD LEADS
# --------------------------------

try:
    response = (
        supabase.table("leads")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )

    leads = response.data or []

except Exception as e:
    st.error(f"Could not load leads: {e}")
    leads = []


# --------------------------------
# DASHBOARD METRICS
# --------------------------------

total_leads = len(leads)

new_leads = sum(
    1 for lead in leads
    if str(lead.get("status", "")).lower() == "new"
)

qualified_leads = sum(
    1 for lead in leads
    if str(lead.get("status", "")).lower() == "qualified"
)

col1, col2, col3 = st.columns(3)

col1.metric("Total Leads", total_leads)
col2.metric("New Leads", new_leads)
col3.metric("Qualified Leads", qualified_leads)

st.divider()


# --------------------------------
# GENERATE LEADS
# --------------------------------

st.subheader("🔍 Generate New Leads")

with st.form("lead_generation_form"):

    niche = st.text_input(
        "Business Niche",
        placeholder="Example: Dental Clinics"
    )

    location = st.text_input(
        "Location",
        placeholder="Example: Riga, Latvia"
    )

    website_required = st.checkbox(
        "Find business websites",
        value=True
    )

    email_required = st.checkbox(
        "Find business emails",
        value=True
    )

    generate = st.form_submit_button(
        "🚀 Generate Leads",
        type="primary"
    )

    if generate:

        if not niche or not location:
            st.warning("Enter business niche and location.")

        else:
            st.session_state["agt01_niche"] = niche
            st.session_state["agt01_location"] = location

            st.info(
                "Search details saved. "
                "Lead collection integration is the next step."
            )


st.divider()


# --------------------------------
# LEAD HISTORY
# --------------------------------

st.subheader("📋 Lead History")

if leads:

    df = pd.DataFrame(leads)

    display_columns = [
        column for column in [
            "company_name",
            "website",
            "email",
            "niche",
            "city",
            "status",
            "created_at"
        ]
        if column in df.columns
    ]

    st.dataframe(
        df[display_columns],
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No leads saved yet.")
