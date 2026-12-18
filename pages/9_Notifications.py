
import streamlit as st
from services.supabase_service import get_supabase_client

st.title("🔔 Notifications")
st.caption("Monitor important agency activities and alerts.")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection not configured.")
    st.stop()


def fetch_notifications():
    result = (
        supabase.table("notifications")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return result.data or []


def add_notification(title, message, notification_type):
    supabase.table("notifications").insert({
        "title": title,
        "message": message,
        "notification_type": notification_type,
        "is_read": False
    }).execute()


def update_notification(notification_id, is_read):
    supabase.table("notifications").update({
        "is_read": is_read
    }).eq("id", notification_id).execute()


def delete_notification(notification_id):
    supabase.table("notifications").delete().eq(
        "id", notification_id
    ).execute()


try:
    notifications = fetch_notifications()
except Exception as e:
    st.error(f"Could not load notifications: {e}")
    st.stop()


# OVERVIEW

unread = [n for n in notifications if not n.get("is_read")]
read = [n for n in notifications if n.get("is_read")]

st.subheader("Notification Overview")

c1, c2, c3 = st.columns(3)
c1.metric("Total Notifications", len(notifications))
c2.metric("Unread", len(unread))
c3.metric("Read", len(read))

st.divider()


# CREATE NOTIFICATION

st.subheader("➕ Create Notification")

with st.expander("Add New Notification"):
    with st.form("notification_form"):

        title = st.text_input("Notification Title")
        message = st.text_area("Message")

        notification_type = st.selectbox(
            "Notification Type",
            [
                "General",
                "Lead",
                "Client",
                "Proposal",
                "Task",
                "Employee",
                "Payment",
                "Project"
            ]
        )

        submitted = st.form_submit_button(
            "Create Notification",
            use_container_width=True
        )

        if submitted:
            if not title.strip():
                st.error("Please enter a notification title.")
            else:
                try:
                    add_notification(
                        title.strip(),
                        message.strip(),
                        notification_type
                    )
                    st.success("Notification created!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not create notification: {e}")


st.divider()


# FILTERS

st.subheader("📬 All Notifications")

status_filter = st.selectbox(
    "Filter by Status",
    ["All", "Unread", "Read"]
)

type_filter = st.selectbox(
    "Filter by Type",
    [
        "All Types",
        "General",
        "Lead",
        "Client",
        "Proposal",
        "Task",
        "Employee",
        "Payment",
        "Project"
    ]
)

filtered = []

for notification in notifications:

    is_read = notification.get("is_read", False)
    notification_type = notification.get(
        "notification_type", "General"
    )

    if status_filter == "Unread" and is_read:
        continue

    if status_filter == "Read" and not is_read:
        continue

    if type_filter != "All Types" and notification_type != type_filter:
        continue

    filtered.append(notification)


st.write(f"Showing {len(filtered)} notifications")


# DISPLAY NOTIFICATIONS

if not filtered:
    st.info("No notifications found.")

for notification in filtered:

    notification_id = notification["id"]
    is_read = notification.get("is_read", False)

    with st.container(border=True):

        col1, col2 = st.columns([4, 1])

        with col1:
            if is_read:
                st.write("**" + notification.get("title", "Notification") + "**")
                st.caption("Read")
            else:
                st.write("🔵 **" + notification.get("title", "Notification") + "**")
                st.caption("Unread")

            st.write(notification.get("message") or "")
            st.caption(
                f"Type: {notification.get('notification_type', 'General')} "
                f"| Date: {notification.get('created_at', '—')}"
            )

        with col2:

            if not is_read:
                if st.button(
                    "Mark as Read",
                    key=f"read_{notification_id}"
                ):
                    try:
                        update_notification(notification_id, True)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Update failed: {e}")

            else:
                if st.button(
                    "Mark Unread",
                    key=f"unread_{notification_id}"
                ):
                    try:
                        update_notification(notification_id, False)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Update failed: {e}")

            if st.button(
                "Delete",
                key=f"delete_{notification_id}"
            ):
                st.session_state["delete_notification_id"] = notification_id
                st.rerun()

        if st.session_state.get("delete_notification_id") == notification_id:
            st.warning("Are you sure you want to delete this notification?")

            yes_col, no_col = st.columns(2)

            with yes_col:
                if st.button("Yes, Delete", key=f"confirm_{notification_id}"):
                    try:
                        delete_notification(notification_id)
                        del st.session_state["delete_notification_id"]
                        st.success("Notification deleted.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Delete failed: {e}")

            with no_col:
                if st.button("Cancel", key=f"cancel_{notification_id}"):
                    del st.session_state["delete_notification_id"]
                    st.rerun()


st.divider()

if st.button("🔄 Refresh Notifications"):
    st.rerun()

st.caption("SEOForge AI | Admin Notifications")
