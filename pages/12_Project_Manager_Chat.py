
import streamlit as st
from services.supabase_service import get_supabase_client

st.set_page_config(
    page_title="Admin - Project Manager Chat",
    page_icon="💬",
    layout="wide"
)

st.title("💬 Admin ↔ Project Manager Chat")
st.caption("Direct communication between Admin and Project Manager")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection failed.")
    st.stop()

# Identify logged-in role
user = st.session_state.get("user", {})

role = user.get("role")

if role not in ["admin", "project_manager"]:
    st.error("You are not authorized to access this chat.")
    st.stop()

sender = role

# Send message
st.subheader("Send a message")

with st.form("send_chat_message", clear_on_submit=True):
    message = st.text_area(
        "Your message",
        placeholder="Type your message here..."
    )
    send = st.form_submit_button("Send Message")

    if send:
        if message.strip():
            try:
                supabase.table("manager_chat_messages").insert({
                    "sender": sender,
                    "message": message.strip()
                }).execute()

                st.success("Message sent!")
                st.rerun()

            except Exception as e:
                st.error(f"Could not send message: {e}")
        else:
            st.warning("Please enter a message.")

st.divider()

# Display conversation
st.subheader("Conversation")

if st.button("🔄 Refresh Messages"):
    st.rerun()

try:
    response = (
        supabase.table("manager_chat_messages")
        .select("*")
        .order("created_at", desc=False)
        .execute()
    )

    messages = response.data or []

    if not messages:
        st.info("No messages yet. Start the conversation!")

    for item in messages:
        is_mine = item.get("sender") == sender

        with st.chat_message(
            "user" if is_mine else "assistant"
        ):
            st.caption(
                f"{item.get('sender', '').replace('_', ' ').title()} "
                f"• {item.get('created_at', '')}"
            )
            st.write(item.get("message", ""))

except Exception as e:
    st.error(f"Could not load messages: {e}")
