
import streamlit as st
import pandas as pd

from services.supabase_service import get_supabase_client

st.set_page_config(
    page_title="Lead Management",
    page_icon="🎯",
    layout="wide"
)

st.title("🎯 Lead Management")
st.caption("Manage, edit and qualify all agency leads.")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection unavailable.")
    st.stop()

STATUSES = [
    "New",
    "Contacted",
    "Qualified",
    "Converted",
    "Rejected"
]


# FETCH LEADS

def fetch_leads():
    result = (
        supabase.table("leads")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return result.data or []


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
        status = st.selectbox("Lead Status", STATUSES)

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


# DISPLAY AND MANAGE LEADS

st.subheader("📋 All Leads")

try:

    leads = fetch_leads()

    st.metric("Total Leads", len(leads))

    if leads:

        df = pd.DataFrame(leads)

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

        lead_options = {
            f"{lead['company_name']} ({lead['id']})": lead
            for lead in leads
        }

        selected_label = st.selectbox(
            "Select a Lead to Manage",
            list(lead_options.keys())
        )

        selected_lead = lead_options[selected_label]
        selected_id = selected_lead["id"]

        # EDIT LEAD

        st.subheader("✏️ Edit Lead Details")

        with st.form("edit_lead_form"):

            col1, col2 = st.columns(2)

            with col1:
                edit_company = st.text_input(
                    "Company Name",
                    value=selected_lead.get("company_name") or ""
                )

                edit_website = st.text_input(
                    "Website",
                    value=selected_lead.get("website") or ""
                )

                edit_email = st.text_input(
                    "Email",
                    value=selected_lead.get("email") or ""
                )

            with col2:
                edit_niche = st.text_input(
                    "Business Category",
                    value=selected_lead.get("niche") or ""
                )

                edit_city = st.text_input(
                    "City / Location",
                    value=selected_lead.get("city") or ""
                )

                current_status = selected_lead.get("status") or "New"

                edit_status = st.selectbox(
                    "Lead Status",
                    STATUSES,
                    index=(
                        STATUSES.index(current_status)
                        if current_status in STATUSES else 0
                    )
                )

            update_button = st.form_submit_button(
                "Save Changes",
                type="primary"
            )

            if update_button:

                if not edit_company.strip():
                    st.error("Company Name is required.")

                else:
                    try:
                        supabase.table("leads").update({
                            "company_name": edit_company.strip(),
                            "website": edit_website.strip() or None,
                            "email": edit_email.strip() or None,
                            "niche": edit_niche.strip() or None,
                            "city": edit_city.strip() or None,
                            "status": edit_status
                        }).eq("id", selected_id).execute()

                        st.success("Lead updated successfully!")
                        st.rerun()

                    except Exception as e:
                        st.error(f"Update failed: {e}")

        st.divider()

        # DELETE LEAD

        st.subheader("🗑️ Delete Lead")

        confirm_delete = st.checkbox(
            f"I confirm deleting {selected_lead['company_name']}"
        )

        if st.button(
            "Delete Selected Lead",
            type="secondary",
            disabled=not confirm_delete
        ):

            try:
                supabase.table("leads").delete().eq(
                    "id", selected_id
                ).execute()

                st.success("Lead deleted successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Delete failed: {e}")

    else:
        st.info("No leads found. Add your first lead above.")

except Exception as e:
    st.error(f"Could not load leads: {e}")
