
import streamlit as st
from services.supabase_service import get_supabase_client

st.set_page_config(
    page_title="AGT-01 Project Manager Chat",
    page_icon="💬",
    layout="wide"
)

st.title("💬 AGT-01 ↔ Project Manager Chat")
st.caption("Private conversation between Lead Generator and Project Manager")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection failed.")
    st.stop()


# ==========================================
# IDENTIFY LOGGED-IN USER
# ==========================================

user = st.session_state.get("user", {})

if not isinstance(user, dict):
    user = {}

profile = user.get("profile", {})
if not isinstance(profile, dict):
    profile = {}

user_metadata = user.get("user_metadata", {})
if not isinstance(user_metadata, dict):
    user_metadata = {}

# Read role from available session locations
raw_role = (
    user.get("role")
    or profile.get("role")
    or user_metadata.get("role")
    or st.session_state.get("role")
    or ""
)

role = str(raw_role).strip().lower().replace("-", "_").replace(" ", "_")

# Read agent ID
raw_agent_id = (
    user.get("agent_id")
    or profile.get("agent_id")
    or user_metadata.get("agent_id")
    or st.session_state.get("agent_id")
    or ""
)

agent_id = str(raw_agent_id).strip().upper()


# ==========================================
# ACCESS CONTROL
# ==========================================

is_agt01 = (
    role == "employee"
    and agent_id == "AGT-01"
)

is_project_manager = role in [
    "project_manager",
    "projectmanager",
    "manager"
]

if is_agt01:
    chat_role = "AGT-01"

elif is_project_manager:
    chat_role = "project_manager"

else:
    st.error("You are not authorized to access this chat.")
    st.info(
        "This chat is only for AGT-01 Lead Generator "
        "and the Project Manager."
    )
    st.stop()


# ==========================================
# CHAT SETTINGS
# ==========================================

display_names = {
    "AGT-01": "AGT-01 Lead Generator",
    "project_manager": "Project Manager"
}

read_column = (
    "read_by_agt01"
    if chat_role == "AGT-01"
    else "read_by_project_manager"
)

other_role = (
    "project_manager"
    if chat_role == "AGT-01"
    else "AGT-01"
)


# ==========================================
# LOAD MESSAGES
# ==========================================

def load_messages():
    response = (
        supabase.table("agt01_pm_chat_messages")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def mark_as_read(message_id):
    (
        supabase.table("agt01_pm_chat_messages")
        .update({read_column: True})
        .eq("id", message_id)
        .execute()
    )


def send_message(message):
    data = {
        "sender": chat_role,
        "message": message.strip()
    }

    (
        supabase.table("agt01_pm_chat_messages")
        .insert(data)
        .execute()
    )


try:
    messages = load_messages()

except Exception as e:
    st.error(f"Could not load messages: {e}")
    st.stop()


# ==========================================
# MARK INCOMING MESSAGES AS READ
# ==========================================

for msg in messages:
    if (
        msg.get("sender") == other_role
        and not msg.get(read_column, False)
    ):
        try:
            mark_as_read(msg["id"])
        except Exception:
            pass


# ==========================================
# CHAT HEADER
# ==========================================

st.caption(f"Signed in as: {display_names[chat_role]}")

if st.button("🔄 Refresh Chat"):
    st.rerun()

st.divider()


# ==========================================
# CONVERSATION
# ==========================================

st.subheader("📨 Conversation")

if not messages:
    st.info("No messages yet. Start the conversation!")

for msg in reversed(messages):

    sender = msg.get("sender", "")
    is_me = sender == chat_role

    with st.chat_message("user" if is_me else "assistant"):

        st.caption(
            display_names.get(sender, sender)
        )

        st.write(msg.get("message", ""))

        st.caption(
            str(msg.get("created_at", ""))
        )


# ==========================================
# SEND MESSAGE
# ==========================================

st.divider()

st.subheader("✉️ Send Message")

if chat_role == "AGT-01":
    placeholder = "Write your message to the Project Manager..."
else:
    placeholder = "Write your message to AGT-01..."

with st.form("agt01_pm_message_form", clear_on_submit=True):

    message_text = st.text_area(
        "Your message",
        placeholder=placeholder,
        height=120
    )

    send = st.form_submit_button(
        "Send Message",
        use_container_width=True
    )

    if send:

        if not message_text.strip():
            st.warning("Please enter a message.")

        else:
            try:
                send_message(message_text)

                st.success("Message sent successfully!")

                st.rerun()

            except Exception as e:
                st.error(f"Could not send message: {e}")
