
import streamlit as st

from services.gmail_service import (
    create_auth_url,
    complete_auth,
    integration_status,
    send_email
)

st.set_page_config(
    page_title="Gmail Integration",
    page_icon="📧",
    layout="wide"
)

st.title("📧 Gmail Integration")
st.caption("Connect your Gmail account with SEOForge AI")

st.divider()

# Connection status
st.subheader("Connection Status")
status = integration_status()
st.info(status)

# OAuth callback
params = st.query_params

if "code" in params and "state" in params:
    try:
        token = complete_auth(
            params["code"],
            params["state"]
        )

        st.success("Gmail authorization successful!")

        st.warning(
            "Copy this refresh token into Streamlit Secrets."
        )

        st.code(token)

        st.query_params.clear()

    except Exception as e:
        st.error(f"Google authentication failed: {e}")

st.divider()

# Connect Gmail
st.subheader("Connect Your Gmail")

if st.button("🔗 Connect Gmail", type="primary"):
    try:
        auth_url = create_auth_url()

        st.link_button(
            "Continue with Google",
            auth_url
        )

    except Exception as e:
        st.error(f"Connection error: {e}")

st.divider()

# Test email
st.subheader("Send Test Email")

st.warning(
    "Emails are sent only after you explicitly submit this form."
)

with st.form("test_email_form"):
    recipient = st.text_input("Recipient Email")
    subject = st.text_input(
        "Subject",
        value="SEOForge AI Test Email"
    )
    body = st.text_area(
        "Message",
        value="Hello! This is a test email from SEOForge AI."
    )

    confirm = st.checkbox(
        "I approve sending this email."
    )

    submit = st.form_submit_button("Send Test Email")

    if submit:
        if not confirm:
            st.error("Please confirm before sending.")
        elif not recipient or not subject or not body:
            st.error("Please complete all fields.")
        else:
            try:
                result = send_email(
                    recipient,
                    subject,
                    body
                )

                st.success("Test email sent successfully!")

            except Exception as e:
                st.error(f"Email sending failed: {e}")
