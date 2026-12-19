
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

user = st.session_state.get("user", {})
role = str(user.get("role", "")).lower()
agent_id = str(user.get("agent_id") or "").upper()

# Only AGT-01 and Project Manager can access
if not (
    (role == "employee" and agent_id == "AGT-01")
    or role == "project_manager"
):
    st.error("You are not authorized to access this chat.")
    st.stop()

chat_role = (
    "AGT-01"
    if role == "employee"
    else "project_manager"
)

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

# Load ONLY dedicated AGT-01 chat table
def load_messages():
    response = (
        supabase.table("agt01_pm_chat_messages")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def mark_as_read(message_id):
    supabase.table("agt01_pm_chat_messages").update({
        read_column: True
    }).eq("id", message_id).execute()


def send_message(message, reply_to_id=None):
    data = {
        "sender": chat_role,
        "message": message.strip()
    }

    if reply_to_id:
        data["reply_to_id"] = reply_to_id

    supabase.table("agt01_pm_chat_messages").insert(
        data
    ).execute()


try:
    messages = load_messages()
except Exception as e:
    st.error(f"Could not load messages: {e}")
    st.stop()

# Mark incoming messages as read
for msg in messages:
    if (
        msg.get("sender") == other_role
        and not msg.get(read_column, False)
    ):
        try:
            mark_as_read(msg["id"])
        except Exception:
            pass

st.caption(f"Signed in as: {display_names[chat_role]}")

if st.button("🔄 Refresh"):
    st.rerun()

st.divider()

# Conversation
st.subheader("📨 Conversation")

if not messages:
    st.info("No messages yet. Start the conversation!")

for msg in reversed(messages):
    sender = msg.get("sender", "")
    is_me = sender == chat_role

    with st.chat_message("user" if is_me else "assistant"):
        st.caption(display_names.get(sender, sender))
        st.write(msg.get("message", ""))
        st.caption(str(msg.get("created_at", "")))

        if msg.get("reply_to_id"):
            st.caption("↳ Reply")

st.divider()

# Send message
st.subheader("✉️ Send Message")

with st.form("agt01_pm_message_form", clear_on_submit=True):
    message_text = st.text_area(
        "Your message",
        placeholder="Write your message to the Project Manager..."
        if chat_role == "AGT-01"
        else "Write your message to AGT-01...",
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
