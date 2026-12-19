
import streamlit as st
from datetime import datetime, timezone

from services.supabase_service import get_supabase_client


# ==================================================
# PAGE HEADER
# ==================================================

st.title("💬 SEOForge AI Messages")
st.caption(
    "Send messages to Admin, Project Manager and AI Employees."
)


# ==================================================
# CURRENT USER
# ==================================================

user = st.session_state.get("user")

if not isinstance(user, dict) or not user.get("id"):
    st.error("Please login first.")
    st.stop()

current_user_id = str(user["id"])
current_user_name = (
    user.get("full_name")
    or user.get("email")
    or "User"
)

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection unavailable.")
    st.stop()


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
    profile
    for profile in profiles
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

st.subheader("✉️ New Message")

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
            height=120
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

                # Create conversation
                conversation_result = (
                    supabase.table("conversations")
                    .insert({
                        "conversation_name": recipient_options[
                            selected_recipient
                        ],
                        "conversation_type": "direct",
                        "created_by": current_user_id
                    })
                    .execute()
                )

                conversation_data = conversation_result.data or []

                if not conversation_data:
                    st.error("Could not create conversation.")
                    st.stop()

                conversation_id = conversation_data[0]["id"]

                # Add both participants
                supabase.table(
                    "conversation_participants"
                ).insert([
                    {
                        "conversation_id": conversation_id,
                        "user_id": current_user_id
                    },
                    {
                        "conversation_id": conversation_id,
                        "user_id": selected_recipient
                    }
                ]).execute()

                # Save first message
                supabase.table("messages").insert({
                    "conversation_id": conversation_id,
                    "sender_id": current_user_id,
                    "message": first_message.strip()
                }).execute()

                # Update conversation timestamp
                supabase.table("conversations").update({
                    "updated_at": datetime.now(
                        timezone.utc
                    ).isoformat()
                }).eq(
                    "id", conversation_id
                ).execute()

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
        .select("conversation_id, last_read_at")
        .eq("user_id", current_user_id)
        .execute()
    )

    participant_rows = participant_response.data or []

    conversation_ids = [
        str(row["conversation_id"])
        for row in participant_rows
        if row.get("conversation_id")
    ]

    read_map = {
        str(row["conversation_id"]): row.get("last_read_at")
        for row in participant_rows
    }

    if not conversation_ids:

        st.info(
            "No messages yet. Use New Message to start a conversation."
        )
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

except Exception as e:

    st.error(f"Could not load conversations: {e}")
    st.stop()


# ==================================================
# GROUP MESSAGES
# ==================================================

messages_by_conversation = {}

for message in all_messages:

    cid = str(message.get("conversation_id"))

    messages_by_conversation.setdefault(
        cid, []
    ).append(message)


def get_last_message(conversation):

    cid = str(conversation["id"])

    messages = messages_by_conversation.get(cid, [])

    if not messages:
        return None

    return messages[-1]


def get_conversation_title(conversation):

    cid = str(conversation["id"])

    participants = (
        supabase.table("conversation_participants")
        .select("user_id")
        .eq("conversation_id", cid)
        .execute()
        .data or []
    )

    other_names = []

    for participant in participants:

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


inbox_tab, sent_tab, all_tab = st.tabs([
    "📥 Inbox",
    "📤 Sent",
    "💬 All Chats"
])


# ==================================================
# RENDER CONVERSATION LIST
# ==================================================

def render_conversation_list(conversation_list, widget_key):

    if not conversation_list:

        st.info("No conversations here yet.")
        return

    conversation_labels = {}

    for conversation in conversation_list:

        cid = str(conversation["id"])

        last_message = get_last_message(conversation)

        title = get_conversation_title(conversation)

        preview = ""

        if last_message:
            preview = str(
                last_message.get("message") or ""
            )[:45]

        conversation_labels[cid] = f"{title} — {preview}"

    selected_id = st.selectbox(
        "Select conversation",
        options=list(conversation_labels.keys()),
        format_func=lambda value: conversation_labels[value],
        key=f"{widget_key}_conversation_select"
    )

    selected_conversation = next(
        (
            item for item in conversation_list
            if str(item["id"]) == selected_id
        ),
        None
    )

    if not selected_conversation:
        return

    st.divider()

    st.markdown(
        f"### {get_conversation_title(selected_conversation)}"
    )

    selected_messages = messages_by_conversation.get(
        selected_id,
        []
    )

    # Mark conversation as read
    try:

        supabase.table("conversation_participants").update({
            "last_read_at": datetime.now(
                timezone.utc
            ).isoformat()
        }).eq(
            "conversation_id", selected_id
        ).eq(
            "user_id", current_user_id
        ).execute()

    except Exception as e:

        st.warning(f"Could not update read status: {e}")

    # Display messages
    for message in selected_messages:

        sender_id = str(message.get("sender_id"))

        if sender_id == current_user_id:

            sender_name = "You"

        else:

            sender_profile = profile_map.get(
                sender_id, {}
            )

            sender_name = (
                sender_profile.get("full_name")
                or sender_profile.get("agent_id")
                or "Unknown User"
            )

        timestamp = message.get("created_at", "")

        st.markdown(f"**{sender_name}**")

        st.markdown(
            str(message.get("message") or "")
        )

        if timestamp:
            st.caption(timestamp)

        st.divider()

    # --------------------------------------------------
    # REPLY FORM
    # Unique keys for every tab and conversation
    # --------------------------------------------------

    reply_form_key = (
        f"reply_form_{widget_key}_{selected_id}"
    )

    reply_text_key = (
        f"reply_text_{widget_key}_{selected_id}"
    )

    with st.form(
        reply_form_key,
        clear_on_submit=True
    ):

        reply_text = st.text_area(
            "Reply",
            placeholder="Write your reply...",
            key=reply_text_key
        )

        send_reply = st.form_submit_button(
            "➤ Send Reply",
            type="primary"
        )

    if send_reply:

        if not reply_text.strip():

            st.warning("Please enter a reply.")

        else:

            try:

                supabase.table("messages").insert({
                    "conversation_id": selected_id,
                    "sender_id": current_user_id,
                    "message": reply_text.strip()
                }).execute()

                supabase.table("conversations").update({
                    "updated_at": datetime.now(
                        timezone.utc
                    ).isoformat()
                }).eq(
                    "id", selected_id
                ).execute()

                st.success("Reply sent!")
                st.rerun()

            except Exception as e:

                st.error(f"Could not send reply: {e}")


# ==================================================
# DISPLAY TABS
# ==================================================

with inbox_tab:

    render_conversation_list(
        inbox_conversations,
        "inbox"
    )


with sent_tab:

    render_conversation_list(
        sent_conversations,
        "sent"
    )


with all_tab:

    render_conversation_list(
        conversations,
        "all"
    )


# ==================================================
# FOOTER
# ==================================================

st.caption(
    "Messages are displayed for conversations associated "
    "with your account. Server-side participant authorization "
    "and RLS policies must also be configured for private messaging."
)
