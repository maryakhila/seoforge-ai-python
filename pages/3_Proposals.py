
import streamlit as st
from datetime import datetime, timezone

from services.supabase_service import get_supabase_client
from services.gemini_service import generate_text

st.set_page_config(
    page_title="Proposals",
    page_icon="📄",
    layout="wide"
)

st.title("📄 Proposal Management")

supabase = get_supabase_client()

if not supabase:
    st.error("Supabase connection failed.")
    st.stop()

user = st.session_state.get("user", {})
role = user.get("role", "")
user_email = user.get("email", "")
user_name = user.get("full_name", user_email or "User")

if role not in ["admin", "project_manager"]:
    st.error("You are not authorized to access this page.")
    st.stop()


def load_proposals():
    response = (
        supabase.table("proposals")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def load_clients():
    response = (
        supabase.table("clients")
        .select("*")
        .order("company_name")
        .execute()
    )
    return response.data or []


# ==================================================
# PROJECT MANAGER
# ==================================================

if role == "project_manager":

    st.subheader("✨ Generate New Proposal")

    clients = load_clients()

    if not clients:
        st.warning("No clients available. Ask Admin to add clients.")
    else:

        client_options = {
            f"{c.get('company_name', 'Unnamed')} ({c.get('email', '')})": c
            for c in clients
        }

        with st.form("generate_proposal_form"):

            selected_name = st.selectbox(
                "Select Client",
                list(client_options.keys())
            )

            proposal_title = st.text_input(
                "Proposal Title",
                placeholder="SEO Growth Proposal"
            )

            amount = st.number_input(
                "Proposal Amount (€)",
                min_value=0.0,
                value=500.0,
                step=50.0
            )

            objective = st.text_area(
                "Client Requirements",
                placeholder="Describe the client's SEO requirements..."
            )

            generate = st.form_submit_button(
                "✨ Generate Proposal with Gemini",
                type="primary"
            )

        if generate:

            if not proposal_title.strip() or not objective.strip():
                st.warning("Please enter proposal title and requirements.")

            else:
                client = client_options[selected_name]

                prompt = f"""
You are a professional SEO agency proposal writer.

Create a detailed and professional SEO proposal.

Client: {client.get('company_name')}
Website: {client.get('website', 'Not provided')}
Proposal title: {proposal_title}
Budget: EUR {amount}
Client requirements: {objective}

Include:
1. Executive Summary
2. Client Requirements
3. SEO Audit and Strategy
4. Proposed SEO Activities
5. Deliverables
6. Project Timeline
7. Expected Outcomes
8. Investment and Pricing
9. Terms and Conditions

Use professional business language.
Do not guarantee specific Google rankings or results.
"""

                with st.spinner("Gemini is generating your proposal..."):

                    try:
                        generated = generate_text(prompt)

                        if generated:
                            st.session_state["proposal_preview"] = generated
                            st.session_state["proposal_preview_title"] = proposal_title
                            st.session_state["proposal_preview_amount"] = amount
                            st.session_state["proposal_preview_client"] = client

                            st.success("Proposal generated successfully!")

                        else:
                            st.error("Gemini returned an empty response.")

                    except Exception as e:
                        st.error(f"Gemini error: {e}")

    # ----------------------------------------------
    # GENERATED PROPOSAL PREVIEW
    # ----------------------------------------------

    if st.session_state.get("proposal_preview"):

        st.divider()
        st.subheader("📄 Generated Proposal Preview")

        client = st.session_state["proposal_preview_client"]

        st.write("**Client:**", client.get("company_name"))
        st.write("**Title:**", st.session_state["proposal_preview_title"])
        st.write("**Amount:** €", st.session_state["proposal_preview_amount"])

        edited_content = st.text_area(
            "Review and Edit Proposal",
            value=st.session_state["proposal_preview"],
            height=450,
            key="proposal_preview_editor"
        )

        st.info(
            "Review the proposal above. When you are satisfied, "
            "send it to Admin for approval."
        )

        if st.button(
            "📨 Send for Admin Review",
            type="primary",
            use_container_width=True
        ):

            proposal_data = {
                "client_id": str(client.get("id")),
                "client_name": client.get("company_name"),
                "title": st.session_state["proposal_preview_title"],
                "amount": st.session_state["proposal_preview_amount"],
                "content": edited_content,
                "status": "Pending",
                "created_by": user_email or user_name
            }

            try:
                supabase.table("proposals").insert(
                    proposal_data
                ).execute()

                for key in [
                    "proposal_preview",
                    "proposal_preview_title",
                    "proposal_preview_amount",
                    "proposal_preview_client",
                    "proposal_preview_editor"
                ]:
                    st.session_state.pop(key, None)

                st.success("Proposal sent to Admin for review!")
                st.rerun()

            except Exception as e:
                st.error(f"Could not submit proposal: {e}")

    # ----------------------------------------------
    # PROJECT MANAGER PROPOSAL STATUS
    # ----------------------------------------------

    st.divider()
    st.subheader("📋 My Submitted Proposals")

    try:
        proposals = load_proposals()

        my_proposals = [
            p for p in proposals
            if p.get("created_by") == (user_email or user_name)
        ]

        if not my_proposals:
            st.info("No submitted proposals yet.")

        for p in my_proposals:

            with st.expander(
                f"{p.get('title')} — {p.get('status')}"
            ):

                st.write("**Client:**", p.get("client_name"))
                st.write("**Amount:** €", p.get("amount"))
                st.write("**Status:**", p.get("status"))

                st.markdown(p.get("content") or "")

                if p.get("review_notes"):
                    st.info(
                        f"Admin Feedback: {p.get('review_notes')}"
                    )

                if p.get("reviewed_at"):
                    st.caption(
                        f"Reviewed at: {p.get('reviewed_at')}"
                    )

    except Exception as e:
        st.error(f"Could not load proposals: {e}")


# ==================================================
# ADMIN
# ==================================================

elif role == "admin":

    st.subheader("📥 Proposals Received for Approval")

    try:
        proposals = load_proposals()

        pending = [p for p in proposals if p.get("status") == "Pending"]
        approved = [p for p in proposals if p.get("status") == "Approved"]
        rejected = [p for p in proposals if p.get("status") == "Rejected"]

        col1, col2, col3 = st.columns(3)

        col1.metric("Pending Review", len(pending))
        col2.metric("Approved", len(approved))
        col3.metric("Rejected", len(rejected))

        st.divider()

        if not proposals:
            st.info("No proposals received yet.")

        for p in proposals:

            with st.expander(
                f"{p.get('title')} | {p.get('client_name')} | {p.get('status')}"
            ):

                st.write("**Client:**", p.get("client_name"))
                st.write("**Amount:** €", p.get("amount"))
                st.write("**Submitted By:**", p.get("created_by"))
                st.write("**Submitted At:**", p.get("created_at"))

                st.markdown("### Proposal Content")
                st.markdown(p.get("content") or "")

                st.divider()

                if p.get("status") == "Pending":

                    st.subheader("Admin Review")

                    review_notes = st.text_area(
                        "Review Notes / Feedback",
                        key=f"review_notes_{p['id']}"
                    )

                    col_a, col_b = st.columns(2)

                    if col_a.button(
                        "✅ Approve Proposal",
                        key=f"approve_{p['id']}",
                        type="primary"
                    ):

                        try:
                            supabase.table("proposals").update({
                                "status": "Approved",
                                "review_notes": review_notes,
                                "reviewed_by": user_email or user_name,
                                "reviewed_at": datetime.now(
                                    timezone.utc
                                ).isoformat()
                            }).eq("id", p["id"]).execute()

                            st.success("Proposal approved!")
                            st.rerun()

                        except Exception as e:
                            st.error(f"Approval failed: {e}")

                    if col_b.button(
                        "❌ Reject Proposal",
                        key=f"reject_{p['id']}"
                    ):

                        if not review_notes.strip():
                            st.warning(
                                "Please provide feedback before rejecting."
                            )

                        else:
                            try:
                                supabase.table("proposals").update({
                                    "status": "Rejected",
                                    "review_notes": review_notes,
                                    "reviewed_by": user_email or user_name,
                                    "reviewed_at": datetime.now(
                                        timezone.utc
                                    ).isoformat()
                                }).eq("id", p["id"]).execute()

                                st.success("Proposal rejected.")
                                st.rerun()

                            except Exception as e:
                                st.error(f"Rejection failed: {e}")

                else:

                    st.write("**Final Status:**", p.get("status"))
                    st.write(
                        "**Admin Feedback:**",
                        p.get("review_notes") or "No feedback provided."
                    )
                    st.write(
                        "**Reviewed By:**",
                        p.get("reviewed_by") or "Not available"
                    )

    except Exception as e:
        st.error(f"Could not load proposals: {e}")
