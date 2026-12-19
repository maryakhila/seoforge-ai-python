
import streamlit as st
from services.supabase_service import get_supabase_client

st.set_page_config(
    page_title="SEOForge Messages",
    page_icon="💬",
    layout="wide"
)

# -----------------------------
# DATABASE AND LOGIN
# -----------------------------

supabase = get_supabase_client()

st.title("💬 Messages")

if supabase is None:
    st.error("Supabase connection failed.")
    st.stop()

user = st.session_state.get("user", {})
role = user.get("role")

if role not in ["admin", "project_manager"]:
    st.error("You are not authorized to access this chat.")
    st.stop()

other_role = (
    "project_manager" if role == "admin" else "admin"
)

read_column = (
    "read_by_admin"
    if role == "admin"
    else "read_by_project_manager"
)

other_name = (
    "Project Manager" if role == "admin" else "Admin"
)

# -----------------------------
# SESSION STATE
# -----------------------------

if "selected_message_id" not in st.session_state:
    st.session_state.selected_message_id = None

if "compose_new_message" not in st.session_state:
    st.session_state.compose_new_message = False

if "show_unread_only" not in st.session_state:
    st.session_state.show_unread_only = False


# -----------------------------
# LOAD MESSAGES
# -----------------------------

def load_messages():
    response = (
        supabase.table("manager_chat_messages")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


try:
    messages = load_messages()
except Exception as e:
    st.error(f"Could not load messages: {e}")
    st.stop()


# -----------------------------
# UNREAD COUNT
# -----------------------------

unread_messages = [
    msg for msg in messages
    if msg.get("sender") == other_role
    and not msg.get(read_column, False)
]

unread_count = len(unread_messages)

# -----------------------------
# TOP BAR
# -----------------------------

top1, top2, top3 = st.columns([3, 1, 1])

with top1:
    st.caption(f"Signed in as: {role.replace('_', ' ').title()}")

with top2:
    if unread_count:
        st.markdown(
            f"""
            <div style="
                background:#fee2e2;
                color:#b91c1c;
                padding:8px;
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

with top3:
    if st.button("🔄 Refresh"):
        st.rerun()

st.divider()

# -----------------------------
# NEW MESSAGE BUTTON
# -----------------------------

if st.button(
    "✏️ Compose New Message",
    use_container_width=True
):
    st.session_state.compose_new_message = (
        not st.session_state.compose_new_message
    )
    st.session_state.selected_message_id = None
    st.rerun()


# -----------------------------
# COMPOSE NEW MESSAGE
# -----------------------------

if st.session_state.compose_new_message:

    st.subheader(f"New message to {other_name}")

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
                    supabase.table(
                        "manager_chat_messages"
                    ).insert({
                        "sender": role,
                        "message": new_text.strip(),
                        "read_by_admin": role == "admin",
                        "read_by_project_manager": (
                            role == "project_manager"
                        )
                    }).execute()

                    st.session_state.compose_new_message = False
                    st.session_state.selected_message_id = None

                    st.success("Message sent successfully!")
                    st.rerun()

                except Exception as e:
                    st.error(f"Could not send message: {e}")

    st.divider()


# -----------------------------
# INBOX AND MESSAGE VIEW
# -----------------------------

left, right = st.columns([1, 2])

# Only main messages appear in inbox.
# Replies are displayed inside their parent message.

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

    if st.button("All Messages", use_container_width=True):
        st.session_state.show_unread_only = False
        st.rerun()

    visible_messages = main_messages

    if st.session_state.show_unread_only:
        visible_messages = [
            msg for msg in main_messages
            if msg.get("sender") == other_role
            and not msg.get(read_column, False)
        ]

    if not visible_messages:
        st.info("No messages in your inbox.")

    for msg in visible_messages:

        sender = msg.get("sender", "")
        sender_name = sender.replace("_", " ").title()

        is_unread = (
            sender == other_role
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

            # Mark parent message as read
            if sender == other_role and is_unread:
                try:
                    supabase.table(
                        "manager_chat_messages"
                    ).update({
                        read_column: True
                    }).eq("id", msg["id"]).execute()
                except Exception:
                    pass

            st.rerun()


# -----------------------------
# OPEN SELECTED MESSAGE
# -----------------------------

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

        sender_name = selected.get(
            "sender", ""
        ).replace("_", " ").title()

        st.markdown(f"**From:** {sender_name}")
        st.caption(selected.get("created_at", ""))

        st.markdown("---")

        st.markdown(
            f"""
            <div style="
                padding:18px;
                border-radius:12px;
                background:rgba(128,128,128,0.10);
                min-height:100px;
            ">
                {selected.get("message", "")}
            </div>
            """,
            unsafe_allow_html=True
        )

        # Find replies to this message
        replies = [
            msg for msg in messages
            if str(msg.get("reply_to_id")) == str(selected_id)
        ]

        if replies:

            st.markdown("### Conversation replies")

            for reply in reversed(replies):

                reply_sender = reply.get(
                    "sender", ""
                ).replace("_", " ").title()

                with st.chat_message(
                    "user" if reply.get("sender") == role
                    else "assistant"
                ):
                    st.caption(
                        f"{reply_sender} · "
                        f"{reply.get('created_at', '')}"
                    )
                    st.write(reply.get("message", ""))

                # Mark incoming replies as read
                if (
                    reply.get("sender") == other_role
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

        # -----------------------------
        # REPLY OPTION ONLY WHEN OPEN
        # -----------------------------

        st.divider()
        st.markdown("### ↩️ Reply")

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
                        supabase.table(
                            "manager_chat_messages"
                        ).insert({
                            "sender": role,
                            "message": reply_text.strip(),
                            "reply_to_id": selected_id,
                            "read_by_admin": role == "admin",
                            "read_by_project_manager": (
                                role == "project_manager"
                            )
                        }).execute()

                        st.success("Reply sent!")
                        st.rerun()

                    except Exception as e:
                        st.error(f"Could not send reply: {e}")

    else:
        st.info(
            "Select a message from your Inbox to read it. "
            "You can reply after opening a message."
        )
