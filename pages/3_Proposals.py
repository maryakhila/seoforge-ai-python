
import streamlit as st
from services.supabase_service import get_supabase_client
from services.gemini_service import generate_text

st.set_page_config(
    page_title="AI Proposal Generation",
    page_icon="📄",
    layout="wide"
)

st.title("📄 AI Proposal Generation")
st.caption("Create professional SEO proposals using Gemini AI")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection failed.")
    st.stop()

# -----------------------------
# LOAD CLIENTS
# -----------------------------

try:
    client_response = (
        supabase.table("clients")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )

    clients = client_response.data or []

except Exception as e:
    st.error(f"Could not load clients: {e}")
    st.stop()

if not clients:
    st.warning("Please add a client before generating a proposal.")
    st.stop()

client_options = {
    f"{c.get('company_name', 'Unnamed Client')} — {c.get('email', '')}": c
    for c in clients
}

# -----------------------------
# TABS
# -----------------------------

tab1, tab2 = st.tabs([
    "✨ Generate Proposal",
    "📁 Saved Proposals"
])

# -----------------------------
# GENERATE PROPOSAL
# -----------------------------

with tab1:

    st.subheader("Client and Project Details")

    with st.form("proposal_generation_form"):

        selected_client_name = st.selectbox(
            "Select Client",
            list(client_options.keys())
        )

        niche = st.text_input(
            "Business Niche",
            placeholder="Example: Dental Clinic"
        )

        website = st.text_input(
            "Website URL",
            placeholder="https://example.com"
        )

        seo_goals = st.text_area(
            "SEO Goals",
            placeholder="Example: Increase organic traffic, improve Google rankings and generate more leads."
        )

        services = st.multiselect(
            "SEO Services Required",
            [
                "SEO Audit",
                "Keyword Research",
                "On-Page SEO",
                "Technical SEO",
                "Content Strategy",
                "Content Writing",
                "Link Building",
                "Local SEO",
                "AEO / GEO Optimization",
                "Monthly SEO Reporting"
            ],
            default=[
                "SEO Audit",
                "Keyword Research",
                "On-Page SEO",
                "Technical SEO"
            ]
        )

        col1, col2 = st.columns(2)

        with col1:
            budget = st.number_input(
                "Monthly Budget (EUR)",
                min_value=0.0,
                value=500.0,
                step=50.0
            )

        with col2:
            duration = st.selectbox(
                "Project Duration",
                [
                    "3 Months",
                    "6 Months",
                    "9 Months",
                    "12 Months"
                ]
            )

        generate_button = st.form_submit_button(
            "✨ Generate with Gemini AI",
            use_container_width=True
        )

    if generate_button:

        selected_client = client_options[selected_client_name]

        if not niche.strip():
            st.warning("Please enter the business niche.")

        elif not website.strip():
            st.warning("Please enter the website URL.")

        elif not seo_goals.strip():
            st.warning("Please enter the SEO goals.")

        elif not services:
            st.warning("Please select at least one SEO service.")

        else:

            prompt = f"""
You are a professional SEO agency proposal writer.

Create a detailed and professional SEO service proposal.

CLIENT INFORMATION:
Company: {selected_client.get('company_name')}
Website: {website}
Business Niche: {niche}
SEO Goals: {seo_goals}

SELECTED SERVICES:
{', '.join(services)}

MONTHLY BUDGET:
EUR {budget}

PROJECT DURATION:
{duration}

Create the proposal using these sections:

1. Executive Summary
2. Understanding of Client Business
3. Current SEO Challenges and Opportunities
4. SEO Objectives
5. Proposed SEO Strategy
6. Detailed Scope of Work
7. Monthly Deliverables
8. Project Timeline
9. Performance KPIs
10. Reporting and Communication
11. Investment and Pricing
12. Terms and Conditions
13. Conclusion

Instructions:
- Use professional business English.
- Make the proposal specific to the client's business.
- Include realistic SEO deliverables.
- Do not promise guaranteed Google rankings.
- Clearly explain the monthly budget.
- Include a practical timeline.
- Use headings and bullet points.
- Do not invent website audit results.
- Mark any unverified findings as items requiring an audit.
"""

            with st.spinner("Gemini AI is generating your proposal..."):

                try:
                    generated = generate_text(prompt)

                    if not generated:
                        st.error("Gemini did not return a proposal.")

                    else:
                        st.session_state["generated_proposal"] = generated
                        st.session_state["proposal_client_id"] = str(
                            selected_client.get("id")
                        )
                        st.session_state["proposal_client_name"] = (
                            selected_client.get("company_name", "")
                        )
                        st.session_state["proposal_budget"] = budget

                        st.success("Proposal generated successfully!")

                except Exception as e:
                    st.error(f"Proposal generation failed: {e}")

    # -----------------------------
    # REVIEW AND SAVE
    # -----------------------------

    if st.session_state.get("generated_proposal"):

        st.divider()
        st.subheader("📝 Review and Edit Proposal")

        edited_proposal = st.text_area(
            "Proposal Content",
            value=st.session_state["generated_proposal"],
            height=500,
            key="proposal_editor"
        )

        proposal_title = st.text_input(
            "Proposal Title",
            value=f"SEO Proposal - {st.session_state.get('proposal_client_name', 'Client')}"
        )

        proposal_amount = st.number_input(
            "Proposal Amount (EUR / Month)",
            min_value=0.0,
            value=float(st.session_state.get("proposal_budget", 0.0)),
            step=50.0,
            key="proposal_amount"
        )

        if st.button(
            "💾 Save Proposal",
            use_container_width=True
        ):

            if not proposal_title.strip() or not edited_proposal.strip():
                st.warning("Please enter the proposal title and content.")

            else:

                try:
                    proposal_data = {
                        "client_id": st.session_state["proposal_client_id"],
                        "client_name": st.session_state["proposal_client_name"],
                        "title": proposal_title.strip(),
                        "amount": proposal_amount,
                        "content": edited_proposal,
                        "status": "Pending"
                    }

                    supabase.table(
                        "proposals"
                    ).insert(proposal_data).execute()

                    st.success("Proposal saved successfully!")

                    st.session_state.pop("generated_proposal", None)
                    st.session_state.pop("proposal_editor", None)

                    st.rerun()

                except Exception as e:
                    st.error(f"Could not save proposal: {e}")


# -----------------------------
# SAVED PROPOSALS
# -----------------------------

with tab2:

    st.subheader("📁 Saved Proposals")

    try:
        proposal_response = (
            supabase.table("proposals")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        proposals = proposal_response.data or []

        if not proposals:
            st.info("No proposals saved yet.")

        for proposal in proposals:

            with st.expander(
                f"{proposal.get('client_name', 'Client')} — "
                f"{proposal.get('title', 'Untitled Proposal')}"
            ):

                st.write("**Amount:** EUR", proposal.get("amount", 0))
                st.write("**Status:**", proposal.get("status", "Pending"))
                st.write("**Created:**", proposal.get("created_at", ""))

                st.markdown("---")

                st.markdown(
                    proposal.get("content", "No content available.")
                )

                st.download_button(
                    "⬇️ Download Proposal (TXT)",
                    data=proposal.get("content", ""),
                    file_name=f"proposal_{proposal.get('id', 'document')}.txt",
                    mime="text/plain",
                    key=f"download_{proposal.get('id')}"
                )

                current_status = proposal.get("status", "Pending")

                status_options = [
                    "Pending",
                    "Accepted",
                    "Rejected"
                ]

                selected_status = st.selectbox(
                    "Update Proposal Status",
                    status_options,
                    index=(
                        status_options.index(current_status)
                        if current_status in status_options
                        else 0
                    ),
                    key=f"status_{proposal.get('id')}"
                )

                if st.button(
                    "Update Status",
                    key=f"update_{proposal.get('id')}"
                ):

                    try:
                        supabase.table("proposals").update({
                            "status": selected_status
                        }).eq("id", proposal.get("id")).execute()

                        st.success("Proposal status updated!")
                        st.rerun()

                    except Exception as e:
                        st.error(f"Status update failed: {e}")

    except Exception as e:
        st.error(f"Could not load proposals: {e}")
