
import streamlit as st
from services.supabase_service import get_supabase_client

st.set_page_config(
    page_title="Lead Management",
    page_icon="🎯",
    layout="wide"
)

st.title("🎯 Lead Management")
st.caption("Manage, view, edit and delete individual leads.")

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

with st.expander("Add a new lead", expanded=False):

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


# ALL LEADS

st.subheader("📋 All Leads")

try:

    leads = fetch_leads()

    st.metric("Total Leads", len(leads))

    if not leads:
        st.info("No leads found. Add your first lead above.")

    else:

        for lead in leads:

            lead_id = str(lead["id"])
            company = lead.get("company_name") or "Unnamed Company"

            # INDIVIDUAL LEAD ROW

            with st.container(border=True):

                col1, col2, col3, col4 = st.columns(
                    [3, 1.2, 1, 1]
                )

                with col1:
                    st.markdown(f"**{company}**")
                    st.caption(
                        f"{lead.get('niche') or 'No category'} · "
                        f"{lead.get('city') or 'No location'}"
                    )

                with col2:
                    st.write(lead.get("status") or "New")

                with col3:
                    if st.button(
                        "👁️ View",
                        key=f"view_{lead_id}",
                        use_container_width=True
                    ):
                        current = st.session_state.get("view_lead_id")
                        st.session_state["view_lead_id"] = (
                            None if current == lead_id else lead_id
                        )
                        st.rerun()

                with col4:
                    if st.button(
                        "✏️ Edit",
                        key=f"edit_{lead_id}",
                        use_container_width=True
                    ):
                        st.session_state["edit_lead_id"] = lead_id
                        st.session_state["view_lead_id"] = None
                        st.session_state["delete_lead_id"] = None
                        st.rerun()

                # VIEW DETAILS

                if st.session_state.get("view_lead_id") == lead_id:

                    st.divider()
                    st.markdown("**Lead Details**")

                    st.write("Company:", company)
                    st.write("Website:", lead.get("website") or "Not provided")
                    st.write("Email:", lead.get("email") or "Not provided")
                    st.write("Category:", lead.get("niche") or "Not provided")
                    st.write("Location:", lead.get("city") or "Not provided")
                    st.write("Status:", lead.get("status") or "New")
                    st.write("Lead ID:", lead_id)

                    if st.button(
                        "Close Details",
                        key=f"close_view_{lead_id}"
                    ):
                        st.session_state["view_lead_id"] = None
                        st.rerun()

                # EDIT FORM

                if st.session_state.get("edit_lead_id") == lead_id:

                    st.divider()
                    st.markdown("**✏️ Edit Lead Details**")

                    with st.form(f"edit_form_{lead_id}"):

                        col1, col2 = st.columns(2)

                        with col1:
                            edit_company = st.text_input(
                                "Company Name",
                                value=company,
                                key=f"company_{lead_id}"
                            )

                            edit_website = st.text_input(
                                "Website",
                                value=lead.get("website") or "",
                                key=f"website_{lead_id}"
                            )

                            edit_email = st.text_input(
                                "Email",
                                value=lead.get("email") or "",
                                key=f"email_{lead_id}"
                            )

                        with col2:
                            edit_niche = st.text_input(
                                "Business Category",
                                value=lead.get("niche") or "",
                                key=f"niche_{lead_id}"
                            )

                            edit_city = st.text_input(
                                "City / Location",
                                value=lead.get("city") or "",
                                key=f"city_{lead_id}"
                            )

                            current_status = lead.get("status") or "New"

                            edit_status = st.selectbox(
                                "Lead Status",
                                STATUSES,
                                index=(
                                    STATUSES.index(current_status)
                                    if current_status in STATUSES else 0
                                ),
                                key=f"status_{lead_id}"
                            )

                        save = st.form_submit_button(
                            "Save Changes",
                            type="primary"
                        )

                        if save:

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
                                    }).eq("id", lead_id).execute()

                                    st.session_state["edit_lead_id"] = None
                                    st.success("Lead updated successfully!")
                                    st.rerun()

                                except Exception as e:
                                    st.error(f"Update failed: {e}")

                    if st.button(
                        "Cancel Edit",
                        key=f"cancel_edit_{lead_id}"
                    ):
                        st.session_state["edit_lead_id"] = None
                        st.rerun()

                # DELETE ACTION

                st.divider()

                if st.button(
                    "🗑️ Delete Lead",
                    key=f"delete_{lead_id}",
                    type="secondary"
                ):
                    st.session_state["delete_lead_id"] = lead_id
                    st.session_state["edit_lead_id"] = None
                    st.session_state["view_lead_id"] = None
                    st.rerun()

                if st.session_state.get("delete_lead_id") == lead_id:

                    st.warning(
                        f"Are you sure you want to delete {company}?"
                    )

                    confirm_col, cancel_col = st.columns(2)

                    with confirm_col:
                        if st.button(
                            "Yes, Delete",
                            key=f"confirm_delete_{lead_id}",
                            type="primary"
                        ):
                            try:
                                supabase.table("leads").delete().eq(
                                    "id", lead_id
                                ).execute()

                                st.session_state["delete_lead_id"] = None
                                st.success("Lead deleted successfully!")
                                st.rerun()

                            except Exception as e:
                                st.error(f"Delete failed: {e}")

                    with cancel_col:
                        if st.button(
                            "Cancel",
                            key=f"cancel_delete_{lead_id}"
                        ):
                            st.session_state["delete_lead_id"] = None
                            st.rerun()

except Exception as e:
    st.error(f"Could not load leads: {e}")
