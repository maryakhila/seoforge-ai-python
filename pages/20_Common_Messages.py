
import streamlit as st
from datetime import datetime, timezone

from services.supabase_service import get_supabase_client


# ==================================================
# PAGE HEADER
# ==================================================

st.title("💬 SEOForge AI Messages")
st.caption("Send messages to Admin, Project Manager and AI Employees.")


# ==================================================
# CURRENT USER
# ==================================================

user = st.session_state.get("user")

if not isinstance(user, dict) or not user.get("id"):
    st.error("Please login first.")
    st.stop()

current_user_id = str(user["id"])
current_user_name = user.get("full_name") or user.get("email") or "User"

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection unavailable.")
    st.stop()


if "selected_message_conversation" not in st.session_state:
    st.session_state.selected_message_conversation = None

if "selected_message_tab" not in st.session_state:
    st.session_state.selected_message_tab = None


# ==================================================
# LOAD USER PROFILES
# ==================================================

try:
    profile_response = (
        supabase.table("user_profiles")
        .select("id, full_name, role, agent_id")
        .execute()
    )
    profiles = profile_response.data or []

except Exception as e:
    st.error(f"Could not load users: {e}")
    st.stop()


profile_map = {
    str(profile["id"]): profile
    for profile in profiles
    if profile.get("id")
}


def get_user_label(profile):
    name = profile.get("full_name") or "Unnamed User"
    role = profile.get("role") or "user"
    agent_id = profile.get("agent_id")

    if agent_id:
        return f"{name} ({agent_id})"

    return f"{name} ({role.replace('_', ' ').title()})"


recipient_profiles = [
    profile for profile in profiles
    if str(profile.get("id")) != current_user_id
]

recipient_options = {
    str(profile["id"]): get_user_label(profile)
    for profile in recipient_profiles
    if profile.get("id")
}


# ==================================================
# NEW MESSAGE
# ==================================================

with st.expander("✉️ Compose New Message", expanded=False):

    if not recipient_options:
        st.info("No other registered users found.")

    else:
        with st.form("new_message_form"):

            selected_recipient = st.selectbox(
                "Select Recipient",
                options=list(recipient_options.keys()),
                format_func=lambda value: recipient_options[value]
            )

            first_message = st.text_area(
                "Your Message",
                placeholder="Type your message here...",
                height=100
            )

            send_new_message = st.form_submit_button(
                "➤ Send Message",
                type="primary",
                use_container_width=True
            )

        if send_new_message:

            if not first_message.strip():
                st.warning("Please enter a message.")

            else:
                try:
                    conversation_result = (
                        supabase.table("conversations")
                        .insert({
                            "conversation_name": recipient_options[selected_recipient],
                            "conversation_type": "direct",
                            "created_by": current_user_id
                        })
                        .execute()
                    )

                    conversation_data = conversation_result.data or []

                    if not conversation_data:
                        st.error("Could not create conversation.")
                        st.stop()

                    conversation_id = str(conversation_data[0]["id"])

                    supabase.table("conversation_participants").insert([
                        {
                            "conversation_id": conversation_id,
                            "user_id": current_user_id
                        },
                        {
                            "conversation_id": conversation_id,
                            "user_id": selected_recipient
                        }
                    ]).execute()

                    supabase.table("messages").insert({
                        "conversation_id": conversation_id,
                        "sender_id": current_user_id,
                        "message": first_message.strip()
                    }).execute()

                    supabase.table("conversations").update({
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }).eq("id", conversation_id).execute()

                    st.session_state.selected_message_conversation = conversation_id
                    st.session_state.selected_message_tab = "sent"

                    st.success("Message sent successfully!")
                    st.rerun()

                except Exception as e:
                    st.error(f"Could not send message: {e}")


st.divider()


# ==================================================
# LOAD CURRENT USER CONVERSATIONS
# ==================================================

st.subheader("📨 Your Conversations")

try:
    participant_response = (
        supabase.table("conversation_participants")
        .select("conversation_id")
        .eq("user_id", current_user_id)
        .execute()
    )

    participant_rows = participant_response.data or []

    conversation_ids = [
        str(row["conversation_id"])
        for row in participant_rows
        if row.get("conversation_id")
    ]

    if not conversation_ids:
        st.info("No messages yet. Use Compose New Message to start a conversation.")
        st.stop()

    conversation_response = (
        supabase.table("conversations")
        .select("*")
        .in_("id", conversation_ids)
        .order("updated_at", desc=True)
        .execute()
    )

    conversations = conversation_response.data or []

    message_response = (
        supabase.table("messages")
        .select("*")
        .in_("conversation_id", conversation_ids)
        .order("created_at", desc=False)
        .execute()
    )

    all_messages = message_response.data or []

    all_participants_response = (
        supabase.table("conversation_participants")
        .select("conversation_id, user_id")
        .in_("conversation_id", conversation_ids)
        .execute()
    )

    all_participants = all_participants_response.data or []

except Exception as e:
    st.error(f"Could not load conversations: {e}")
    st.stop()


# ==================================================
# GROUP MESSAGES AND PARTICIPANTS
# ==================================================

messages_by_conversation = {}
participants_by_conversation = {}

for message in all_messages:
    cid = str(message.get("conversation_id"))
    messages_by_conversation.setdefault(cid, []).append(message)

for participant in all_participants:
    cid = str(participant.get("conversation_id"))
    participants_by_conversation.setdefault(cid, []).append(participant)


def get_last_message(conversation):
    cid = str(conversation["id"])
    messages = messages_by_conversation.get(cid, [])
    return messages[-1] if messages else None


def get_conversation_title(conversation):
    cid = str(conversation["id"])
    other_names = []

    for participant in participants_by_conversation.get(cid, []):
        uid = str(participant.get("user_id"))

        if uid == current_user_id:
            continue

        profile = profile_map.get(uid)

        if profile:
            other_names.append(get_user_label(profile))
        else:
            other_names.append("Unknown User")

    if other_names:
        return ", ".join(other_names)

    return conversation.get("conversation_name") or "Conversation"


# ==================================================
# INBOX / SENT / ALL
# ==================================================

inbox_conversations = []
sent_conversations = []

for conversation in conversations:
    last_message = get_last_message(conversation)

    if not last_message:
        continue

    sender_id = str(last_message.get("sender_id"))

    if sender_id == current_user_id:
        sent_conversations.append(conversation)
    else:
        inbox_conversations.append(conversation)


# ==================================================
# OPEN CONVERSATION
# ==================================================

def render_conversation_detail(conversation_id, tab_key):

    selected_conversation = next(
        (
            item for item in conversations
            if str(item["id"]) == str(conversation_id)
        ),
        None
    )

    if not selected_conversation:
        st.warning("Conversation not found.")
        return

    title = get_conversation_title(selected_conversation)

    st.divider()

    if st.button(
        "← Back to conversations",
        key=f"back_{tab_key}_{conversation_id}"
    ):
        st.session_state.selected_message_conversation = None
        st.session_state.selected_message_tab = None
        st.rerun()

    st.subheader(f"💬 {title}")

    selected_messages = messages_by_conversation.get(
        str(conversation_id), []
    )

    try:
        supabase.table("conversation_participants").update({
            "last_read_at": datetime.now(timezone.utc).isoformat()
        }).eq(
            "conversation_id", str(conversation_id)
        ).eq(
            "user_id", current_user_id
        ).execute()

    except Exception as e:
        st.warning(f"Could not update read status: {e}")

    for message in selected_messages:

        sender_id = str(message.get("sender_id"))

        if sender_id == current_user_id:
            sender_name = "You"
        else:
            sender_profile = profile_map.get(sender_id, {})
            sender_name = (
                sender_profile.get("full_name")
                or sender_profile.get("agent_id")
                or "Unknown User"
            )

        timestamp = message.get("created_at", "")

        with st.chat_message(
            "user" if sender_id == current_user_id else "assistant"
        ):
            st.markdown(f"**{sender_name}**")
            st.write(str(message.get("message") or ""))

            if timestamp:
                st.caption(timestamp)

    st.divider()

    with st.form(
        f"reply_form_{tab_key}_{conversation_id}",
        clear_on_submit=True
    ):
        reply_text = st.text_area(
            "Write your reply",
            placeholder="Type your reply here..."
        )

        send_reply = st.form_submit_button(
            "➤ Send Reply",
            type="primary",
            use_container_width=True
        )

    if send_reply:

        if not reply_text.strip():
            st.warning("Please enter a reply.")

        else:
            try:
                supabase.table("messages").insert({
                    "conversation_id": str(conversation_id),
                    "sender_id": current_user_id,
                    "message": reply_text.strip()
                }).execute()

                supabase.table("conversations").update({
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }).eq(
                    "id", str(conversation_id)
                ).execute()

                st.success("Reply sent!")
                st.rerun()

            except Exception as e:
                st.error(f"Could not send reply: {e}")


# ==================================================
# RENDER CONVERSATION LIST
# ==================================================

def render_conversation_list(conversation_list, tab_key):

    selected_id = st.session_state.selected_message_conversation
    selected_tab = st.session_state.selected_message_tab

    if selected_id and selected_tab == tab_key:

        matching_conversation = next(
            (
                item for item in conversation_list
                if str(item["id"]) == str(selected_id)
            ),
            None
        )

        if matching_conversation:
            render_conversation_detail(selected_id, tab_key)
            return

    if not conversation_list:
        st.info("No conversations here yet.")
        return

    for conversation in conversation_list:

        cid = str(conversation["id"])
        title = get_conversation_title(conversation)
        last_message = get_last_message(conversation)

        preview = (
            str(last_message.get("message") or "")
            if last_message else "No messages yet"
        )

        if len(preview) > 65:
            preview = preview[:65] + "..."

        message_count = len(messages_by_conversation.get(cid, []))

        with st.container(border=True):

            col1, col2 = st.columns([5, 1])

            with col1:
                st.markdown(f"**{title}**")
                st.caption(preview)
                st.caption(f"{message_count} message(s)")

            with col2:
                if st.button(
                    "Open",
                    key=f"open_{tab_key}_{cid}",
                    use_container_width=True
                ):
                    st.session_state.selected_message_conversation = cid
                    st.session_state.selected_message_tab = tab_key
                    st.rerun()


# ==================================================
# DISPLAY TABS
# ==================================================

inbox_tab, sent_tab, all_tab = st.tabs([
    "📥 Inbox",
    "📤 Sent",
    "💬 All Chats"
])

with inbox_tab:
    render_conversation_list(inbox_conversations, "inbox")

with sent_tab:
    render_conversation_list(sent_conversations, "sent")

with all_tab:
    render_conversation_list(conversations, "all")


# ==================================================
# FOOTER
# ==================================================

st.caption(
    "Messages are displayed for conversations associated with your account. "
    "Configure server-side participant authorization and RLS policies "
    "before using this system for private messaging."
)
