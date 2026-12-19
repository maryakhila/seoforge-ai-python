
import streamlit as st
import pandas as pd
from pathlib import Path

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
# ADMIN ↔ PROJECT MANAGER CHAT UNREAD COUNT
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
# AGT-01 ↔ PROJECT MANAGER CHAT UNREAD COUNT
# ==================================================

def get_agt01_chat_unread_count(role):

    if role == "project_manager":

        return get_badge_count(
            "agt01_pm_chat_messages",
            equals={"read_by_project_manager": False},
            not_equals={"sender": "project_manager"}
        )

    elif role == "employee":

        return get_badge_count(
            "agt01_pm_chat_messages",
            equals={"read_by_agt01": False},
            not_equals={"sender": "AGT-01"}
        )

    return 0


# ==================================================
# COMMON MESSAGES UNREAD COUNT
# ==================================================

def get_common_unread_count(user_id):

    try:
        supabase = get_supabase_client()

        if supabase is None:
            return 0

        participant_response = (
            supabase.table("conversation_participants")
            .select("conversation_id, last_read_at")
            .eq("user_id", str(user_id))
            .execute()
        )

        participants = participant_response.data or []

        unread_count = 0

        for participant in participants:

            conversation_id = participant.get("conversation_id")
            last_read_at = participant.get("last_read_at")

            query = (
                supabase.table("messages")
                .select("id", count="exact", head=True)
                .eq("conversation_id", conversation_id)
                .neq("sender_id", str(user_id))
            )

            if last_read_at:
                query = query.gt("created_at", last_read_at)

            result = query.execute()
            unread_count += result.count or 0

        return unread_count

    except Exception:
        return 0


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
        page_path,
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


role = str(user.get("role") or "").lower().strip()
user_email = user.get("email", "")
current_user_id = str(user.get("id") or "")

if not role:
    st.error("User role not found. Contact Admin.")
    st.stop()

if not current_user_id:
    st.error("User ID not found. Please login again.")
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
# COMMON MESSAGES PAGE HELPER
# ==================================================

def common_messages_page():

    return create_page(
        "pages/20_Common_Messages.py",
        "Messages",
        "💬"
    )


# ==================================================
# ADMIN OVERVIEW
# ==================================================

def admin_overview():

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


# ==================================================
# PROJECT MANAGER OVERVIEW
# ==================================================

def project_manager_overview():

    st.title("📊 Project Manager Overview")
    st.caption("Monitor your projects and assigned work.")

    st.divider()

    total_projects = get_table_count("projects")

    planned_tasks = get_badge_count(
        "agent_tasks",
        in_filters={
            "status": ["Planned", "Pending"]
        }
    )

    completed_tasks = get_badge_count(
        "agent_tasks",
        equals={"status": "Completed"}
    )

    in_progress_tasks = get_badge_count(
        "agent_tasks",
        equals={"status": "In Progress"}
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Projects", total_projects)
    col2.metric("Pending Tasks", planned_tasks)
    col3.metric("Completed Tasks", completed_tasks)
    col4.metric("In Progress", in_progress_tasks)

    st.divider()

    st.subheader("Project Workflow")

    st.write("1. Generate proposals and submit them to Admin.")
    st.write("2. Create and manage client projects.")
    st.write("3. Generate work plans and assign tasks.")
    st.write("4. Monitor AI Employee progress.")
    st.write("5. Review deliverables and communicate with Admin.")


# ==================================================
# CLIENT PLACEHOLDER
# ==================================================

def client_dashboard():

    st.title("👤 Client Dashboard")

    st.info(
        "Client Dashboard is not implemented yet."
    )


# ==================================================
# EMPLOYEE PLACEHOLDER
# ==================================================

def employee_dashboard():

    st.title("🤖 AI Employee Dashboard")

    st.info(
        "AI Employee Dashboard is not implemented yet."
    )


# ==================================================
# SHARED GENERATED LEADS PAGE
# ==================================================

def shared_generated_leads_page():

    st.title("👥 Generated Leads")

    st.caption(
        "View leads collected by SEOForge AI Lead Generator."
    )

    st.divider()

    supabase = get_supabase_client()

    if supabase is None:
        st.error("Supabase connection unavailable.")
        return

    try:
        response = (
            supabase.table("leads")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        leads = response.data or []

    except Exception as e:
        st.error(f"Could not load generated leads: {e}")
        return

    total = len(leads)

    new_count = sum(
        1 for lead in leads
        if str(lead.get("status", "")).lower() == "new"
    )

    qualified_count = sum(
        1 for lead in leads
        if str(lead.get("status", "")).lower() == "qualified"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Leads", total)
    col2.metric("New Leads", new_count)
    col3.metric("Qualified Leads", qualified_count)

    st.divider()

    search = st.text_input(
        "🔍 Search leads",
        placeholder="Company, website, email, niche or city..."
    )

    statuses = sorted({
        str(lead.get("status") or "Unknown")
        for lead in leads
    })

    selected_status = st.selectbox(
        "Filter by Status",
        ["All"] + statuses
    )

    filtered_leads = leads

    if selected_status != "All":
        filtered_leads = [
            lead for lead in filtered_leads
            if str(lead.get("status") or "Unknown")
            == selected_status
        ]

    if search.strip():

        term = search.strip().lower()

        filtered_leads = [
            lead for lead in filtered_leads
            if any(
                term in str(lead.get(field) or "").lower()
                for field in [
                    "company_name",
                    "website",
                    "email",
                    "niche",
                    "city"
                ]
            )
        ]

    st.divider()

    if filtered_leads:

        df = pd.DataFrame(filtered_leads)

        display_columns = [
            column for column in [
                "company_name",
                "website",
                "email",
                "niche",
                "city",
                "status",
                "created_at"
            ]
            if column in df.columns
        ]

        display_df = df[display_columns]

        st.caption(
            f"Showing {len(filtered_leads)} of {total} leads"
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "company_name": "Company",
                "website": st.column_config.LinkColumn("Website"),
                "email": "Email",
                "niche": "Business Niche",
                "city": "Location",
                "status": "Status",
                "created_at": "Created At"
            }
        )

        csv = display_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "⬇️ Download Leads CSV",
            data=csv,
            file_name="seoforge_generated_leads.csv",
            mime="text/csv"
        )

    else:
        st.info("No leads match your search or filter.")

    st.caption(
        "View-only page: editing and deleting leads are disabled."
    )


# ==================================================
# ROLE-BASED NAVIGATION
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
    common_unread = get_common_unread_count(current_user_id)

    pages = [

        st.Page(
            admin_overview,
            title="Overview",
            icon="📊",
            default=True
        ),

        create_page(
            "pages/1_Leads.py",
            "Leads",
            "👥"
        ),

        st.Page(
            shared_generated_leads_page,
            title="Generated Leads",
            icon="📋"
        ),

        create_page(
            "pages/2_Clients.py",
            "Clients",
            "🏢"
        ),

        create_page(
            "pages/3_Proposals.py",
            nav_title("Proposals", pending_proposals),
            "📝"
        ),

        create_page(
            "pages/4_AI_Employees.py",
            "AI Employees",
            "🤖"
        ),

        create_page(
            "pages/5_Tasks.py",
            nav_title("Tasks", open_task_count),
            "📋"
        ),

        create_page(
            "pages/11_Projects.py",
            "Projects",
            "📁"
        ),

        create_page(
            "pages/6_Reports.py",
            "Reports",
            "📈"
        ),

        create_page(
            "pages/7_Billing.py",
            "Billing",
            "💳"
        ),

        common_messages_page(),

        create_page(
            "pages/12_Project_Manager_Chat.py",
            nav_title("Project Manager Chat", chat_count),
            "💬"
        ),

        create_page(
            "pages/9_Notifications.py",
            nav_title("Notifications", unread_notifications),
            "🔔"
        ),

        create_page(
            "pages/10_Settings.py",
            "Settings",
            "⚙️"
        )
    ]

    # Rename common messages page with unread count
    pages[-5] = create_page(
        "pages/20_Common_Messages.py",
        nav_title("Messages", common_unread),
        "💬"
    )


# ==================================================
# PROJECT MANAGER NAVIGATION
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

    admin_chat_count = get_chat_unread_count("project_manager")
    agt01_chat_count = get_agt01_chat_unread_count("project_manager")
    common_unread = get_common_unread_count(current_user_id)

    pages = [

        st.Page(
            project_manager_overview,
            title="Overview",
            icon="📊",
            default=True
        ),

        st.Page(
            shared_generated_leads_page,
            title="Generated Leads",
            icon="📋"
        ),

        create_page(
            "pages/2_Clients.py",
            "Clients (Create & Manage)",
            "🏢"
        ),

        create_page(
            "pages/3_Proposals.py",
            nav_title(
                "AI Proposal Generation",
                reviewed_proposals
            ),
            "📝"
        ),

        create_page(
            "pages/13_Project_Manager_Dashboard.py",
            "Projects (Create & My Projects)",
            "📁"
        ),

        create_page(
            "pages/14_Project_Manager_Work_Plans.py",
            nav_title(
                "Work Plans & Task Assignment",
                planned_tasks
            ),
            "📋"
        ),

        create_page(
            "pages/16_Project_Manager_Employee_Monitoring.py",
            nav_title(
                "AI Employee Monitoring",
                in_progress_count
            ),
            "🤖"
        ),

        create_page(
            "pages/17_Project_Manager_Deliverables.py",
            nav_title(
                "Deliverables",
                pending_deliverables
            ),
            "📦"
        ),

        create_page(
            "pages/20_Common_Messages.py",
            nav_title("Messages", common_unread),
            "💬"
        ),

        create_page(
            "pages/12_Project_Manager_Chat.py",
            nav_title("Admin Chat", admin_chat_count),
            "💬"
        ),

        create_page(
            "pages/19_AGT_01_Project_Manager_Chat.py",
            nav_title("AGT-01 Chat", agt01_chat_count),
            "🤖"
        )
    ]


# ==================================================
# CLIENT NAVIGATION
# ==================================================

elif role == "client":

    common_unread = get_common_unread_count(current_user_id)

    pages = [

        st.Page(
            client_dashboard,
            title="Client Dashboard",
            icon="👤",
            default=True
        ),

        create_page(
            "pages/20_Common_Messages.py",
            nav_title("Messages", common_unread),
            "💬"
        )
    ]


# ==================================================
# AGENT EMPLOYEE NAVIGATION
# ==================================================

elif role == "employee":

    agent_id = str(
        user.get("agent_id") or ""
    ).upper().strip()

    common_unread = get_common_unread_count(current_user_id)

    if agent_id == "AGT-01":

        agt01_chat_count = get_agt01_chat_unread_count("employee")

        pages = [

            create_page(
                "pages/18_AGT_01_Lead_Generator.py",
                "Lead Generator",
                "🎯"
            ),

            create_page(
                "pages/20_Common_Messages.py",
                nav_title("Messages", common_unread),
                "💬"
            ),

            create_page(
                "pages/19_AGT_01_Project_Manager_Chat.py",
                nav_title("Project Manager Chat", agt01_chat_count),
                "💬"
            )
        ]

    else:

        pages = [

            st.Page(
                employee_dashboard,
                title="AI Employee Dashboard",
                icon="🤖",
                default=True
            ),

            create_page(
                "pages/20_Common_Messages.py",
                nav_title("Messages", common_unread),
                "💬"
            )
        ]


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

    st.stop()


# ==================================================
# RUN NAVIGATION
# ==================================================

pg = st.navigation(
    pages,
    position="sidebar"
)

pg.run()
