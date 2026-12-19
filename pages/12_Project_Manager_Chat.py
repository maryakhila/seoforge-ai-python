
import streamlit as st
from services.supabase_service import get_supabase_client

st.set_page_config(
    page_title="SEOForge AI Chat",
    page_icon="💬",
    layout="wide"
)

supabase = get_supabase_client()

st.title("💬 Messages")
st.caption("Admin ↔ Project Manager")

if supabase is None:
    st.error("Supabase connection failed.")
    st.stop()

# Logged-in user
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

# Load messages
try:
    result = (
        supabase.table("manager_chat_messages")
        .select("*")
        .order("created_at", desc=False)
        .execute()
    )

    messages = result.data or []

except Exception as e:
    st.error(f"Could not load messages: {e}")
    st.stop()

# Count unread messages sent by the other person
unread_messages = [
    msg for msg in messages
    if msg.get("sender") == other_role
    and not msg.get(my_read_column, False)
]

unread_count = len(unread_messages)

# Header and notification
col1, col2 = st.columns([4, 1])

with col1:
    st.subheader(
        "Admin" if role == "admin" else "Project Manager"
    )

with col2:
    if unread_count > 0:
        st.markdown(
            f"""
            <div style="
                background:#fee2e2;
                color:#b91c1c;
                padding:8px 12px;
                border-radius:20px;
                text-align:center;
                font-weight:bold;
            ">
                🔔 {unread_count} New
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        st.caption("🔔 No new messages")

# Notification button
if unread_count > 0:
    button_label = f"🔔 View {unread_count} new message(s)"
else:
    button_label = "💬 Open conversation"

if st.button(button_label, use_container_width=True):
    try:
        # Mark incoming messages as read
        for msg in unread_messages:
            supabase.table("manager_chat_messages").update({
                my_read_column: True
            }).eq("id", msg["id"]).execute()

        st.session_state["show_chat_messages"] = True
        st.rerun()

    except Exception as e:
        st.error(f"Could not update message status: {e}")

st.divider()

# Compact message composer
st.subheader("✉️ Send a message")

with st.form("chat_message_form", clear_on_submit=True):
    new_message = st.text_input(
        "Message",
        placeholder="Type your message..."
    )

    send_button = st.form_submit_button(
        "Send Message",
        use_container_width=True
    )

    if send_button:
        if not new_message.strip():
            st.warning("Please type a message.")
        else:
            try:
                new_row = {
                    "sender": role,
                    "message": new_message.strip(),
                    "read_by_admin": role == "admin",
                    "read_by_project_manager": role == "project_manager"
                }

                supabase.table(
                    "manager_chat_messages"
                ).insert(new_row).execute()

                st.session_state["show_chat_messages"] = True
                st.rerun()

            except Exception as e:
                st.error(f"Message could not be sent: {e}")

st.divider()

# Show full conversation only when opened
if st.session_state.get("show_chat_messages", False):

    st.subheader("Conversation")

    if st.button("Close conversation"):
        st.session_state["show_chat_messages"] = False
        st.rerun()

    if not messages:
        st.info("No messages yet.")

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

            # Display complete message
            st.write(msg.get("message", ""))

else:
    if unread_count > 0:
        st.info(
            f"You have {unread_count} unread message(s). "
            "Click the notification above to read them."
        )
    else:
        st.caption(
            "Click Open conversation to view your chat history."
        )

if st.button("🔄 Refresh", use_container_width=True):
    st.rerun()
