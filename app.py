
import streamlit as st

from services.auth_service import login_user, logout_user
from services.gemini_service import is_gemini_configured
from services.supabase_service import get_supabase_client


st.set_page_config(
    page_title="SEOForge AI",
    page_icon="🚀",
    layout="wide"
)


# LOGOUT

def do_logout():
    logout_user()
    st.session_state.pop("user", None)
    st.session_state["logged_in"] = False
    st.rerun()


# DATABASE HELPERS

def get_table_count(table_name, statuses=None):
    try:
        supabase = get_supabase_client()

        if supabase is None:
            return "—"

        query = supabase.table(table_name).select(
            "*", count="exact"
        )

        if statuses:
            query = query.in_("status", statuses)

        result = query.execute()

        return result.count if result.count is not None else 0

    except Exception:
        return "—"


# LOGIN

def show_login():

    st.title("🚀 SEOForge AI")
    st.subheader("Login")
    st.caption("Sign in to access your dashboard.")

    with st.form("login_form"):

        email = st.text_input("Email")

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True
        )

        if submitted:

            if not email or not password:
                st.error(
                    "Please enter your email and password."
                )

            else:
                user, error = login_user(email, password)

                if error:
                    st.error(error)

                elif not user:
                    st.error(
                        "Login failed. Please try again."
                    )

                elif user.get("role") not in [
                    "admin",
                    "project_manager"
                ]:
                    st.error(
                        "Access denied. "
                        "Admin or Project Manager account required."
                    )
                    logout_user()

                else:
                    st.session_state["user"] = user
                    st.session_state["logged_in"] = True
                    st.rerun()


# ADMIN DASHBOARD

def show_admin_dashboard():

    user = st.session_state["user"]

    st.title("🚀 SEOForge AI")
    st.subheader("Admin Dashboard")

    st.write(
        f"Welcome, {user.get('full_name') or 'Admin'}!"
    )

    st.caption("Agency Administration Panel")

    if st.button("Logout"):
        do_logout()

    st.divider()

    st.subheader("Agency Overview")

    cols = st.columns(5)

    cols[0].metric("AI Employees", "8")
    cols[1].metric("Leads", get_table_count("leads"))
    cols[2].metric("Clients", get_table_count("clients"))
    cols[3].metric("Projects", get_table_count("projects"))

    cols[4].metric(
        "Open Tasks",
        get_table_count(
            "agent_tasks",
            ["Planned", "Pending", "In Progress"]
        )
    )

    st.divider()

    st.subheader("System Status")

    st.write(
        "Gemini API:",
        "Configured" if is_gemini_configured()
        else "Not configured"
    )

    supabase = get_supabase_client()

    st.write(
        "Supabase:",
        "Configured" if supabase else "Not configured"
    )

    st.subheader("Admin Responsibilities")

    st.markdown("""
    - Lead Management
    - Client Management
    - Proposal Management
    - AI Employee Monitoring
    - Task Monitoring
    - Projects
    - Reports and Analytics
    - Billing and Revenue
    """)


# PROJECT MANAGER DASHBOARD

def show_project_manager_dashboard():

    user = st.session_state["user"]

    st.title("📊 Project Manager Dashboard")

    st.write(
        f"Welcome, {user.get('full_name') or 'Project Manager'}!"
    )

    st.caption("Project and AI Employee Management Panel")

    if st.button("Logout"):
        do_logout()

    st.divider()

    st.subheader("Project Overview")

    cols = st.columns(4)

    cols[0].metric(
        "Total Projects",
        get_table_count("projects")
    )

    cols[1].metric(
        "Pending Tasks",
        get_table_count(
            "agent_tasks",
            ["Planned", "Pending"]
        )
    )

    cols[2].metric(
        "In Progress",
        get_table_count(
            "agent_tasks",
            ["In Progress"]
        )
    )

    cols[3].metric(
        "Completed Tasks",
        get_table_count(
            "agent_tasks",
            ["Completed", "Done"]
        )
    )

    st.divider()

    st.subheader("Recent AI Employee Tasks")

    try:
        supabase = get_supabase_client()

        if supabase is None:
            st.warning("Supabase is not configured.")

        else:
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

                    with st.expander(
                        f"{task.get('agent_id', 'Agent')} — "
                        f"{task.get('title', 'Untitled Task')}"
                    ):

                        st.write(
                            "**Status:**",
                            task.get("status", "Unknown")
                        )

                        st.write(
                            "**Priority:**",
                            task.get("priority", "Not set")
                        )

                        st.write(
                            "**Description:**",
                            task.get("description") or "No description"
                        )

                        st.write(
                            "**Output:**",
                            task.get("output_summary")
                            or "Not completed yet"
                        )

            else:
                st.info("No tasks available yet.")

    except Exception as e:
        st.error(f"Could not load tasks: {e}")

    st.divider()

    st.subheader("Project Manager Responsibilities")

    st.markdown("""
    - Manage assigned projects.
    - Prepare project workplans.
    - Assign tasks to AI Employees.
    - Monitor employee progress.
    - Review deliverables and reports.
    - Prepare client proposals.
    - Report progress to Admin.
    """)

    st.info(
        "Task execution and automatic AI Employee assignment "
        "are still under development."
    )


# ACCESS DENIED

def show_access_denied():

    st.title("SEOForge AI")

    st.error(
        "This dashboard is not available for your account."
    )

    if st.button("Logout"):
        do_logout()


# NAVIGATION AND ROLE ACCESS

if not st.session_state.get("logged_in"):

    navigation = st.navigation([
        st.Page(
            show_login,
            title="Login",
            default=True
        )
    ])

else:

    user = st.session_state.get("user", {})
    role = user.get("role")

    # ADMIN NAVIGATION

    if role == "admin":

        navigation = st.navigation({
            "Admin Dashboard": [

                st.Page(
                    show_admin_dashboard,
                    title="Overview",
                    default=True
                ),

                st.Page(
                    "pages/1_Leads.py",
                    title="Leads"
                ),

                st.Page(
                    "pages/2_Clients.py",
                    title="Clients"
                ),

                st.Page(
                    "pages/3_Proposals.py",
                    title="Proposals"
                ),

                st.Page(
                    "pages/4_AI_Employees.py",
                    title="AI Employees"
                ),

                st.Page(
                    "pages/5_Tasks.py",
                    title="Tasks"
                ),

                st.Page(
                    "pages/11_Projects.py",
                    title="Projects"
                ),

                st.Page(
                    "pages/6_Reports.py",
                    title="Reports"
                ),

                st.Page(
                    "pages/7_Billing.py",
                    title="Billing"
                ),

                st.Page(
                    "pages/12_Project_Manager_Chat.py",
                    title="Chat"
                ),

                st.Page(
                    "pages/9_Notifications.py",
                    title="Notifications"
                ),

                st.Page(
                    "pages/10_Settings.py",
                    title="Settings"
                ),

                st.Page(
                    "pages/8_Database_Test.py",
                    title="Database Test"
                )
            ]
        })

    # PROJECT MANAGER NAVIGATION

    elif role == "project_manager":

        navigation = st.navigation({
            "Project Manager": [

                st.Page(
                    "pages/13_Project_Manager_Dashboard.py",
                    title="Overview / My Projects",
                    default=True
                ),
                st.Page(
    "pages/3_Proposals.py",
    title="AI Proposal Generation"
),

                st.Page(
                    "pages/14_Project_Manager_Work_Plans.py",
                    title="Work Plans"
                ),

                st.Page(
                    "pages/15_Project_Manager_Task_Assignment.py",
                    title="Task Assignment"
                ),

                st.Page(
                    "pages/16_Project_Manager_Employee_Monitoring.py",
                    title="AI Employee Monitoring"
                ),

                st.Page(
                    "pages/17_Project_Manager_Deliverables.py",
                    title="Deliverables"
                ),

                st.Page(
                    "pages/12_Project_Manager_Chat.py",
                    title="Chat"
                )
            ]
        })

    # OTHER ROLES

    else:

        navigation = st.navigation([
            st.Page(
                show_access_denied,
                title="Access Restricted",
                default=True
            )
        ])


# RUN NAVIGATION

navigation.run()
