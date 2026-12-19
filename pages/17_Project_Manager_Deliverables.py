
import streamlit as st
from datetime import date

from services.supabase_service import get_supabase_client


st.set_page_config(
    page_title="Deliverables Management",
    page_icon="📦",
    layout="wide"
)

st.title("📦 Deliverables Management")
st.caption("Create, review and manage client deliverables.")


# DATABASE CONNECTION

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection is not configured.")
    st.stop()


# LOAD CLIENTS

try:
    clients_result = (
        supabase.table("clients")
        .select("id, company_name")
        .order("company_name")
        .execute()
    )

    clients = clients_result.data or []

except Exception as e:
    st.error(f"Could not load clients: {e}")
    st.stop()


# CREATE DELIVERABLE

st.subheader("Create New Deliverable")

if not clients:

    st.warning("Please add a client before creating a deliverable.")

else:

    client_options = {
        f"{client.get('company_name', 'Unnamed Client')} ({client.get('id')})":
        str(client.get("id"))
        for client in clients
    }

    with st.form("create_deliverable_form"):

        selected_client = st.selectbox(
            "Select Client",
            list(client_options.keys())
        )

        deliverable_type = st.selectbox(
            "Deliverable Type",
            [
                "SEO Audit",
                "Keyword Research",
                "SEO Content",
                "Technical SEO Report",
                "Website Development",
                "Backlink Report",
                "AEO / GEO Report",
                "Other"
            ]
        )

        title = st.text_input(
            "Deliverable Title"
        )

        live_url = st.text_input(
            "Live URL (optional)"
        )

        output_summary = st.text_area(
            "Deliverable Description / Summary"
        )

        deliverable_status = st.selectbox(
            "Status",
            ["Draft", "In Review", "Approved", "Delivered"]
        )

        submitted = st.form_submit_button(
            "Save Deliverable",
            type="primary",
            use_container_width=True
        )

        if submitted:

            if not title.strip():
                st.error("Please enter a deliverable title.")

            elif not output_summary.strip():
                st.error("Please enter a description.")

            else:

                deliverable_data = {
                    "client_id": client_options[selected_client],
                    "type": deliverable_type,
                    "title": title.strip(),
                    "live_url": live_url.strip() or None,
                    "output_summary": output_summary.strip(),
                    "status": deliverable_status
                }

                try:

                    result = (
                        supabase.table("deliverables")
                        .insert(deliverable_data)
                        .execute()
                    )

                    if result.data:
                        st.success("Deliverable saved successfully!")

                    else:
                        st.error("Deliverable could not be saved.")

                except Exception as e:
                    st.error(f"Save failed: {e}")


st.divider()


# LOAD SAVED DELIVERABLES

st.subheader("Saved Deliverables")

try:

    result = (
        supabase.table("deliverables")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )

    deliverables = result.data or []

except Exception as e:

    st.error(f"Could not load deliverables: {e}")
    st.stop()


# METRICS

total = len(deliverables)

approved = sum(
    1 for item in deliverables
    if item.get("status") == "Approved"
)

delivered = sum(
    1 for item in deliverables
    if item.get("status") == "Delivered"
)

in_review = sum(
    1 for item in deliverables
    if item.get("status") == "In Review"
)


cols = st.columns(4)

cols[0].metric("Total", total)
cols[1].metric("In Review", in_review)
cols[2].metric("Approved", approved)
cols[3].metric("Delivered", delivered)


# DISPLAY DELIVERABLES

if deliverables:

    for item in deliverables:

        client_name = next(
            (
                client.get("company_name")
                for client in clients
                if str(client.get("id")) == str(item.get("client_id"))
            ),
            "Unknown Client"
        )

        with st.expander(
            f"{item.get('title', 'Untitled')} — {client_name}"
        ):

            st.write("**Type:**", item.get("type"))
            st.write("**Status:**", item.get("status"))
            st.write("**Created:**", item.get("created_at"))

            st.write("**Summary:**")
            st.write(item.get("output_summary") or "No summary")

            if item.get("live_url"):
                st.markdown(
                    f"[Open Deliverable]({item.get('live_url')})"
                )

            # UPDATE STATUS

            status_options = [
                "Draft",
                "In Review",
                "Approved",
                "Delivered"
            ]

            current_status = item.get("status") or "Draft"

            if current_status not in status_options:
                current_status = "Draft"

            new_status = st.selectbox(
                "Update Status",
                status_options,
                index=status_options.index(current_status),
                key=f"status_{item.get('id')}"
            )

            if st.button(
                "Update Status",
                key=f"update_{item.get('id')}"
            ):

                try:

                    update_result = (
                        supabase.table("deliverables")
                        .update({"status": new_status})
                        .eq("id", item.get("id"))
                        .execute()
                    )

                    if update_result.data:
                        st.success("Status updated!")
                        st.rerun()

                    else:
                        st.error("Status update failed.")

                except Exception as e:
                    st.error(f"Update failed: {e}")

else:

    st.info("No deliverables available yet.")


st.caption(
    "Deliverables are stored in Supabase. "
    "Automatic AI-generated deliverable publishing is not yet implemented."
)
