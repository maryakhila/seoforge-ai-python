
from pathlib import Path
import streamlit as st

from services.auth_service import login_user, logout_user
from services.gemini_service import is_gemini_configured
from services.supabase_service import get_supabase_client


# ==================================================
# PAGE CONFIG
# ==================================================

st.set_page_config(
    page_title="SEOForge AI",
    page_icon="🚀",
    layout="wide"
)

APP_DIR = Path(__file__).resolve().parent


# ==================================================
# SESSION STATE
# ==================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user" not in st.session_state:
    st.session_state.user = None


# ==================================================
# DATABASE HELPERS
# ==================================================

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


# ==================================================
# CHAT UNREAD COUNT
# ==================================================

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


# ==================================================
# NAVIGATION LABEL
# ==================================================

def nav_title(label, count):

    if count > 0:
        return f"{label} 🔴 {count} NEW"

    return label


# ==================================================
# PAGE REGISTRATION
# ==================================================

def create_page(page_path, title, icon):

    full_path = (APP_DIR / page_path).resolve()

    try:
        full_path.relative_to(APP_DIR)
    except ValueError:
        st.error(f"Invalid page path: {page_path}")
        st.stop()

    if not full_path.is_file():
        st.error(f"Page file not found: {page_path}")
        st.caption(f"Expected location: {full_path}")
        st.stop()

    return st.Page(
        str(full_path),
        title=title,
        icon=icon
    )


# ==================================================
# LOGOUT
# ==================================================

def do_logout():

    try:
        logout_user()
    except Exception:
        pass

    st.session_state.user = None
    st.session_state.logged_in = False

    st.rerun()


# ==================================================
# LOGIN
# ==================================================

if not st.session_state.logged_in:

    st.title("🚀 SEOForge AI")

    st.subheader(
        "Autonomous Multi-Agent SEO Agency Management System"
    )

    st.divider()

    st.markdown("### Login to your account")

    email = st.text_input("Email")

    password = st.text_input(
        "Password",
        type="password"
    )

    if st.button(
        "Login",
        type="primary",
        use_container_width=True
    ):

        if not email or not password:

            st.warning("Please enter email and password.")

        else:

            try:

                user, error = login_user(email, password)

                if error:
                    st.error(error)

                elif isinstance(user, dict):

                    st.session_state.user = user
                    st.session_state.logged_in = True

                    st.rerun()

                else:
                    st.error("Invalid login response.")

            except Exception as e:
                st.error(f"Login failed: {e}")

    st.stop()


# ==================================================
# CURRENT USER VALIDATION
# ==================================================

user = st.session_state.user

if not isinstance(user, dict):

    st.session_state.user = None
    st.session_state.logged_in = False

    st.rerun()


role = user.get("role", "")
user_email = user.get("email", "")

if not role:
    st.error("User role not found. Contact Admin.")
    st.stop()


# ==================================================
# SIDEBAR HEADER
# ==================================================

logo_col, logout_col = st.sidebar.columns([5, 1])

with logo_col:
    st.markdown("### 🚀 SEOForge AI")

with logout_col:

    if st.button(
        "↪",
        key="sidebar_logout",
        help="Logout"
    ):
        do_logout()


# ==================================================
# GEMINI STATUS
# ==================================================

if is_gemini_configured():
    st.sidebar.caption("🟢 Gemini AI Connected")
else:
    st.sidebar.caption("🟠 Gemini AI Not Configured")


# ==================================================
# ADMIN PAGES
# ==================================================

if role == "admin":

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

    admin_pages = {

        "📊 Overview": st.Page(
            lambda: None,
            title="Overview",
            icon="📊"
        ),

        "👥 Leads": create_page(
            "pages/1_Leads.py", "Leads", "👥"
        ),

        "🏢 Clients": create_page(
            "pages/2_Clients.py", "Clients", "🏢"
        ),

        nav_title("📝 Proposals", pending_proposals):
            create_page(
                "pages/3_Proposals.py", "Proposals", "📝"
            ),

        "🤖 AI Employees": create_page(
            "pages/4_AI_Employees.py", "AI Employees", "🤖"
        ),

        nav_title("📋 Tasks", open_task_count):
            create_page(
                "pages/5_Tasks.py", "Tasks", "📋"
            ),

        "📁 Projects": create_page(
            "pages/11_Projects.py", "Projects", "📁"
        ),

        "📈 Reports": create_page(
            "pages/6_Reports.py", "Reports", "📈"
        ),

        "💳 Billing": create_page(
            "pages/7_Billing.py", "Billing", "💳"
        ),

        nav_title("💬 Project Manager Chat", chat_count):
            create_page(
                "pages/12_Project_Manager_Chat.py",
                "Project Manager Chat",
                "💬"
            ),

        nav_title("🔔 Notifications", unread_notifications):
            create_page(
                "pages/9_Notifications.py",
                "Notifications",
                "🔔"
            ),

        "⚙️ Settings": create_page(
            "pages/10_Settings.py", "Settings", "⚙️"
        )
    }

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Admin Navigation")

    selected = st.sidebar.radio(
        "Navigation",
        list(admin_pages.keys()),
        label_visibility="collapsed",
        key="admin_navigation"
    )

    if selected == "📊 Overview":

        st.title("👑 Admin Dashboard")
        st.caption("SEOForge AI Agency Administration")

        st.divider()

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
            "Autonomous AI employee task execution "
            "is still under development."
        )

    else:
        page = admin_pages[selected]
        st.navigation([page], position="hidden").run()


# ==================================================
# PROJECT MANAGER PAGES
# ==================================================

elif role == "project_manager":

    reviewed_proposals = get_badge_count(
        "proposals",
        equals={"created_by": user_email},
        in_filters={
            "status": ["Approved", "Rejected"]
        }
    )

    planned_tasks = get_badge_count(
        "agent_tasks",
        in_filters={
            "status": ["Planned", "Pending"]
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

    manager_pages = {

        "📊 Overview / My Projects": create_page(
            "pages/13_Project_Manager_Dashboard.py",
            "Overview / My Projects",
            "📊"
        ),

        nav_title("📝 AI Proposal Generation", reviewed_proposals):
            create_page(
                "pages/3_Proposals.py",
                "AI Proposal Generation",
                "📝"
            ),

        nav_title("📋 Work Plans", planned_tasks):
            create_page(
                "pages/14_Project_Manager_Work_Plans.py",
                "Work Plans",
                "📋"
            ),

        nav_title("📌 Task Assignment", planned_tasks):
            create_page(
                "pages/15_Project_Manager_Task_Assignment.py",
                "Task Assignment",
                "📌"
            ),

        nav_title("🤖 AI Employee Monitoring", in_progress_count):
            create_page(
                "pages/16_Project_Manager_Employee_Monitoring.py",
                "AI Employee Monitoring",
                "🤖"
            ),

        nav_title("📦 Deliverables", pending_deliverables):
            create_page(
                "pages/17_Project_Manager_Deliverables.py",
                "Deliverables",
                "📦"
            ),

        nav_title("💬 Admin Chat", chat_count):
            create_page(
                "pages/12_Project_Manager_Chat.py",
                "Admin Chat",
                "💬"
            )
    }

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Project Manager Navigation")

    selected = st.sidebar.radio(
        "Navigation",
        list(manager_pages.keys()),
        label_visibility="collapsed",
        key="pm_navigation"
    )

    page = manager_pages[selected]

    st.navigation([page], position="hidden").run()


# ==================================================
# CLIENT DASHBOARD
# ==================================================

elif role == "client":

    st.title("👤 Client Dashboard")

    st.info(
        "Client Dashboard is not implemented yet."
    )


# ==================================================
# AI EMPLOYEE DASHBOARD
# ==================================================

elif role == "employee":

    st.title("🤖 AI Employee Dashboard")

    st.info(
        "AI Employee Dashboard is not implemented yet."
    )


# ==================================================
# UNKNOWN ROLE
# ==================================================

else:

    st.error(
        "Your account role is not recognized. "
        "Please contact Admin."
    )

    if st.button("Logout"):
        do_logout()
