import streamlit as st
import pandas as pd
from pathlib import Path

from services.auth_service import login_user, logout_user
from services.gemini_service import is_gemini_configured
from services.supabase_service import get_supabase_client
from services.gmail_service import complete_auth
from services.google_sheets_service import save_task_to_sheet

# ==================================================
# PAGE CONFIG
# ==================================================

st.set_page_config(
    page_title="SEOForge AI",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

APP_DIR = Path(__file__).resolve().parent


# ==================================================
# SESSION STATE
# ==================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user" not in st.session_state:
    st.session_state.user = None

if "show_login" not in st.session_state:
    st.session_state.show_login = False


# ==================================================
# GLOBAL DATABASE HELPERS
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


def get_common_unread_count(user_id):
    try:
        supabase = get_supabase_client()
        if supabase is None:
            return 0

        response = (
            supabase.table("conversation_participants")
            .select("conversation_id, last_read_at")
            .eq("user_id", str(user_id))
            .execute()
        )

        unread_count = 0

        for participant in response.data or []:
            query = (
                supabase.table("messages")
                .select("id", count="exact", head=True)
                .eq(
                    "conversation_id",
                    participant.get("conversation_id")
                )
                .neq("sender_id", str(user_id))
            )

            if participant.get("last_read_at"):
                query = query.gt(
                    "created_at",
                    participant["last_read_at"]
                )

            result = query.execute()
            unread_count += result.count or 0

        return unread_count

    except Exception:
        return 0


def nav_title(label, count):
    return f"{label} 🔴 {count} NEW" if count > 0 else label


def create_page(page_path, title, icon):
    full_path = (APP_DIR / page_path).resolve()

    try:
        full_path.relative_to(APP_DIR)
    except ValueError:
        st.error(f"Invalid page path: {page_path}")
        st.stop()

    if not full_path.is_file():
        st.error(f"Page file not found: {page_path}")
        st.stop()

    return st.Page(str(full_path), title=title, icon=icon)


def do_logout():
    try:
        logout_user()
    except Exception:
        pass

    st.session_state.user = None
    st.session_state.logged_in = False
    st.session_state.show_login = False
    st.rerun()


# ==================================================
# PUBLIC WEBSITE
# ==================================================

def public_home():

    # IMPORTANT:
    # CSS must remain inside this st.markdown string.
    st.markdown("""
    <style>

    /* Hide Streamlit top white header */
    header[data-testid="stHeader"] {
        display: none !important;
        height: 0 !important;
    }

    [data-testid="stToolbar"] {
        display: none !important;
    }

    #MainMenu {
        visibility: hidden !important;
    }

    footer {
        visibility: hidden !important;
    }

    /* Full-width page */
    [data-testid="stAppViewContainer"] {
        background: #080d1c !important;
    }

    [data-testid="stAppViewBlockContainer"] {
        padding-top: 0 !important;
        padding-bottom: 3rem !important;
    }

    .block-container {
        max-width: 100% !important;
        padding-left: 5% !important;
        padding-right: 5% !important;
    }

    /* Navy and purple background */
    .stApp {
        background:
            radial-gradient(
                circle at 12% 8%,
                rgba(91, 55, 170, 0.35),
                transparent 32%
            ),
            radial-gradient(
                circle at 90% 40%,
                rgba(47, 67, 145, 0.22),
                transparent 30%
            ),
            linear-gradient(
                135deg,
                #080d1c 0%,
                #111936 55%,
                #1b1234 100%
            ) !important;
    }

    /* Website header */
    .site-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 12px 0 18px 0;
        border-bottom: 1px solid rgba(190, 160, 255, 0.20);
        margin-bottom: 25px;
    }

    .brand-title {
        color: #ffffff;
        font-size: 30px;
        font-weight: 850;
        letter-spacing: -1px;
        line-height: 1.2;
    }

    .brand-subtitle {
        color: #aaa9d0;
        font-size: 10px;
        letter-spacing: 2.5px;
        margin-top: 5px;
    }

    /* Hero section */
    .hero-box {
        width: 100%;
        box-sizing: border-box;
        padding: 100px 25px;
        border-radius: 26px;
        text-align: center;
        background:
            radial-gradient(
                circle at 50% 0%,
                rgba(150, 100, 240, 0.30),
                transparent 55%
            ),
            linear-gradient(120deg, #192b55, #45246f);
        border: 1px solid rgba(190, 160, 255, 0.35);
        box-shadow: 0 20px 65px rgba(0, 0, 0, 0.35);
        margin-top: 15px;
        margin-bottom: 25px;
    }

    .hero-eyebrow {
        color: #d0b4ff;
        letter-spacing: 3px;
        font-size: 12px;
        font-weight: 800;
        margin-bottom: 22px;
    }

    .hero-box h1 {
        color: white;
        font-size: clamp(38px, 5vw, 68px);
        line-height: 1.12;
        font-weight: 850;
        margin: 0;
    }

    .hero-box h1 span {
        color: #c5a2ff;
    }

    .hero-box p {
        color: #d8d9ef;
        font-size: 18px;
        max-width: 720px;
        margin: 24px auto 0;
        line-height: 1.8;
    }

    /* Section headings */
    .section-heading {
        text-align: center;
        color: white;
        font-size: 34px;
        font-weight: 800;
        margin-top: 65px;
        margin-bottom: 10px;
    }

    .section-sub {
        text-align: center;
        color: #b9bfd8;
        margin-bottom: 30px;
        font-size: 15px;
    }

    /* Service cards */
    .feature-card {
        background: rgba(25, 31, 61, 0.95);
        border: 1px solid #41436f;
        border-radius: 17px;
        padding: 25px;
        min-height: 175px;
        margin-bottom: 16px;
        transition: 0.2s ease;
    }

    .feature-card h3 {
        color: #c9adff;
        font-size: 19px;
        margin-bottom: 12px;
    }

    .feature-card p {
        color: #c3c9df;
        font-size: 14px;
        line-height: 1.7;
    }

    /* Workflow cards */
    .step-card {
        text-align: center;
        background: #171d3a;
        border: 1px solid #454477;
        border-radius: 15px;
        padding: 22px 8px;
        min-height: 105px;
    }

    .step-card h3 {
        color: #c5a2ff;
        font-size: 28px;
        margin-bottom: 8px;
    }

    .step-card p {
        color: #e1e3f2;
        font-weight: 700;
    }

   
/* Contact form */
[data-testid="stForm"] {
    background: #171d3a !important;
    border: 1px solid #7556dc !important;
    border-radius: 18px;
    padding: 25px;
}

/* Contact form labels */
[data-testid="stForm"] label,
[data-testid="stForm"] label p {
    color: #ffffff !important;
    font-weight: 600 !important;
}

/* Input field backgrounds */
[data-testid="stForm"] [data-baseweb="input"] > div,
[data-testid="stForm"] [data-baseweb="textarea"] > div {
    background: #0d1530 !important;
    border: 1px solid #62529b !important;
    border-radius: 9px !important;
}

/* Input text */
[data-testid="stForm"] input,
[data-testid="stForm"] textarea {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    background: transparent !important;
}

/* Placeholder text */
[data-testid="stForm"] input::placeholder,
[data-testid="stForm"] textarea::placeholder {
    color: #b8b8d0 !important;
    -webkit-text-fill-color: #b8b8d0 !important;
}

/* Send Message button */
[data-testid="stForm"] button {
    background: #7556dc !important;
    color: #ffffff !important;
    border: 1px solid #c5a2ff !important;
    border-radius: 10px !important;
    font-weight: 750 !important;
}

[data-testid="stForm"] button:hover {
    background: #936ce9 !important;
    color: #ffffff !important;
}


    /* Buttons */
    .stButton > button,
    .stFormSubmitButton > button {
        border-radius: 10px;
        font-weight: 750;
        min-height: 44px;
    }

    .st-key-public_top_login button {
        background: linear-gradient(90deg, #7556dc, #9b65e8);
        color: #ffffff;
        border: 1px solid #c5a2ff;
        border-radius: 12px;
        font-weight: 800;
        min-height: 48px;
        box-shadow: 0 5px 18px rgba(117, 86, 220, 0.35);
    }

    .st-key-public_top_login button:hover {
        border-color: #ffffff;
        color: #ffffff;
        background: linear-gradient(90deg, #8868ed, #aa75f2);
    }

    /* Footer */
    .site-footer {
        text-align: center;
        color: #aeb5d0;
        padding: 30px 10px;
        line-height: 2;
        border-top: 1px solid rgba(190, 160, 255, 0.2);
        margin-top: 55px;
    }

    @media (max-width: 700px) {
        .block-container {
            padding-left: 5% !important;
            padding-right: 5% !important;
        }

        .hero-box {
            padding: 60px 15px;
        }

        .hero-box p {
            font-size: 15px;
        }

        .section-heading {
            font-size: 26px;
        }

        .brand-title {
            font-size: 23px;
        }
    }

    </style>
    """, unsafe_allow_html=True)

    # HEADER
    header_left, header_space, header_right = st.columns(
        [5, 3, 2],
        vertical_alignment="center"
    )

    with header_left:
        st.markdown("""
        <div class="brand-title">🚀 SEOForge AI</div>
        <div class="brand-subtitle">
            INTELLIGENT SEO AGENCY PLATFORM
        </div>
        """, unsafe_allow_html=True)

    with header_right:
        if st.button(
            "🔐 Login",
            key="public_top_login",
            type="primary",
            use_container_width=True
        ):
            st.session_state.show_login = True
            st.rerun()

    # HERO
    st.markdown("""
    <div class="hero-box">
        <div class="hero-eyebrow">
            WELCOME TO SEOFORGE AI
        </div>

    </div>
    """, unsafe_allow_html=True)

    _, hero_button, _ = st.columns([1, 2, 1])

    with hero_button:
        if st.button(
            "Explore Your SEO Growth →",
            type="primary",
            use_container_width=True,
            key="hero_login"
        ):
            st.session_state.show_login = True
            st.rerun()

    # ABOUT
    st.markdown("""
    <div class="section-heading">About SEOForge AI</div>
    <div class="section-sub">
        A smarter way to organize and manage SEO operations.
    </div>

    <div style="
        color:#d5d9ec;
        text-align:center;
        max-width:900px;
        margin:auto;
        line-height:1.9;
        font-size:16px;
    ">
        SEOForge AI is an SEO agency management platform that
        brings project planning, task coordination, progress
        monitoring and client communication together in one place.
        Our platform helps teams organize SEO work and keep clients
        informed about project progress.
    </div>
    """, unsafe_allow_html=True)

    # SERVICES
    st.markdown("""
    <div class="section-heading">Our Services</div>
    <div class="section-sub">
        Everything you need to strengthen your online visibility.
    </div>
    """, unsafe_allow_html=True)

    services = [
        (
            "🔍 Technical SEO",
            "Website audits, technical improvements and search health."
        ),
        (
            "✍️ SEO Content Strategy",
            "Keyword research, content planning and optimization."
        ),
        (
            "🔗 Link Building & Digital PR",
            "Authority-building strategies and digital outreach."
        ),
        (
            "📍 Local SEO",
            "Improve local search visibility and business discovery."
        ),
        (
            "🤖 AI Search Optimization",
            "Prepare your content for AI-powered search experiences."
        ),
        (
            "📊 SEO Analytics",
            "Track tasks, project progress and performance."
        )
    ]

    service_columns = st.columns(3)

    for index, (heading, description) in enumerate(services):
        with service_columns[index % 3]:
            st.markdown(
                f"""
                <div class="feature-card">
                    <h3>{heading}</h3>
                    <p>{description}</p>
                </div>
                """,
                unsafe_allow_html=True
            )

    # HOW IT WORKS
    st.markdown("""
    <div class="section-heading">How It Works</div>
    <div class="section-sub">
        A clear workflow from planning to delivery.
    </div>
    """, unsafe_allow_html=True)

    workflow = [
        ("01", "Plan"),
        ("02", "Assign"),
        ("03", "Execute"),
        ("04", "Monitor"),
        ("05", "Deliver")
    ]

    workflow_columns = st.columns(5)

    for column, (number, label) in zip(workflow_columns, workflow):
        with column:
            st.markdown(
                f"""
                <div class="step-card">
                    <h3>{number}</h3>
                    <p>{label}</p>
                </div>
                """,
                unsafe_allow_html=True
            )

    # CONTACT
    st.markdown("""
    <div class="section-heading">Contact Us</div>
    <div class="section-sub">
        Tell us about your business and your SEO goals.
    </div>
    """, unsafe_allow_html=True)

    with st.form("public_contact_form", clear_on_submit=True):
        name = st.text_input("Your Name")
        email = st.text_input("Your Email")
        subject = st.text_input("Subject")
        message = st.text_area("Your Message", height=130)

        submitted = st.form_submit_button(
            "Send Message",
            type="primary",
            use_container_width=True
        )

    if submitted:
        if not name.strip() or not email.strip() or not message.strip():
            st.warning("Please fill in your name, email and message.")

        elif (
            "@" not in email
            or "." not in email.rsplit("@", 1)[-1]
        ):
            st.warning("Please enter a valid email address.")

        else:
            try:
                supabase = get_supabase_client()

                if supabase is None:
                    st.error("Contact form is temporarily unavailable.")
                else:
                    supabase.table("contact_messages").insert({
                        "name": name.strip(),
                        "email": email.strip(),
                        "subject": subject.strip(),
                        "message": message.strip()
                    }).execute()

                    st.success(
                        "Thank you! Your message has been received."
                    )

            except Exception as e:
                st.error(f"Could not save your message: {e}")

    # FOOTER
    st.markdown("""
    <div class="site-footer">
        🚀 <b>SEOForge AI</b><br>
        Smarter SEO. Better Rankings. Measurable Growth.<br>
        © 2026 SEOForge AI
    </div>
    """, unsafe_allow_html=True)


# ==================================================
# LOGIN SCREEN
# ==================================================

def login_screen():

    st.markdown("""
    <style>
    header[data-testid="stHeader"] {
        display: none !important;
    }

    .stApp {
        background:
            radial-gradient(circle at 15% 10%, #30245f 0%, transparent 35%),
            linear-gradient(135deg, #080d1c, #111936 55%, #1b1234);
    }

    .block-container {
        max-width: 650px;
        padding-top: 3rem;
    }

    /* Make login-page headings and field labels clearly visible */
    [data-testid="stAppViewContainer"] h1,
    [data-testid="stAppViewContainer"] h2,
    [data-testid="stAppViewContainer"] h3,
    [data-testid="stAppViewContainer"] p,
    [data-testid="stAppViewContainer"] label,
    [data-testid="stWidgetLabel"] p,
    [data-testid="stMarkdownContainer"] p {
        color: #ffffff !important;
    }

    /* Keep helper text readable as well */
    [data-testid="stCaptionContainer"] {
        color: #e2e4f0 !important;
    }

    /* Divider should remain visible on the dark background */
    [data-testid="stDivider"] {
        border-color: rgba(220, 210, 255, 0.35) !important;
    }

    /* Back to Website button: readable in normal and hover states */
    .st-key-back_to_website button {
        background: #19264a !important;
        color: #ffffff !important;
        border: 1px solid #8b70df !important;
        border-radius: 10px !important;
        font-weight: 750 !important;
    }

    .st-key-back_to_website button:hover {
        background: #7556dc !important;
        color: #ffffff !important;
        border-color: #c5a2ff !important;
    }
    </style>
    """, unsafe_allow_html=True)

    if st.button("← Back to Website", key="back_to_website"):
        st.session_state.show_login = False
        st.rerun()

    st.title("🚀 SEOForge AI")
    st.subheader("Autonomous Multi-Agent SEO Agency Management System")
    st.divider()

    st.markdown("### Login to your account")

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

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
                    st.session_state.show_login = False
                    st.rerun()

                else:
                    st.error("Invalid login response.")

            except Exception as e:
                st.error(f"Login failed: {e}")


# ==================================================
# PUBLIC ROUTING
# ==================================================

if not st.session_state.logged_in:

    if st.session_state.show_login:
        public_navigation = st.navigation(
            [
                st.Page(
                    login_screen,
                    title="Login",
                    icon="🔐"
                )
            ],
            position="hidden"
        )
    else:
        public_navigation = st.navigation(
            [
                st.Page(
                    public_home,
                    title="Home",
                    icon="🏠"
                )
            ],
            position="hidden"
        )

    public_navigation.run()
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
# SIDEBAR
# ==================================================

logo_col, logout_col = st.sidebar.columns([5, 1])

with logo_col:
    st.markdown("### 🚀 SEOForge AI")

with logout_col:
    if st.button("↪", key="sidebar_logout", help="Logout"):
        do_logout()

if is_gemini_configured():
    st.sidebar.caption("🟢 Gemini AI Connected")
else:
    st.sidebar.caption("🟠 Gemini AI Not Configured")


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
        ["planned", "pending", "progress", "in progress", "Planned", "Pending", "In Progress"]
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

    pending_tasks = get_badge_count(
        "agent_tasks",
        in_filters={"status": ["planned", "pending", "Planned", "Pending"]}
    )

    completed_tasks = get_badge_count(
        "agent_tasks",
        in_filters={"status": ["complete", "completed", "done", "approved", "Completed"]}
    )

    in_progress_tasks = get_badge_count(
        "agent_tasks",
        in_filters={"status": ["progress", "in progress", "In Progress"]}
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Projects", total_projects)
    col2.metric("Pending Tasks", pending_tasks)
    col3.metric("Completed Tasks", completed_tasks)
    col4.metric("In Progress", in_progress_tasks)

    st.divider()
    st.subheader("Project Workflow")

    st.write("1. Generate proposals and submit them to Admin.")
    st.write("2. Create and manage client projects.")
    st.write("3. Generate work plans and assign tasks.")
    st.write("4. Monitor employee progress.")
    st.write("5. Review deliverables and communicate through Common Messages.")


# ==================================================
# CLIENT DASHBOARD
# ==================================================

def client_dashboard():

    st.title("👤 Client Dashboard")

    current_user = st.session_state.get("user") or {}
    client_id = current_user.get("client_id")

    if not client_id:
        st.error("Your account is not linked to a client. Please contact Admin.")
        return

    supabase = get_supabase_client()

    if supabase is None:
        st.error("Database connection unavailable.")
        return

    def load_client_data(table_name):
        try:
            response = (
                supabase.table(table_name)
                .select("*")
                .eq("client_id", str(client_id))
                .execute()
            )
            return response.data or []

        except Exception as e:
            st.error(f"Could not load {table_name}: {e}")
            return []

    projects = load_client_data("projects")
    deliverables = load_client_data("deliverables")
    invoices = load_client_data("billing_records")

    try:
        task_response = (
            supabase.table("agent_tasks")
            .select("*")
            .eq("client_id", str(client_id))
            .execute()
        )
        tasks = task_response.data or []

    except Exception as e:
        tasks = []
        st.warning(f"Could not load project tasks: {e}")

    completed_statuses = ["completed", "done", "approved"]

    completed_tasks = sum(
        1 for task in tasks
        if str(task.get("status", "")).lower() in completed_statuses
    )

    total_tasks = len(tasks)

    overall_progress = (
        int(completed_tasks / total_tasks * 100)
        if total_tasks else 0
    )

    st.markdown(
        f"### Welcome, {current_user.get('full_name') or 'Client'}!"
    )

    st.caption(
        "Monitor your company's SEO projects, deliverables and billing."
    )
    st.divider()

    deadlines = [
        str(project.get("deadline"))
        for project in projects
        if project.get("deadline")
    ]

    upcoming_deadline = min(deadlines) if deadlines else "Not scheduled"

    st.subheader("📊 Dashboard Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("📁 Total Projects", len(projects))
    col2.metric("📦 Total Deliverables", len(deliverables))
    col3.metric("🧾 Total Invoices", len(invoices))
    col4.metric("📅 Next Deadline", upcoming_deadline)

    st.divider()
    st.subheader("📈 Overall Working Progress")

    progress_col1, progress_col2 = st.columns(2)

    with progress_col1:
        st.metric("Work Completed", f"{overall_progress}%")
        st.progress(overall_progress / 100)

    with progress_col2:
        st.metric("Completed Tasks", f"{completed_tasks} / {total_tasks}")
        st.caption("Progress is calculated from completed company tasks.")

    st.divider()
    st.subheader("📁 My Projects")

    if projects:
        for project in projects:
            with st.container(border=True):
                st.markdown(
                    f"### {project.get('project_name') or 'Untitled Project'}"
                )

                info1, info2 = st.columns(2)

                with info1:
                    st.caption("WORKING STATUS")
                    st.write(project.get("status") or "Not Started")

                with info2:
                    st.caption("PROJECT DEADLINE")
                    st.write(project.get("deadline") or "Not specified")

                st.caption("Overall company task progress")
                st.progress(overall_progress / 100)
                st.write(f"**{overall_progress}% completed**")

    else:
        st.info("No projects assigned yet.")

    st.divider()
    st.subheader("📦 My Deliverables")

    if deliverables:
        for item in deliverables:
            with st.container(border=True):
                st.markdown(f"**{item.get('title', 'Deliverable')}**")
                st.caption(f"Type: {item.get('type', 'N/A')}")
                st.write(f"Status: {item.get('status', 'Pending')}")

                if item.get("output_summary"):
                    st.write(item["output_summary"])

                if item.get("live_url"):
                    st.markdown(
                        f"[🔗 View Deliverable]({item['live_url']})"
                    )
    else:
        st.info("No deliverables available yet.")

    st.divider()
    st.subheader("💳 My Billing")

    if invoices:
        total_paid = sum(
            float(item.get("amount") or 0)
            for item in invoices
            if str(item.get("status", "")).lower() == "paid"
        )

        pending_amount = sum(
            float(item.get("amount") or 0)
            for item in invoices
            if str(item.get("status", "")).lower() in ["pending", "overdue"]
        )

        bill_col1, bill_col2 = st.columns(2)

        bill_col1.metric("Paid Amount", f"€{total_paid:.2f}")
        bill_col2.metric("Pending Amount", f"€{pending_amount:.2f}")

        invoice_rows = []

        for item in invoices:
            invoice_rows.append({
                "Invoice Number": item.get("invoice_number"),
                "Description": item.get("description"),
                "Amount": (
                    f"{item.get('currency') or 'EUR'} "
                    f"{item.get('amount') or 0}"
                ),
                "Status": item.get("status"),
                "Due Date": item.get("due_date")
            })

        st.dataframe(
            pd.DataFrame(invoice_rows),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No billing records available.")

    st.divider()
    st.info("💬 For questions or updates, please use Common Messages.")


# ==================================================
# EMPLOYEE DASHBOARD
# ==================================================

def employee_dashboard():

    st.title("👤 Employee Dashboard")

    # Show save results after the rerun so messages are not immediately lost.
    task_flash_messages = st.session_state.pop("employee_task_flash_messages", [])
    for message_type, message_text in task_flash_messages:
        if message_type == "success":
            st.success(message_text)
        elif message_type == "warning":
            st.warning(message_text)
        else:
            st.error(message_text)

    current_user = st.session_state.get("user") or {}
    agent_id = str(current_user.get("agent_id") or "").upper().strip()

    if not agent_id:
        st.error("Your employee ID is not linked to this account. Please contact Admin.")
        return

    supabase = get_supabase_client()
    if supabase is None:
        st.error("Database connection unavailable.")
        return

    st.caption(f"Assigned employee ID: {agent_id}")
    st.write("View your assigned tasks and update their status below.")
    st.divider()

    try:
        response = (
            supabase.table("agent_tasks")
            .select("*")
            .eq("agent_id", agent_id)
            .order("created_at", desc=True)
            .execute()
        )
        tasks = response.data or []
    except Exception as e:
        st.error(f"Could not load your tasks: {e}")
        return

    if not tasks:
        st.info("No tasks have been assigned to you yet.")
        return

    completed_statuses = ["completed", "complete", "done", "approved"]
    progress_statuses = ["in progress", "progress"]

    completed = sum(
        1 for task in tasks
        if str(task.get("status") or "").strip().lower() in completed_statuses
    )
    in_progress = sum(
        1 for task in tasks
        if str(task.get("status") or "").strip().lower() in progress_statuses
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Assigned Tasks", len(tasks))
    c2.metric("In Progress", in_progress)
    c3.metric("Completed", completed)

    st.divider()

    status_options = ["Pending", "In Progress", "Completed", "Failed"]

    for index, task in enumerate(tasks):
        task_id = str(task.get("task_id") or "")
        title = task.get("title") or "Untitled Task"
        current_status = str(task.get("status") or "Pending").strip()

        # Display legacy database status values using the employee-friendly labels.
        status_display = {
            "planned": "Pending",
            "progress": "In Progress",
            "complete": "Completed",
            "completed": "Completed",
        }.get(current_status.lower(), current_status)

        options = status_options.copy()
        if status_display not in options:
            options.append(status_display)

        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.caption(
                f"Task ID: {task_id} • Priority: {task.get('priority') or 'Normal'}"
            )

            if task.get("description"):
                st.write(task["description"])

            selected_status = st.selectbox(
                "Task Status",
                options,
                index=options.index(status_display),
                key=f"employee_task_status_{agent_id}_{task_id or index}"
            )

            output_summary = ""
            output_details = ""

            if selected_status == "Completed":
                output_summary = st.text_area(
                    "Task Output Summary",
                    value=task.get("output_summary") or "",
                    key=f"output_summary_{agent_id}_{task_id or index}",
                    placeholder="Briefly describe the completed work..."
                )

                existing_payload = task.get("output_payload") or {}
                if isinstance(existing_payload, dict):
                    existing_details = existing_payload.get("details", "")
                else:
                    existing_details = str(existing_payload)

                output_details = st.text_area(
                    "Task Output Details",
                    value=existing_details,
                    key=f"output_details_{agent_id}_{task_id or index}",
                    placeholder="Enter detailed results, lead information, URLs, etc..."
                )

            if st.button(
                "Save Status",
                key=f"employee_save_task_{agent_id}_{task_id or index}",
                type="primary"
            ):
                if not task_id:
                    st.error("This task has no task ID and cannot be updated.")
                    continue

                now_utc = pd.Timestamp.now(tz="UTC").isoformat()

                # Keep the existing database status convention used by reports.
                database_status = {
                    "Pending": "planned",
                    "In Progress": "progress",
                    "Completed": "complete",
                    "Failed": "failed",
                }.get(selected_status, selected_status.lower())

                updates = {"status": database_status}

                if (
                    selected_status == "In Progress"
                    and not task.get("started_at")
                ):
                    updates["started_at"] = now_utc

                if selected_status == "Completed":
                    if not output_summary.strip():
                        st.warning("Please enter Task Output Summary.")
                        continue

                    updates["completed_at"] = now_utc
                    updates["output_summary"] = output_summary.strip()
                    updates["output_payload"] = {
                        "details": output_details.strip()
                    }

                try:
                    # Save the task and generated output to Supabase first.
                    update_result = (
                        supabase.table("agent_tasks")
                        .update(updates)
                        .eq("task_id", task_id)
                        .eq("agent_id", agent_id)
                        .select("task_id")
                        .execute()
                    )

                    if not update_result.data:
                        raise RuntimeError(
                            "No task was updated. Check the task ID, employee assignment, "
                            "and Supabase row-level security policies."
                        )

                    flash_messages = [
                        ("success", "Task status and output saved in Supabase.")
                    ]

                    # Automatically append completed task output to Google Sheets.
                    if selected_status == "Completed":
                        sheet_task = {
                            "task_id": task_id,
                            "agent_id": agent_id,
                            "title": title,
                            "task_type": task.get("task_type") or "",
                            "priority": task.get("priority") or "",
                            "status": "Completed",
                            "output_summary": output_summary.strip(),
                            "output_payload": {
                                "details": output_details.strip()
                            },
                            "completed_at": updates["completed_at"],
                        }

                        sheet_success, sheet_message = save_task_to_sheet(sheet_task)

                        if sheet_success:
                            flash_messages.append((
                                "success",
                                "Google Sheets: Task output saved successfully."
                            ))
                        else:
                            flash_messages.append((
                                "warning",
                                "Supabase saved the task, but Google Sheets "
                                f"could not save it: {sheet_message}"
                            ))

                    st.session_state["employee_task_flash_messages"] = flash_messages
                    st.rerun()

                except Exception as e:
                    st.error(f"Could not update task: {e}")


# ==================================================
# GENERATED LEADS
# ==================================================

def shared_generated_leads_page():

    st.title("👥 Generated Leads")
    st.caption("View leads collected by SEOForge AI Lead Generator.")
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
            if str(lead.get("status") or "Unknown") == selected_status
        ]

    if search.strip():
        term = search.strip().lower()

        filtered_leads = [
            lead for lead in filtered_leads
            if any(
                term in str(lead.get(field) or "").lower()
                for field in [
                    "company_name", "website", "email", "niche", "city"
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

        st.caption(f"Showing {len(filtered_leads)} of {total} leads")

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

        csv = display_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "⬇️ Download Leads CSV",
            data=csv,
            file_name="seoforge_generated_leads.csv",
            mime="text/csv"
        )

    else:
        st.info("No leads match your search or filter.")

    st.caption("View-only page: editing and deleting leads are disabled.")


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
        in_filters={"status": ["planned", "pending", "progress", "in progress", "Planned", "Pending", "In Progress"]}
    )

    unread_notifications = get_badge_count(
        "notifications",
        equals={"is_read": False}
    )

    common_unread = get_common_unread_count(current_user_id)

    pages = [
        st.Page(
            admin_overview,
            title="Overview",
            icon="📊",
            default=True
        ),
        create_page("pages/1_Leads.py", "Leads", "👥"),
        st.Page(
            shared_generated_leads_page,
            title="Generated Leads",
            icon="📋"
        ),
        create_page("pages/2_Clients.py", "Clients", "🏢"),
        create_page(
            "pages/3_Proposals.py",
            nav_title("Proposals", pending_proposals),
            "📝"
        ),
        create_page("pages/4_AI_Employees.py", "AI Employees", "🤖"),
        create_page(
            "pages/5_Tasks.py",
            nav_title("Tasks", open_task_count),
            "📋"
        ),
        create_page("pages/11_Projects.py", "Projects", "📁"),
        create_page("pages/6_Reports.py", "Reports", "📈"),
        create_page("pages/7_Billing.py", "Billing", "💳"),
        create_page(
            "pages/20_Common_Messages.py",
            nav_title("Messages", common_unread),
            "💬"
        ),
        create_page(
            "pages/9_Notifications.py",
            nav_title("Notifications", unread_notifications),
            "🔔"
        ),
        
create_page("pages/10_Settings.py", "Settings", "⚙️"),

]


elif role == "project_manager":

    reviewed_proposals = get_badge_count(
        "proposals",
        equals={"created_by": user_email},
        in_filters={"status": ["Approved", "Rejected"]}
    )

    planned_tasks = get_badge_count(
        "agent_tasks",
        in_filters={"status": ["planned", "pending", "Planned", "Pending"]}
    )

    in_progress_count = get_badge_count(
        "agent_tasks",
        in_filters={"status": ["progress", "in progress", "In Progress"]}
    )

    pending_deliverables = get_badge_count(
        "deliverables",
        equals={"status": "Pending"}
    )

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
            nav_title("AI Proposal Generation", reviewed_proposals),
            "📝"
        ),
        create_page(
            "pages/13_Project_Manager_Dashboard.py",
            "Projects (Create & My Projects)",
            "📁"
        ),
        create_page(
            "pages/14_Project_Manager_Work_Plans.py",
            nav_title("Work Plans & Task Assignment", planned_tasks),
            "📋"
        ),
        create_page(
            "pages/16_Project_Manager_Employee_Monitoring.py",
            nav_title("AI Employee Monitoring", in_progress_count),
            "🤖"
        ),
        create_page(
            "pages/17_Project_Manager_Deliverables.py",
            nav_title("Deliverables", pending_deliverables),
            "📦"
        ),
        create_page(
            "pages/20_Common_Messages.py",
            nav_title("Messages", common_unread),
            "💬"
        ),
        create_page(
    "pages/8_Gmail_Integration.py",
    "Gmail Integration",
    "📧"
)
    ]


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


elif role == "employee":

    agent_id = str(user.get("agent_id") or "").upper().strip()
    common_unread = get_common_unread_count(current_user_id)

    if agent_id == "AGT-01":
        pages = [
            st.Page(
                employee_dashboard,
                title="My Tasks",
                icon="📋",
                default=True
            ),
            create_page(
                "pages/18_AGT_01_Lead_Generator.py",
                "Lead Generator",
                "🎯"
            ),
            create_page(
                "pages/20_Common_Messages.py",
                nav_title("Messages", common_unread),
                "💬"
            )
        ]

    else:
        pages = [
            st.Page(
                employee_dashboard,
                title="My Tasks",
                icon="🤖",
                default=True
            ),
            create_page(
                "pages/20_Common_Messages.py",
                nav_title("Messages", common_unread),
                "💬"
            )
        ]


else:

    st.error(
        "Your account role is not recognized. Please contact Admin."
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

# Gmail OAuth Callback
params = st.query_params

if "code" in params and "state" in params:
    try:
        token_status = complete_auth(
            params["code"],
            params["state"]
        )

        st.success("Gmail authorization successful!")
        st.success("Gmail account connected and saved securely.")

        st.query_params.clear()
        st.rerun()

    except Exception as e:
        st.error(f"Gmail authorization failed: {e}")


