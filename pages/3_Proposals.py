import streamlit as st
st.title("📄 Proposal Generator")
st.caption("Draft proposals for admin review before sending.")
client = st.text_input("Client name")
goal = st.text_area("SEO goals and requirements")
if st.button("Generate proposal draft", type="primary"):
    if not client or not goal:
        st.error("Enter a client name and project goals.")
    else:
        st.session_state["proposal_draft"] = (
            f"# SEO Proposal for {client}\n\n"
            f"## Goals\n{goal}\n\n"
            "## Proposed scope\n- SEO audit\n- Keyword research\n- On-page recommendations\n- Technical SEO review\n- Monthly performance reporting\n\n"
            "Draft only — review scope, pricing, timeline and terms before sending."
        )
if "proposal_draft" in st.session_state:
    st.text_area("Editable proposal draft", st.session_state["proposal_draft"], height=300)
    st.warning("PDF export, Gmail sending and client approval tracking still need implementation.")
