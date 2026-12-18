
import streamlit as st

from services.auth_service import login_user, logout_user
from services.gemini_service import is_gemini_configured
from services.supabase_service import get_supabase_client


st.set_page_config(
    page_title="SEOForge AI",
    page_icon="🚀",
    layout="wide"
)


# DATABASE METRICS

def get_table_count(table_name):
    try:
        supabase = get_supabase_client()

        if supabase is None:
            return "—"

        result = (
            supabase.table(table_name)
            .select("*", count="exact")
            .execute()
        )

        return result.count if result.count is not None else 0

    except Exception:
        return "—"


def get_pending_tasks_count():
    try:
        supabase = get_supabase_client()

        if supabase is None:
            return "—"

        result = (
            supabase.table("agent_tasks")
            .select("task_id", count="exact")
            .in_("status", ["Planned", "Pending", "In Progress"])
            .execute()
        )

        return result.count if result.count is not None else 0

    except Exception:
        return "—"


# ADMIN LOGIN

def show_login():

    st.title("🚀 SEOForge AI")
    st.subheader("Admin Login")
    st.caption("Sign in to access the agency administration panel.")

    with st.form("admin_login_form"):

        email = st.text_input("Admin Email")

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
                st.error("Please enter email and password.")

            else:
                user, error = login_user(email, password)

                if error:
                    st.error(error)

                elif user["role"] != "admin":
                    st.error("Access denied. Admin account required.")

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
        logout_user()
        st.rerun()

    st.divider()

    st.subheader("Agency Overview")

    cols = st.columns(5)

    cols[0].metric("AI Employees", "8")
    cols[1].metric("Leads", get_table_count("leads"))
    cols[2].metric("Clients", get_table_count("clients"))
    cols[3].metric("Projects", get_table_count("projects"))
    cols[4].metric("Open Tasks", get_pending_tasks_count())

    st.caption(
        "Database metrics are retrieved from Supabase. "
        "AI Employees shows the configured agent count."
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
    - Reports and Analytics
    - Billing and Revenue
    """)


# ACCESS DENIED

def show_access_denied():

    st.title("SEOForge AI")

    st.error(
        "This dashboard is not available for your account yet."
    )

    if st.button("Logout"):
        logout_user()
        st.rerun()


# NAVIGATION AND ACCESS CONTROL

if not st.session_state.get("logged_in"):

    navigation = st.navigation([
        st.Page(
            show_login,
            title="Admin Login",
            default=True
        )
    ])

elif st.session_state["user"]["role"] == "admin":

    navigation = st.navigation({
        "Admin Dashboard": [
            st.Page(
                show_admin_dashboard,
                title="Overview",
                default=True
            ),
            st.Page("pages/1_Leads.py", title="Leads"),
            st.Page("pages/2_Clients.py", title="Clients"),
            st.Page("pages/3_Proposals.py", title="Proposals"),
            st.Page("pages/4_AI_Employees.py", title="AI Employees"),
            st.Page("pages/5_Tasks.py", title="Tasks"),
            st.Page("pages/11_Projects.py", title="Projects"),
            st.Page("pages/6_Reports.py", title="Reports"),
            st.Page("pages/7_Billing.py", title="Billing"),
            st.Page(
    "pages/12_Project_Manager_Chat.py",
    title="Project Manager Chat"
),
            st.Page("pages/9_Notifications.py", title="Notifications"),
            st.Page("pages/10_Settings.py", title="Settings"),
            st.Page("pages/8_Database_Test.py", title="Database Test"),
        ]
    })

else:

    navigation = st.navigation([
        st.Page(
            show_access_denied,
            title="Access Restricted",
            default=True
        )
    ])


navigation.run()
