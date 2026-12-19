
import streamlit as st
from services.auth_service import login_user, logout_user
from services.gemini_service import is_gemini_configured
from services.supabase_service import get_supabase_client


# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------

st.set_page_config(
    page_title="SEOForge AI",
    page_icon="🚀",
    layout="wide"
)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user" not in st.session_state:
    st.session_state.user = None


# --------------------------------------------------
# DATABASE HELPERS
# --------------------------------------------------

def get_table_count(table_name, statuses=None):
    try:
        supabase = get_supabase_client()

        if supabase is None:
            return 0

        query = supabase.table(table_name).select(
            "*", count="exact", head=True
        )

        if statuses:
            query = query.in_("status", statuses)

        result = query.execute()
        return result.count or 0

    except Exception:
        return 0


def get_badge_count(
    table_name,
    equals=None,
    not_equals=None,
    in_filters=None
):
    try:
        supabase = get_supabase_client()

        if supabase is None:
            return 0

        query = supabase.table(table_name).select(
            "*", count="exact", head=True
        )

        if equals:
            for column, value in equals.items():
                query = query.eq(column, value)

        if not_equals:
            for column, value in not_equals.items():
                query = query.neq(column, value)

        if in_filters:
            for column, values in in_filters.items():
                query = query.in_(column, values)

        result = query.execute()
        return result.count or 0

    except Exception:
        return 0


# --------------------------------------------------
# CHAT UNREAD COUNT
# --------------------------------------------------

def get_chat_unread_count(role):

    if role not in ["admin", "project_manager"]:
        return 0

    read_column = (
        "read_by_admin"
        if role == "admin"
        else "read_by_project_manager"
    )

    return get_badge_count(
        "manager_chat_messages",
        equals={read_column: False},
        not_equals={"sender": role}
    )


# --------------------------------------------------
# NAVIGATION BADGE
# --------------------------------------------------

def nav_title(label, count):

    if count > 0:
        return f"{label} · {count} new"

    return label


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

def do_logout():

    try:
        logout_user()
    except Exception:
        pass

    st.session_state.user = None
    st.session_state.logged_in = False

    st.rerun()


# --------------------------------------------------
# LOGIN PAGE
# --------------------------------------------------

if not st.session_state.logged_in:

    st.title("🚀 SEOForge AI")
    st.subheader("Autonomous Multi-Agent SEO Agency Management System")

    st.divider()

    st.markdown("### Login to your account")

    email = st.text_input("Email")
    password = st.text_input(
        "Password",
        type="password"
    )

    if st.button("Login", type="primary", use_container_width=True):

        if not email or not password:
            st.warning("Please enter email and password.")

        else:
            try:
                user = login_user(email, password)

                if user:

                    st.session_state.user = user
                    st.session_state.logged_in = True

                    st.success("Login successful!")
                    st.rerun()

                else:
                    st.error("Invalid email or password.")

            except Exception as e:
                st.error(f"Login failed: {e}")

    st.stop()


# --------------------------------------------------
# CURRENT USER
# --------------------------------------------------

user = st.session_state.user

if not user:
    st.session_state.logged_in = False
    st.rerun()


role = user.get("role", "")
user_email = user.get("email", "")

st.sidebar.title("🚀 SEOForge AI")

st.sidebar.write(
    f"Welcome, {user.get('full_name', user_email)}"
)

st.sidebar.caption(f"Role: {role}")

st.sidebar.divider()


# --------------------------------------------------
# LOGOUT BUTTON
# --------------------------------------------------

if st.sidebar.button("🚪 Logout", use_container_width=True):
    do_logout()


# --------------------------------------------------
# GEMINI STATUS
# --------------------------------------------------

gemini_ready = is_gemini_configured()

if gemini_ready:
    st.sidebar.success("Gemini AI Connected")
else:
    st.sidebar.warning("Gemini AI Not Configured")


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------

if role == "admin":

    st.title("👑 Admin Dashboard")

    st.caption("SEOForge AI Agency Administration")

    st.divider()

    # Dashboard metrics
    total_leads = get_table_count("leads")
    total_clients = get_table_count("clients")
    total_projects = get_table_count("projects")

    open_tasks = get_table_count(
        "agent_tasks",
        ["Planned", "Pending", "In Progress"]
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Leads", total_leads)
    col2.metric("Total Clients", total_clients)
    col3.metric("Total Projects", total_projects)
    col4.metric("Open Tasks", open_tasks)

    st.divider()

    st.subheader("Agency Overview")

    st.write(
        "Manage leads, clients, projects, proposals, "
        "AI employees, tasks, reports and billing."
    )

    st.info(
        "AI Employee task execution and automation "
        "are still under development."
    )

    # ----------------------------------------------
    # ADMIN NAVIGATION COUNTS
    # ----------------------------------------------

    pending_proposals = get_badge_count(
        "proposals",
        equals={"status": "Pending"}
    )

    open_task_count = get_badge_count(
        "agent_tasks",
        in_filters={
            "status": [
                "Planned",
                "Pending",
                "In Progress"
            ]
        }
    )

    unread_notifications = get_badge_count(
        "notifications",
        equals={"is_read": False}
    )

    chat_count = get_chat_unread_count("admin")

    st.sidebar.divider()
    st.sidebar.subheader("Admin Navigation")

    # ----------------------------------------------
    # ADMIN PAGES
    # ----------------------------------------------

    admin_pages = {
        "Overview": None,

        "Leads": "pages/1_Leads.py",

        "Clients": "pages/2_Clients.py",

        nav_title(
            "Proposals",
            pending_proposals
        ): "pages/3_Proposals.py",

        "AI Employees": "pages/4_AI_Employees.py",

        nav_title(
            "Tasks",
            open_task_count
        ): "pages/5_Tasks.py",

        "Projects": "pages/11_Projects.py",

        "Reports": "pages/6_Reports.py",

        "Billing": "pages/7_Billing.py",

        nav_title(
            "Project Manager Chat",
            chat_count
        ): "pages/12_Project_Manager_Chat.py",

        nav_title(
            "Notifications",
            unread_notifications
        ): "pages/9_Notifications.py",

        "Settings": "pages/10_Settings.py"
    }

    selected_page = st.sidebar.radio(
        "Select Page",
        list(admin_pages.keys())
    )

    page_path = admin_pages[selected_page]

    if page_path is not None:

        try:
            st.switch_page(page_path)

        except Exception as e:
            st.error(f"Unable to open page: {e}")


# --------------------------------------------------
# PROJECT MANAGER DASHBOARD
# --------------------------------------------------

elif role == "project_manager":

    st.title("📊 Project Manager Dashboard")

    st.caption("Project Management Workspace")

    st.divider()

    # ----------------------------------------------
    # PROJECT MANAGER METRICS
    # ----------------------------------------------

    total_projects = get_table_count("projects")

    pending_tasks = get_table_count(
        "agent_tasks",
        ["Planned", "Pending"]
    )

    in_progress_tasks = get_table_count(
        "agent_tasks",
        ["In Progress"]
    )

    completed_tasks = get_table_count(
        "agent_tasks",
        ["Completed"]
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Projects", total_projects)
    col2.metric("Pending Tasks", pending_tasks)
    col3.metric("In Progress", in_progress_tasks)
    col4.metric("Completed", completed_tasks)

    st.divider()

    st.subheader("Your Responsibilities")

    st.markdown("""
    - Manage client projects.
    - Generate SEO work plans using Gemini AI.
    - Assign tasks to AI employees.
    - Monitor employee task progress.
    - Review deliverables.
    - Prepare proposals for Admin approval.
    - Communicate with Admin.
    """)

    st.info(
        "Assigned tasks are currently stored in the database. "
        "Autonomous AI employee execution is not yet implemented."
    )

    # ----------------------------------------------
    # PROJECT MANAGER NOTIFICATION COUNTS
    # ----------------------------------------------

    reviewed_proposals = get_badge_count(
        "proposals",
        equals={"created_by": user_email},
        in_filters={
            "status": [
                "Approved",
                "Rejected"
            ]
        }
    )

    planned_tasks = get_badge_count(
        "agent_tasks",
        in_filters={
            "status": [
                "Planned",
                "Pending"
            ]
        }
    )

    in_progress_count = get_badge_count(
        "agent_tasks",
        equals={"status": "In Progress"}
    )

    pending_deliverables = get_badge_count(
        "deliverables",
        equals={"status": "Pending"}
    )

    chat_count = get_chat_unread_count("project_manager")

    st.sidebar.divider()
    st.sidebar.subheader("Project Manager Navigation")

    # ----------------------------------------------
    # PROJECT MANAGER PAGES
    # ----------------------------------------------

    manager_pages = {

        "Overview / My Projects":
            "pages/13_Project_Manager_Dashboard.py",

        nav_title(
            "AI Proposal Generation",
            reviewed_proposals
        ): "pages/3_Proposals.py",

        nav_title(
            "Work Plans",
            planned_tasks
        ): "pages/14_Project_Manager_Work_Plans.py",

        nav_title(
            "Task Assignment",
            planned_tasks
        ): "pages/15_Project_Manager_Task_Assignment.py",

        nav_title(
            "AI Employee Monitoring",
            in_progress_count
        ): "pages/16_Project_Manager_Employee_Monitoring.py",

        nav_title(
            "Deliverables",
            pending_deliverables
        ): "pages/17_Project_Manager_Deliverables.py",

        nav_title(
            "Admin Chat",
            chat_count
        ): "pages/12_Project_Manager_Chat.py"
    }

    selected_page = st.sidebar.radio(
        "Select Page",
        list(manager_pages.keys())
    )

    page_path = manager_pages[selected_page]

    if page_path:

        try:
            st.switch_page(page_path)

        except Exception as e:
            st.error(f"Unable to open page: {e}")


# --------------------------------------------------
# CLIENT DASHBOARD
# --------------------------------------------------

elif role == "client":

    st.title("👤 Client Dashboard")

    st.info(
        "Client Dashboard is not implemented yet."
    )


# --------------------------------------------------
# AI EMPLOYEE DASHBOARD
# --------------------------------------------------

elif role == "employee":

    st.title("🤖 AI Employee Dashboard")

    st.info(
        "AI Employee Dashboard is not implemented yet."
    )


# --------------------------------------------------
# UNKNOWN ROLE
# --------------------------------------------------

else:

    st.error(
        "Your account role is not recognized. "
        "Please contact the administrator."
    )

    if st.button("Logout"):
        do_logout()
