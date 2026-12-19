
import streamlit as st
from datetime import datetime, timezone

from services.supabase_service import get_supabase_client


st.title("💬 AGT-01 ↔ Project Manager Chat")
st.caption("Private conversation between Lead Generator and Project Manager")


# ------------------------------------------
# CURRENT USER
# ------------------------------------------

user = st.session_state.get("user", {})

if not isinstance(user, dict):
    st.error("Please login first.")
    st.stop()

role = str(user.get("role") or "").lower().strip()
agent_id = str(user.get("agent_id") or "").upper().strip()

is_manager = role in ("project_manager", "projectmanager", "manager")
is_agt01 = role == "employee" and agent_id == "AGT-01"

if not (is_manager or is_agt01):
    st.error("You are not authorized to access this chat.")
    st.stop()

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection unavailable.")
    st.stop()


# ------------------------------------------
# LOAD MESSAGES
# ------------------------------------------

try:
    response = (
        supabase.table("agt01_pm_chat_messages")
        .select("*")
        .order("created_at", desc=False)
        .execute()
    )

    messages = response.data or []

except Exception as e:
    st.error(f"Could not load chat: {e}")
    st.stop()


# ------------------------------------------
# DISPLAY MESSAGES
# ------------------------------------------

for message in messages:

    sender = message.get("sender", "Unknown")
    content = message.get("message", "")
    timestamp = message.get("created_at", "")

    is_me = (
        (is_manager and sender == "project_manager")
        or (is_agt01 and sender == "AGT-01")
    )

    with st.chat_message("user" if is_me else "assistant"):
        st.markdown(f"**{sender}**")
        st.write(content)

        if timestamp:
            st.caption(timestamp)


# ------------------------------------------
# SEND MESSAGE
# ------------------------------------------

st.divider()

with st.form("agt01_pm_chat_form", clear_on_submit=True):

    new_message = st.text_area(
        "Write your message",
        placeholder="Type your message here..."
    )

    send = st.form_submit_button(
        "➤ Send Message",
        type="primary",
        use_container_width=True
    )

if send:

    if not new_message.strip():
        st.warning("Please enter a message.")

    else:
        sender_value = (
            "project_manager" if is_manager else "AGT-01"
        )

        try:
            supabase.table("agt01_pm_chat_messages").insert({
                "sender": sender_value,
                "message": new_message.strip()
            }).execute()

            st.success("Message sent!")
            st.rerun()

        except Exception as e:
            st.error(f"Could not send message: {e}")


if st.button("🔄 Refresh Chat"):
    st.rerun()
