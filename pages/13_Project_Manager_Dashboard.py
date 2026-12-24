
import streamlit as st

from services.supabase_service import get_supabase_client
from services.google_sheets_service import (
    get_sheets_service,
    save_task_to_sheet
)


# ==================================================
# PAGE
# ==================================================

st.title("📊 Project Manager Dashboard")
st.caption("Welcome to your Project Management Workspace")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection failed.")
    st.stop()


# ==================================================
# DATABASE HELPERS
# ==================================================

def get_count(table, statuses=None):

    try:
        query = supabase.table(table).select(
            "*", count="exact"
        )

        if statuses:
            query = query.in_("status", statuses)

        result = query.execute()

        return result.count or 0

    except Exception:
        return 0


# ==================================================
# SIDEBAR MENU
# ==================================================

menu = st.sidebar.radio(
    "Project Manager Menu",
    [
        "Overview",
        "My Projects"
    ],
    key="project_manager_menu"
)


# ==================================================
# OVERVIEW
# ==================================================

if menu == "Overview":

    st.subheader("📊 Project Overview")

    cols = st.columns(4)

    cols[0].metric(
        "Total Projects",
        get_count("projects")
    )

    cols[1].metric(
        "Pending Tasks",
        get_count(
            "agent_tasks",
            ["Planned", "Pending"]
        )
    )

    cols[2].metric(
        "In Progress",
        get_count(
            "agent_tasks",
            ["In Progress"]
        )
    )

    cols[3].metric(
        "Completed Tasks",
        get_count(
            "agent_tasks",
            ["Completed", "Done"]
        )
    )

    st.divider()

    # ==============================================
    # GOOGLE SHEETS INTEGRATION
    # ==============================================

    st.subheader("📊 Google Sheets Integration")

    try:

        spreadsheet_id = st.secrets[
            "google_sheets"
        ]["spreadsheet_id"]

        sheets_service = get_sheets_service()

        sheet_info = sheets_service.spreadsheets().get(
            spreadsheetId=spreadsheet_id
        ).execute()

        sheet_title = sheet_info.get(
            "properties", {}
        ).get("title", "Google Sheet")

        st.success(
            f"Google Sheets Connected: {sheet_title}"
        )

        st.markdown(
            f"[Open Google Sheet](https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit)"
        )

        if st.button(
            "🔄 Sync All Tasks to Google Sheets",
            use_container_width=True
        ):

            with st.spinner("Syncing tasks to Google Sheets..."):

                result = (
                    supabase.table("agent_tasks")
                    .select("*")
                    .execute()
                )

                tasks_to_sync = result.data or []

                success_count = 0
                failed_count = 0
                errors = []

                for task in tasks_to_sync:

                    ok, message = save_task_to_sheet(task)

                    if ok:
                        success_count += 1

                    else:
                        failed_count += 1
                        errors.append(message)

            st.success(
                f"Successfully synced: {success_count}"
            )

            if failed_count:

                st.error(
                    f"Failed to sync: {failed_count}"
                )

                for error in errors[:5]:
                    st.write(error)

            if not tasks_to_sync:
                st.info("No tasks available to sync.")

    except Exception as e:

        st.error(
            f"Google Sheets connection failed: {e}"
        )

    st.divider()

    # ==============================================
    # RECENT AI EMPLOYEE TASKS
    # ==============================================

    st.subheader("Recent AI Employee Tasks")

    try:

        result = (
            supabase.table("agent_tasks")
            .select("*")
            .order("created_at", desc=True)
            .limit(20)
            .execute()
        )

        tasks = result.data or []

        if tasks:

            for task in tasks:

                agent = task.get(
                    "agent_id"
                ) or "Unknown Agent"

                title = task.get(
                    "title"
                ) or "Untitled Task"

                with st.expander(
                    f"{agent} — {title}"
                ):

                    st.write(
                        "**Task ID:**",
                        task.get("task_id")
                    )

                    st.write(
                        "**Status:**",
                        task.get("status")
                    )

                    st.write(
                        "**Priority:**",
                        task.get("priority")
                    )

                    st.write(
                        "**Description:**",
                        task.get("description")
                    )

                    st.write(
                        "**Output:**",
                        task.get("output_summary")
                        or "Not completed yet"
                    )

        else:

            st.info("No tasks available.")

    except Exception as e:

        st.error(
            f"Could not load tasks: {e}"
        )


# ==================================================
# MY PROJECTS
# ==================================================

elif menu == "My Projects":

    st.subheader("📁 My Projects")

    tab1, tab2 = st.tabs(
        [
            "Create Project",
            "All Projects"
        ]
    )


    # ----------------------------------------------
    # CREATE PROJECT
    # ----------------------------------------------

    with tab1:

        st.write("Create a new client project.")

        try:

            clients_result = (
                supabase.table("clients")
                .select("id, company_name, website")
                .order("company_name")
                .execute()
            )

            clients = clients_result.data or []

        except Exception as e:

            st.error(
                f"Could not load clients: {e}"
            )

            clients = []


        if not clients:

            st.warning(
                "Please add a client in the Admin Dashboard first."
            )

        else:

            client_options = {
                f"{c['company_name']} ({c.get('website') or 'No website'})": c
                for c in clients
            }

            with st.form("create_project_form"):

                selected_client = st.selectbox(
                    "Select Client",
                    list(client_options.keys())
                )

                project_name = st.text_input(
                    "Project Name"
                )

                website = st.text_input(
                    "Website"
                )

                description = st.text_area(
                    "Project Description"
                )

                col1, col2 = st.columns(2)

                with col1:

                    start_date = st.date_input(
                        "Start Date"
                    )

                with col2:

                    deadline = st.date_input(
                        "Deadline"
                    )

                submitted = st.form_submit_button(
                    "Create Project",
                    use_container_width=True
                )


                if submitted:

                    if not project_name.strip():

                        st.error(
                            "Please enter a project name."
                        )

                    else:

                        client = client_options[
                            selected_client
                        ]

                        project_data = {
                            "client_id": str(client["id"]),
                            "project_name": project_name.strip(),
                            "website": (
                                website.strip()
                                or client.get("website")
                            ),
                            "description": description.strip(),
                            "start_date": start_date.isoformat(),
                            "deadline": deadline.isoformat(),
                            "status": "Active"
                        }

                        try:

                            supabase.table(
                                "projects"
                            ).insert(
                                project_data
                            ).execute()

                            st.success(
                                "Project created successfully!"
                            )

                            st.rerun()

                        except Exception as e:

                            st.error(
                                f"Project creation failed: {e}"
                            )


    # ----------------------------------------------
    # ALL PROJECTS
    # ----------------------------------------------

    with tab2:

        try:

            result = (
                supabase.table("projects")
                .select("*")
                .order("created_at", desc=True)
                .execute()
            )

            projects = result.data or []

        except Exception as e:

            st.error(
                f"Could not load projects: {e}"
            )

            projects = []


        if not projects:

            st.info("No projects created yet.")

        else:

            search = st.text_input(
                "Search Projects",
                placeholder="Search by project name or website..."
            )

            for project in projects:

                name = (
                    project.get("project_name")
                    or "Untitled Project"
                )

                site = project.get("website") or ""

                if search.lower() not in f"{name} {site}".lower():
                    continue

                with st.expander(
                    f"📁 {name}"
                ):

                    st.write(
                        "**Website:**",
                        site
                    )

                    st.write(
                        "**Description:**",
                        project.get("description")
                        or "No description"
                    )

                    st.write(
                        "**Start Date:**",
                        project.get("start_date")
                        or "Not set"
                    )

                    st.write(
                        "**Deadline:**",
                        project.get("deadline")
                        or "Not set"
                    )

                    st.write(
                        "**Current Status:**",
                        project.get("status")
                        or "Unknown"
                    )

                    statuses = [
                        "Active",
                        "On Hold",
                        "Completed",
                        "Cancelled"
                    ]

                    current_status = project.get("status")

                    status_index = (
                        statuses.index(current_status)
                        if current_status in statuses
                        else 0
                    )

                    new_status = st.selectbox(
                        "Update Status",
                        statuses,
                        index=status_index,
                        key=f"status_{project['id']}"
                    )

                    if st.button(
                        "Save Status",
                        key=f"save_{project['id']}"
                    ):

                        try:

                            supabase.table(
                                "projects"
                            ).update({
                                "status": new_status
                            }).eq(
                                "id",
                                project["id"]
                            ).execute()

                            st.success(
                                "Project status updated!"
                            )

                            st.rerun()

                        except Exception as e:

                            st.error(
                                f"Update failed: {e}"
                            )
