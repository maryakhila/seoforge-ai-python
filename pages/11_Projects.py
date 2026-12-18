
import streamlit as st
from datetime import date

from services.supabase_service import get_supabase_client

st.title("📁 Project Management")
st.caption("Manage all client SEO projects.")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection not configured.")
    st.stop()


STATUSES = ["Active", "On Hold", "Completed", "Cancelled"]


# DATABASE FUNCTIONS

def fetch_projects():
    result = (
        supabase.table("projects")
        .select("*")
        .order("project_name")
        .execute()
    )
    return result.data or []


def fetch_clients():
    result = (
        supabase.table("clients")
        .select("id, company_name, website")
        .order("company_name")
        .execute()
    )
    return result.data or []


def create_project(data):
    supabase.table("projects").insert(data).execute()


def update_project(project_id, data):
    (
        supabase.table("projects")
        .update(data)
        .eq("id", project_id)
        .execute()
    )


def delete_project(project_id):
    (
        supabase.table("projects")
        .delete()
        .eq("id", project_id)
        .execute()
    )


try:
    projects = fetch_projects()
    clients = fetch_clients()
except Exception as e:
    st.error(f"Could not load projects: {e}")
    st.stop()


# OVERVIEW

st.subheader("📊 Project Overview")

active = sum(1 for p in projects if p.get("status") == "Active")
completed = sum(1 for p in projects if p.get("status") == "Completed")
on_hold = sum(1 for p in projects if p.get("status") == "On Hold")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Projects", len(projects))
c2.metric("Active Projects", active)
c3.metric("Completed", completed)
c4.metric("On Hold", on_hold)

st.divider()


# ADD PROJECT

st.subheader("➕ Create New Project")

client_options = [
    f"{c['company_name']} ({c['id']})"
    for c in clients
]

with st.expander("Add New Project"):

    with st.form("create_project_form"):

        if client_options:
            selected_client = st.selectbox(
                "Select Client",
                client_options
            )
            client = clients[client_options.index(selected_client)]
            client_id = str(client["id"])
            default_website = client.get("website") or ""
        else:
            st.warning("Add a client before creating a project.")
            client_id = None
            default_website = ""

        project_name = st.text_input("Project Name")

        website = st.text_input(
            "Project Website",
            value=default_website
        )

        description = st.text_area("Project Description")

        start_date = st.date_input(
            "Start Date",
            value=date.today()
        )

        deadline = st.date_input(
            "Project Deadline",
            value=date.today()
        )

        status = st.selectbox("Project Status", STATUSES)

        submitted = st.form_submit_button(
            "Create Project",
            use_container_width=True
        )

        if submitted:

            if not client_id:
                st.error("Please create a client first.")

            elif not project_name.strip():
                st.error("Project name is required.")

            elif deadline < start_date:
                st.error("Deadline cannot be before start date.")

            else:
                try:
                    create_project({
                        "client_id": client_id,
                        "project_name": project_name.strip(),
                        "website": website.strip(),
                        "description": description.strip(),
                        "start_date": start_date.isoformat(),
                        "deadline": deadline.isoformat(),
                        "status": status
                    })

                    st.success("Project created successfully!")
                    st.rerun()

                except Exception as e:
                    st.error(f"Could not create project: {e}")


st.divider()


# SEARCH AND FILTER

st.subheader("📂 All Projects")

search = st.text_input(
    "Search Projects",
    placeholder="Search project or website..."
)

status_filter = st.selectbox(
    "Filter by Status",
    ["All Statuses"] + STATUSES
)

filtered_projects = []

for project in projects:

    name = project.get("project_name") or ""
    website = project.get("website") or ""
    status = project.get("status") or "Active"

    if search.lower() not in (name + " " + website).lower():
        continue

    if status_filter != "All Statuses" and status != status_filter:
        continue

    filtered_projects.append(project)


st.write(f"Showing {len(filtered_projects)} projects")


# PROJECT LIST

if not filtered_projects:
    st.info("No projects found.")


for project in filtered_projects:

    project_id = str(project["id"])
    project_name = project.get("project_name") or "Untitled Project"
    client_id = str(project.get("client_id") or "")

    client_name = next(
        (
            c["company_name"]
            for c in clients
            if str(c["id"]) == client_id
        ),
        "Unknown Client"
    )

    with st.container(border=True):

        st.subheader(project_name)

        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**Client:** {client_name}")
            st.write(f"**Website:** {project.get('website') or '—'}")

        with col2:
            status = project.get("status") or "Active"

            if status == "Active":
                st.success(status)
            elif status == "Completed":
                st.success(status)
            elif status == "On Hold":
                st.warning(status)
            else:
                st.error(status)

            st.write(
                f"**Deadline:** {project.get('deadline') or '—'}"
            )

        view_col, edit_col, delete_col = st.columns(3)

        with view_col:
            if st.button("View", key=f"view_{project_id}"):
                st.session_state["view_project_id"] = (
                    None if st.session_state.get("view_project_id") == project_id
                    else project_id
                )
                st.rerun()

        with edit_col:
            if st.button("Edit", key=f"edit_{project_id}"):
                st.session_state["edit_project_id"] = project_id
                st.rerun()

        with delete_col:
            if st.button("Delete", key=f"delete_{project_id}"):
                st.session_state["delete_project_id"] = project_id
                st.rerun()


        # VIEW DETAILS

        if st.session_state.get("view_project_id") == project_id:

            st.divider()
            st.write("**Project Details**")
            st.write("Client:", client_name)
            st.write("Description:", project.get("description") or "—")
            st.write("Website:", project.get("website") or "—")
            st.write("Start Date:", project.get("start_date") or "—")
            st.write("Deadline:", project.get("deadline") or "—")
            st.write("Status:", project.get("status") or "Active")
            st.write("Project ID:", project_id)


        # EDIT PROJECT

        if st.session_state.get("edit_project_id") == project_id:

            st.divider()
            st.write("**Edit Project**")

            with st.form(f"edit_project_{project_id}"):

                new_name = st.text_input(
                    "Project Name",
                    value=project.get("project_name") or ""
                )

                new_website = st.text_input(
                    "Website",
                    value=project.get("website") or ""
                )

                new_description = st.text_area(
                    "Description",
                    value=project.get("description") or ""
                )

                new_status = st.selectbox(
                    "Status",
                    STATUSES,
                    index=STATUSES.index(
                        project.get("status")
                    ) if project.get("status") in STATUSES else 0
                )

                save = st.form_submit_button("Save Changes")

                if save:

                    if not new_name.strip():
                        st.error("Project name is required.")

                    else:
                        try:
                            update_project(project_id, {
                                "project_name": new_name.strip(),
                                "website": new_website.strip(),
                                "description": new_description.strip(),
                                "status": new_status
                            })

                            st.session_state.pop("edit_project_id", None)
                            st.success("Project updated successfully!")
                            st.rerun()

                        except Exception as e:
                            st.error(f"Update failed: {e}")

            if st.button(
                "Cancel Edit",
                key=f"cancel_edit_{project_id}"
            ):
                st.session_state.pop("edit_project_id", None)
                st.rerun()


        # DELETE CONFIRMATION

        if st.session_state.get("delete_project_id") == project_id:

            st.warning(
                f"Are you sure you want to delete '{project_name}'?"
            )

            yes_col, no_col = st.columns(2)

            with yes_col:
                if st.button(
                    "Yes, Delete",
                    key=f"confirm_delete_{project_id}"
                ):
                    try:
                        delete_project(project_id)
                        st.session_state.pop("delete_project_id", None)
                        st.success("Project deleted.")
                        st.rerun()

                    except Exception as e:
                        st.error(f"Delete failed: {e}")

            with no_col:
                if st.button(
                    "Cancel",
                    key=f"cancel_delete_{project_id}"
                ):
                    st.session_state.pop("delete_project_id", None)
                    st.rerun()


st.divider()

if st.button("🔄 Refresh Projects"):
    st.rerun()


st.caption("SEOForge AI | Admin Project Management")
