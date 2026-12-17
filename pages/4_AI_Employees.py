import streamlit as st
from agents import seo_director, lead_generator, seo_strategist, analytics_specialist
from agents import seo_executive, technical_seo, content_writer, link_builder

st.title("🤖 AI Employee Management")
agents = [
    seo_director, lead_generator, seo_strategist, analytics_specialist,
    seo_executive, technical_seo, content_writer, link_builder
]
for agent in agents:
    with st.container(border=True):
        st.subheader(f"{agent.AGENT_ID} · {agent.NAME}")
        st.write(agent.ROLE)
st.caption("Exactly 8 AI employees. Proposal and billing are system modules, not employees.")
