
import streamlit as st
from datetime import datetime, timezone
from services.supabase_service import get_supabase_client
from services.gemini_service import generate_text

st.set_page_config(page_title="Proposals", page_icon="📄", layout="wide")

st.title("📄 Proposal Management")

supabase = get_supabase_client()

if not supabase:
    st.error("Supabase connection failed. Please check your settings.")
    st.stop()

# Logged-in user
user = st.session_state.get("user", {})
role = user.get("role", "")
user_email = user.get("email", "")
user_name = user.get("full_name", user_email)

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


# --------------------------------------------------
# PROJECT MANAGER: CREATE AND SUBMIT PROPOSALS
# --------------------------------------------------

if role == "project_manager":

    st.subheader("Create New Proposal")

    clients = load_clients()

    if not clients:
        st.warning("No clients found. Ask Admin to add clients first.")
    else:

        client_options = {
            f"{c.get('company_name', 'Unnamed Client')} ({c.get('email', '')})": c
            for c in clients
        }

        selected_client_name = st.selectbox(
            "Select Client",
            list(client_options.keys())
        )

        selected_client = client_options[selected_client_name]

        with st.form("proposal_form"):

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
                "Client Requirements / Objectives",
                placeholder="Describe the client's SEO requirements..."
            )

            generate_button = st.form_submit_button(
                "✨ Generate Proposal with Gemini"
            )

        if generate_button:

            if not proposal_title.strip() or not objective.strip():
                st.warning("Please enter proposal title and objectives.")
            else:

                prompt = f"""
You are an expert SEO agency proposal writer.

Create a professional SEO service proposal.

Client: {selected_client.get('company_name')}
Website: {selected_client.get('website', 'Not provided')}
Proposal title: {proposal_title}
Budget: EUR {amount}
Client objectives: {objective}

Include:
1. Executive Summary
2. Client Requirements
3. SEO Strategy
4. Proposed Activities
5. Deliverables
6. Timeline
7. Expected Outcomes
8. Investment and Pricing
9. Terms and Conditions

Write a clear, professional proposal.
Do not invent guaranteed SEO rankings or results.
"""

                with st.spinner("Gemini is generating the proposal..."):
                    try:
                        generated_content = generate_text(prompt)

                        if generated_content:
                            st.session_state["generated_proposal"] = generated_content
                            st.session_state["proposal_title"] = proposal_title
                            st.session_state["proposal_amount"] = amount
                            st.session_state["proposal_client"] = selected_client
                        else:
                            st.error("Gemini returned an empty response.")

                    except Exception as e:
                        st.error(f"Proposal generation failed: {e}")

        # Show generated proposal for editing and submission
        if st.session_state.get("generated_proposal"):

            st.divider()
            st.subheader("Review Generated Proposal")

            edited_content = st.text_area(
                "Edit Proposal Content",
                value=st.session_state["generated_proposal"],
                height=450,
                key="edited_proposal_content"
            )

            if st.button("📨 Submit Proposal to Admin", type="primary"):

                client = st.session_state["proposal_client"]

                proposal_data = {
                    "client_id": str(client.get("id")),
                    "client_name": client.get("company_name"),
                    "title": st.session_state["proposal_title"],
                    "amount": st.session_state["proposal_amount"],
                    "content": edited_content,
                    "status": "Pending",
                    "created_by": user_email or user_name
                }

                try:
                    supabase.table("proposals").insert(
                        proposal_data
                    ).execute()

                    st.session_state.pop("generated_proposal", None)
                    st.session_state.pop("edited_proposal_content", None)
                    st.session_state.pop("proposal_client", None)

                    st.success("Proposal submitted to Admin for approval!")
                    st.rerun()

                except Exception as e:
                    st.error(f"Could not submit proposal: {e}")

    # PM can view submitted proposals and admin feedback
    st.divider()
    st.subheader("My Submitted Proposals")

    try:
        proposals = load_proposals()

        my_proposals = [
            p for p in proposals
            if p.get("created_by") == (user_email or user_name)
        ]

        if not my_proposals:
            st.info("You have not submitted any proposals yet.")

        for proposal in my_proposals:

            with st.expander(
                f"{proposal.get('title')} — {proposal.get('status')}"
            ):

                st.write("**Client:**", proposal.get("client_name"))
                st.write("**Amount:** €", proposal.get("amount"))
                st.write("**Status:**", proposal.get("status"))

                st.markdown(proposal.get("content") or "")

                if proposal.get("review_notes"):
                    st.info(
                        "Admin Feedback: " + proposal["review_notes"]
                    )

                if proposal.get("reviewed_at"):
                    st.caption(
                        f"Reviewed at: {proposal['reviewed_at']}"
                    )

    except Exception as e:
        st.error(f"Could not load proposals: {e}")


# --------------------------------------------------
# ADMIN: REVIEW, APPROVE OR REJECT
# --------------------------------------------------

elif role == "admin":

    st.subheader("Proposal Approval Centre")

    try:
        proposals = load_proposals()

        pending = [
            p for p in proposals
            if p.get("status") == "Pending"
        ]

        approved = [
            p for p in proposals
            if p.get("status") == "Approved"
        ]

        rejected = [
            p for p in proposals
            if p.get("status") == "Rejected"
        ]

        col1, col2, col3 = st.columns(3)

        col1.metric("Pending", len(pending))
        col2.metric("Approved", len(approved))
        col3.metric("Rejected", len(rejected))

        st.divider()

        if not proposals:
            st.info("No proposals submitted yet.")

        for proposal in proposals:

            status = proposal.get("status", "Pending")

            with st.expander(
                f"{proposal.get('title')} | "
                f"{proposal.get('client_name')} | {status}"
            ):

                st.write("**Client:**", proposal.get("client_name"))
                st.write("**Amount:** €", proposal.get("amount"))
                st.write("**Created By:**", proposal.get("created_by"))
                st.write("**Submitted:**", proposal.get("created_at"))

                st.markdown("### Proposal Content")
                st.markdown(proposal.get("content") or "")

                st.divider()

                if status == "Pending":

                    st.markdown("### Admin Review")

                    review_notes = st.text_area(
                        "Feedback / Review Notes",
                        key=f"review_{proposal['id']}"
                    )

                    col_a, col_b = st.columns(2)

                    if col_a.button(
                        "✅ Approve",
                        key=f"approve_{proposal['id']}",
                        type="primary"
                    ):

                        try:
                            supabase.table("proposals").update({
                                "status": "Approved",
                                "review_notes": review_notes,
                                "reviewed_by": user_email or user_name,
                                "reviewed_at": datetime.now(timezone.utc).isoformat()
                            }).eq("id", proposal["id"]).execute()

                            st.success("Proposal approved!")
                            st.rerun()

                        except Exception as e:
                            st.error(f"Approval failed: {e}")

                    if col_b.button(
                        "❌ Reject",
                        key=f"reject_{proposal['id']}"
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
                                   "reviewed_at": datetime.now(timezone.utc).isoformat()
                                }).eq("id", proposal["id"]).execute()

                                st.success("Proposal rejected.")
                                st.rerun()

                            except Exception as e:
                                st.error(f"Rejection failed: {e}")

                else:

                    st.write("**Review Status:**", status)
                    st.write(
                        "**Admin Feedback:**",
                        proposal.get("review_notes") or "No feedback"
                    )
                    st.write(
                        "**Reviewed By:**",
                        proposal.get("reviewed_by") or "Not available"
                    )

    except Exception as e:
        st.error(f"Could not load proposals: {e}")
