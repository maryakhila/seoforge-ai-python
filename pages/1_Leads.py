
import streamlit as st
import pandas as pd

from services.supabase_service import get_supabase_client

st.set_page_config(page_title="Lead Management", page_icon="🎯", layout="wide")

st.title("🎯 Lead Management")
st.caption("Manage and qualify agency leads.")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection unavailable.")
    st.stop()


# ADD NEW LEAD

st.subheader("➕ Add New Lead")

with st.form("add_lead_form"):

    col1, col2 = st.columns(2)

    with col1:
        company_name = st.text_input("Company Name")
        website = st.text_input("Website")
        email = st.text_input("Email")

    with col2:
        niche = st.text_input("Business Category")
        city = st.text_input("City / Location")
        status = st.selectbox(
            "Lead Status",
            ["New", "Contacted", "Qualified", "Converted", "Rejected"]
        )

    submitted = st.form_submit_button(
        "Save Lead",
        type="primary"
    )

    if submitted:

        if not company_name.strip():
            st.error("Company Name is required.")

        else:
            try:
                supabase.table("leads").insert({
                    "company_name": company_name.strip(),
                    "website": website.strip() or None,
                    "email": email.strip() or None,
                    "niche": niche.strip() or None,
                    "city": city.strip() or None,
                    "status": status
                }).execute()

                st.success("Lead saved successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Could not save lead: {e}")


st.divider()


# DISPLAY LEADS

st.subheader("📋 All Leads")

try:

    result = (
        supabase.table("leads")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )

    leads = result.data or []

    if leads:

        df = pd.DataFrame(leads)

        st.metric("Total Leads", len(leads))

        display_columns = [
            col for col in [
                "company_name",
                "website",
                "email",
                "niche",
                "city",
                "status"
            ]
            if col in df.columns
        ]

        st.dataframe(
            df[display_columns],
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # UPDATE LEAD STATUS

        st.subheader("✏️ Update Lead Status")

        lead_options = {
            f"{lead['company_name']} ({lead['id']})": lead["id"]
            for lead in leads
        }

        selected_lead = st.selectbox(
            "Select Lead",
            list(lead_options.keys())
        )

        selected_id = lead_options[selected_lead]

        new_status = st.selectbox(
            "New Status",
            ["New", "Contacted", "Qualified", "Converted", "Rejected"],
            key="new_lead_status"
        )

        if st.button("Update Status"):

            try:
                supabase.table("leads").update({
                    "status": new_status
                }).eq("id", selected_id).execute()

                st.success("Lead status updated!")
                st.rerun()

            except Exception as e:
                st.error(f"Update failed: {e}")

    else:
        st.info("No leads found. Add your first lead above.")

except Exception as e:
    st.error(f"Could not load leads: {e}")
