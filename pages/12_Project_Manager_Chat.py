
import streamlit as st
from services.supabase_service import get_supabase_client

st.set_page_config(
    page_title="SEOForge Messages",
    page_icon="💬",
    layout="wide"
)

st.title("💬 Messages")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection failed.")
    st.stop()

user = st.session_state.get("user", {})
role = user.get("role", "")
agent_id = str(user.get("agent_id") or "").upper()

# Map AGT-01 employee to chat identity
if role == "employee" and agent_id == "AGT-01":
    chat_role = "AGT-01"
else:
    chat_role = role

if chat_role not in ["admin", "project_manager", "AGT-01"]:
    st.error("You are not authorized to access this chat.")
    st.stop()


# ==================================================
# CHAT SETTINGS
# ==================================================

READ_COLUMNS = {
    "admin": "read_by_admin",
    "project_manager": "read_by_project_manager",
    "AGT-01": "read_by_agt01"
}

DISPLAY_NAMES = {
    "admin": "Admin",
    "project_manager": "Project Manager",
    "AGT-01": "AGT-01 Lead Generator"
}

if chat_role == "admin":
    allowed_senders = ["admin", "project_manager"]
    default_recipient = "project_manager"

elif chat_role == "AGT-01":
    allowed_senders = ["AGT-01", "project_manager"]
    default_recipient = "project_manager"

else:
    allowed_senders = [
        "admin",
        "project_manager",
        "AGT-01"
    ]
    default_recipient = "admin"


# ==================================================
# SESSION STATE
# ==================================================

if "selected_message_id" not in st.session_state:
    st.session_state.selected_message_id = None

if "compose_new_message" not in st.session_state:
    st.session_state.compose_new_message = False

if "show_unread_only" not in st.session_state:
    st.session_state.show_unread_only = False


# ==================================================
# LOAD MESSAGES
# ==================================================

def load_messages():
    response = (
        supabase.table("manager_chat_messages")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


try:
    all_messages = load_messages()
except Exception as e:
    st.error(f"Could not load messages: {e}")
    st.stop()


# ==================================================
# MESSAGE VISIBILITY
# ==================================================

def is_visible_to_user(msg):

    sender = msg.get("sender")
    recipient = msg.get("recipient")

    if chat_role == "project_manager":
        return (
            sender in allowed_senders
            and (
                recipient is None
                or recipient == ""
                or recipient == "project_manager"
                or sender == "project_manager"
            )
        )

    if recipient:
        return (
            sender == chat_role
            or recipient == chat_role
        )

    # Compatibility with older messages
    return sender in allowed_senders


messages = [
    msg for msg in all_messages
    if is_visible_to_user(msg)
]


# ==================================================
# UNREAD MESSAGES
# ==================================================

read_column = READ_COLUMNS[chat_role]

unread_messages = [
    msg for msg in messages
    if msg.get("sender") != chat_role
    and (
        msg.get("recipient") == chat_role
        or (
            not msg.get("recipient")
            and msg.get("sender") in allowed_senders
        )
    )
    and not msg.get(read_column, False)
]

unread_count = len(unread_messages)


# ==================================================
# TOP BAR
# ==================================================

top1, top2, top3 = st.columns([3, 1, 1])

with top1:
    st.caption(
        f"Signed in as: {DISPLAY_NAMES[chat_role]}"
    )

with top2:
    if unread_count:
        st.markdown(
            f"🔴 **{unread_count} New Messages**"
        )
    else:
        st.caption("🔔 No new messages")

with top3:
    if st.button("🔄 Refresh"):
        st.rerun()

st.divider()


# ==================================================
# NEW MESSAGE
# ==================================================

if st.button(
    "✏️ Compose New Message",
    use_container_width=True
):
    st.session_state.compose_new_message = (
        not st.session_state.compose_new_message
    )
    st.session_state.selected_message_id = None
    st.rerun()


if st.session_state.compose_new_message:

    st.subheader("New Message")

    if chat_role == "project_manager":

        recipient_options = {
            "Admin": "admin",
            "AGT-01 Lead Generator": "AGT-01"
        }

        selected_recipient_name = st.selectbox(
            "Send message to",
            list(recipient_options.keys())
        )

        recipient = recipient_options[
            selected_recipient_name
        ]

    elif chat_role == "admin":
        recipient = "project_manager"
        st.info("To: Project Manager")

    else:
        recipient = "project_manager"
        st.info("To: Project Manager")

    with st.form("new_message_form", clear_on_submit=True):

        new_text = st.text_area(
            "Message",
            placeholder="Write your message here...",
            height=120
        )

        send_new = st.form_submit_button(
            "Send Message",
            use_container_width=True
        )

        if send_new:

            if not new_text.strip():
                st.warning("Please enter a message.")

            else:
                try:
                    message_data = {
                        "sender": chat_role,
                        "recipient": recipient,
                        "message": new_text.strip(),
                        "read_by_admin": chat_role == "admin",
                        "read_by_project_manager": (
                            chat_role == "project_manager"
                        ),
                        "read_by_agt01": chat_role == "AGT-01"
                    }

                    supabase.table(
                        "manager_chat_messages"
                    ).insert(message_data).execute()

                    st.session_state.compose_new_message = False
                    st.session_state.selected_message_id = None

                    st.success("Message sent successfully!")
                    st.rerun()

                except Exception as e:
                    st.error(f"Could not send message: {e}")

    st.divider()


# ==================================================
# INBOX
# ==================================================

left, right = st.columns([1, 2])

main_messages = [
    msg for msg in messages
    if not msg.get("reply_to_id")
]

with left:

    st.subheader("📥 Inbox")

    if unread_count > 0:

        if st.button(
            f"🔴 Unread ({unread_count})",
            use_container_width=True
        ):
            st.session_state.show_unread_only = (
                not st.session_state.show_unread_only
            )
            st.rerun()

    if st.button(
        "All Messages",
        use_container_width=True
    ):
        st.session_state.show_unread_only = False
        st.rerun()

    visible_messages = main_messages

    if st.session_state.show_unread_only:
        visible_messages = [
            msg for msg in main_messages
            if msg.get("sender") != chat_role
            and not msg.get(read_column, False)
        ]

    if not visible_messages:
        st.info("No messages in your inbox.")

    for msg in visible_messages:

        sender = msg.get("sender", "Unknown")
        sender_name = DISPLAY_NAMES.get(
            sender,
            sender.replace("_", " ").title()
        )

        is_unread = (
            sender != chat_role
            and not msg.get(read_column, False)
        )

        message_text = msg.get("message", "")

        preview = (
            message_text[:45] + "..."
            if len(message_text) > 45
            else message_text
        )

        label = (
            f"🔴 {sender_name}\n{preview}"
            if is_unread
            else f"✉️ {sender_name}\n{preview}"
        )

        if st.button(
            label,
            key=f"message_{msg['id']}",
            use_container_width=True
        ):

            st.session_state.selected_message_id = msg["id"]
            st.session_state.compose_new_message = False

            if is_unread:

                try:
                    supabase.table(
                        "manager_chat_messages"
                    ).update({
                        read_column: True
                    }).eq("id", msg["id"]).execute()

                except Exception:
                    pass

            st.rerun()


# ==================================================
# SELECTED MESSAGE
# ==================================================

with right:

    st.subheader("📨 Message")

    selected_id = st.session_state.selected_message_id

    selected = next(
        (
            msg for msg in messages
            if str(msg.get("id")) == str(selected_id)
        ),
        None
    )

    if selected:

        sender = selected.get("sender", "Unknown")

        sender_name = DISPLAY_NAMES.get(
            sender,
            sender.replace("_", " ").title()
        )

        st.markdown(f"**From:** {sender_name}")

        recipient_name = DISPLAY_NAMES.get(
            selected.get("recipient"),
            selected.get("recipient", "Legacy conversation")
        )

        st.caption(
            f"To: {recipient_name} · "
            f"{selected.get('created_at', '')}"
        )

        st.divider()

        st.markdown("**Message:**")
        st.write(selected.get("message", ""))

        # Find replies
        replies = [
            msg for msg in messages
            if str(msg.get("reply_to_id")) == str(selected_id)
        ]

        if replies:

            st.markdown("### Conversation Replies")

            for reply in reversed(replies):

                reply_sender = reply.get(
                    "sender",
                    "Unknown"
                )

                reply_name = DISPLAY_NAMES.get(
                    reply_sender,
                    reply_sender
                )

                with st.chat_message(
                    "user" if reply_sender == chat_role
                    else "assistant"
                ):

                    st.caption(
                        f"{reply_name} · "
                        f"{reply.get('created_at', '')}"
                    )

                    st.write(reply.get("message", ""))

                # Mark incoming reply as read
                if (
                    reply_sender != chat_role
                    and not reply.get(read_column, False)
                ):

                    try:
                        supabase.table(
                            "manager_chat_messages"
                        ).update({
                            read_column: True
                        }).eq("id", reply["id"]).execute()

                    except Exception:
                        pass

        # ==========================================
        # REPLY
        # ==========================================

        st.divider()
        st.markdown("### ↩️ Reply")

        # Determine reply recipient
        if selected.get("sender") == chat_role:
            reply_recipient = selected.get("recipient")
        else:
            reply_recipient = selected.get("sender")

        if not reply_recipient:
            if chat_role == "project_manager":
                reply_recipient = (
                    "AGT-01"
                    if selected.get("sender") == "AGT-01"
                    else "admin"
                )
            elif chat_role == "AGT-01":
                reply_recipient = "project_manager"
            else:
                reply_recipient = "project_manager"

        with st.form(
            f"reply_form_{selected_id}",
            clear_on_submit=True
        ):

            reply_text = st.text_area(
                "Your reply",
                placeholder="Write your reply...",
                height=100
            )

            send_reply = st.form_submit_button(
                "Send Reply",
                use_container_width=True
            )

            if send_reply:

                if not reply_text.strip():
                    st.warning("Please enter your reply.")

                else:
                    try:
                        reply_data = {
                            "sender": chat_role,
                            "recipient": reply_recipient,
                            "message": reply_text.strip(),
                            "reply_to_id": selected_id,
                            "read_by_admin": chat_role == "admin",
                            "read_by_project_manager": (
                                chat_role == "project_manager"
                            ),
                            "read_by_agt01": chat_role == "AGT-01"
                        }

                        supabase.table(
                            "manager_chat_messages"
                        ).insert(reply_data).execute()

                        st.success("Reply sent!")
                        st.rerun()

                    except Exception as e:
                        st.error(
                            f"Could not send reply: {e}"
                        )

    else:

        st.info(
            "Select a message from your Inbox to read it. "
            "You can reply after opening a message."
        )
