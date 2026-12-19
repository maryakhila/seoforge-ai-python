
import streamlit as st
from services.supabase_service import get_supabase_client

st.set_page_config(
    page_title="SEOForge AI Chat",
    page_icon="💬",
    layout="wide"
)

# -----------------------------
# DATABASE CONNECTION
# -----------------------------

supabase = get_supabase_client()

st.title("💬 Messages")
st.caption("Direct communication between Admin and Project Manager")

if supabase is None:
    st.error("Supabase connection failed.")
    st.stop()

# -----------------------------
# USER AUTHORIZATION
# -----------------------------

user = st.session_state.get("user", {})
role = user.get("role")

if role not in ["admin", "project_manager"]:
    st.error("You are not authorized to access this chat.")
    st.stop()

my_read_column = (
    "read_by_admin"
    if role == "admin"
    else "read_by_project_manager"
)

other_role = (
    "project_manager"
    if role == "admin"
    else "admin"
)

# -----------------------------
# LOAD MESSAGES
# -----------------------------

def load_messages():
    response = (
        supabase.table("manager_chat_messages")
        .select("*")
        .order("created_at", desc=False)
        .execute()
    )
    return response.data or []


try:
    messages = load_messages()
except Exception as e:
    st.error(f"Could not load messages: {e}")
    st.stop()

# -----------------------------
# UNREAD NOTIFICATIONS
# -----------------------------

unread_messages = [
    msg for msg in messages
    if msg.get("sender") == other_role
    and not msg.get(my_read_column, False)
]

unread_count = len(unread_messages)

col1, col2 = st.columns([4, 1])

with col1:
    st.subheader(
        "Admin Chat"
        if role == "admin"
        else "Project Manager Chat"
    )

with col2:
    if unread_count > 0:
        st.markdown(
            f"""
            <div style="
                background:#fee2e2;
                color:#b91c1c;
                padding:9px;
                border-radius:20px;
                text-align:center;
                font-weight:bold;
            ">
                🔴 {unread_count} New
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        st.caption("🔔 No new messages")

# -----------------------------
# MARK ALL INCOMING MESSAGES READ
# -----------------------------

if unread_count > 0:

    if st.button(
        f"📩 Read {unread_count} New Message(s)",
        use_container_width=True
    ):
        try:
            for msg in unread_messages:
                supabase.table(
                    "manager_chat_messages"
                ).update({
                    my_read_column: True
                }).eq("id", msg["id"]).execute()

            st.rerun()

        except Exception as e:
            st.error(f"Could not mark messages as read: {e}")

# -----------------------------
# CONVERSATION
# -----------------------------

st.divider()
st.subheader("💬 Conversation")

if not messages:
    st.info("No messages yet. Send your first message below.")

for msg in messages:

    sender = msg.get("sender", "")
    is_mine = sender == role

    with st.chat_message(
        "user" if is_mine else "assistant"
    ):

        sender_name = (
            "You"
            if is_mine
            else sender.replace("_", " ").title()
        )

        st.caption(
            f"{sender_name} · {msg.get('created_at', '')}"
        )

        st.write(msg.get("message", ""))

        # Mark incoming message as read
        if not is_mine and not msg.get(my_read_column, False):
            try:
                supabase.table(
                    "manager_chat_messages"
                ).update({
                    my_read_column: True
                }).eq("id", msg["id"]).execute()
            except Exception:
                pass

# -----------------------------
# REPLY BOX
# -----------------------------

st.divider()
st.subheader("✉️ Send Message / Reply")

with st.form(
    "chat_reply_form",
    clear_on_submit=True
):

    reply = st.text_input(
        "Your message",
        placeholder="Type your message or reply here..."
    )

    send_button = st.form_submit_button(
        "➤ Send Message",
        use_container_width=True
    )

    if send_button:

        if not reply.strip():
            st.warning("Please type a message.")

        else:

            try:
                new_message = {
                    "sender": role,
                    "message": reply.strip(),
                    "read_by_admin": role == "admin",
                    "read_by_project_manager": (
                        role == "project_manager"
                    )
                }

                supabase.table(
                    "manager_chat_messages"
                ).insert(new_message).execute()

                st.success("Message sent successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Message could not be sent: {e}")

# -----------------------------
# REFRESH
# -----------------------------

if st.button("🔄 Refresh Messages", use_container_width=True):
    st.rerun()
