
import streamlit as st
from services.supabase_service import get_supabase_client

st.title("👥 Client Management")
st.caption("Manage all agency clients.")

STATUSES = ["Active", "Inactive", "On Hold", "Completed"]


def get_clients():
    try:
        supabase = get_supabase_client()
        if supabase is None:
            st.error("Supabase connection not configured.")
            return []

        result = (
            supabase.table("clients")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []

    except Exception as e:
        st.error(f"Could not load clients: {e}")
        return []


def add_client(company_name, email, website, status):
    supabase = get_supabase_client()

    supabase.table("clients").insert({
        "company_name": company_name,
        "email": email or None,
        "website": website or None,
        "status": status
    }).execute()


def update_client(client_id, company_name, email, website, status):
    supabase = get_supabase_client()

    supabase.table("clients").update({
        "company_name": company_name,
        "email": email or None,
        "website": website or None,
        "status": status
    }).eq("id", client_id).execute()


def delete_client(client_id):
    supabase = get_supabase_client()
    supabase.table("clients").delete().eq("id", client_id).execute()


# ADD CLIENT

with st.expander("➕ Add New Client"):
    with st.form("add_client_form"):
        company_name = st.text_input("Company / Business Name")
        email = st.text_input("Contact Email")
        website = st.text_input("Website URL")
        status = st.selectbox("Status", STATUSES)

        submitted = st.form_submit_button(
            "Save Client",
            use_container_width=True
        )

        if submitted:
            if not company_name.strip():
                st.error("Company name is required.")
            else:
                try:
                    add_client(
                        company_name.strip(),
                        email.strip(),
                        website.strip(),
                        status
                    )
                    st.success("Client added successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not add client: {e}")


st.divider()

# CLIENT LIST

clients = get_clients()

st.subheader(f"All Clients ({len(clients)})")

search = st.text_input("🔍 Search clients", placeholder="Search company name...")

filtered_clients = [
    client for client in clients
    if search.lower() in client.get("company_name", "").lower()
]

if not filtered_clients:
    st.info("No clients found. Add your first client above.")

for client in filtered_clients:
    client_id = str(client["id"])

    with st.container(border=True):
        col1, col2, col3 = st.columns([3, 1, 2])

        with col1:
            st.subheader(client.get("company_name", "Unnamed Client"))
            st.caption(client.get("website") or "No website")

        with col2:
            st.write(client.get("status", "Active"))

        with col3:
            view_col, edit_col, delete_col = st.columns(3)

            with view_col:
                if st.button("View", key=f"view_{client_id}"):
                    st.session_state["view_client_id"] = client_id

            with edit_col:
                if st.button("Edit", key=f"edit_{client_id}"):
                    st.session_state["edit_client_id"] = client_id

            with delete_col:
                if st.button("Delete", key=f"delete_{client_id}"):
                    st.session_state["delete_client_id"] = client_id

        # VIEW CLIENT

        if st.session_state.get("view_client_id") == client_id:
            st.divider()
            st.write("**Client Details**")
            st.write("Company:", client.get("company_name"))
            st.write("Email:", client.get("email") or "Not provided")
            st.write("Website:", client.get("website") or "Not provided")
            st.write("Status:", client.get("status"))
            st.write("Client ID:", client_id)

            if st.button("Close Details", key=f"close_view_{client_id}"):
                del st.session_state["view_client_id"]
                st.rerun()

        # EDIT CLIENT

        if st.session_state.get("edit_client_id") == client_id:
            st.divider()
            st.write("**Edit Client**")

            with st.form(f"edit_form_{client_id}"):
                new_name = st.text_input(
                    "Company Name",
                    value=client.get("company_name", "")
                )
                new_email = st.text_input(
                    "Contact Email",
                    value=client.get("email") or ""
                )
                new_website = st.text_input(
                    "Website",
                    value=client.get("website") or ""
                )
                new_status = st.selectbox(
                    "Status",
                    STATUSES,
                    index=(
                        STATUSES.index(client["status"])
                        if client.get("status") in STATUSES else 0
                    )
                )

                save = st.form_submit_button("Save Changes")
                cancel = st.form_submit_button("Cancel")

                if save:
                    if not new_name.strip():
                        st.error("Company name is required.")
                    else:
                        try:
                            update_client(
                                client_id,
                                new_name.strip(),
                                new_email.strip(),
                                new_website.strip(),
                                new_status
                            )
                            st.session_state.pop("edit_client_id", None)
                            st.success("Client updated successfully!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Update failed: {e}")

                if cancel:
                    st.session_state.pop("edit_client_id", None)
                    st.rerun()

        # DELETE CLIENT

        if st.session_state.get("delete_client_id") == client_id:
            st.warning(
                "Are you sure you want to delete this client?"
            )

            yes_col, no_col = st.columns(2)

            with yes_col:
                if st.button("Yes, Delete", key=f"confirm_delete_{client_id}"):
                    try:
                        delete_client(client_id)
                        st.session_state.pop("delete_client_id", None)
                        st.success("Client deleted successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Delete failed: {e}")

            with no_col:
                if st.button("Cancel", key=f"cancel_delete_{client_id}"):
                    st.session_state.pop("delete_client_id", None)
                    st.rerun()
