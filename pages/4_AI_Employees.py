
import streamlit as st

from agents import (
    seo_director,
    lead_generator,
    agency_web_developer,
    seo_strategist,
    technical_seo,
    content_writer,
    link_builder,
    aeo_local_seo,
)

st.title("🤖 AI Employee Management")
st.caption("SEOForge AI – Employee Directory")

agents = [
    lead_generator,
    seo_director,
    agency_web_developer,
    seo_strategist,
    technical_seo,
    content_writer,
    link_builder,
    aeo_local_seo,
]

agents = sorted(agents, key=lambda a: a.AGENT_ID)

st.success(f"Total AI Employees: {len(agents)}")

st.divider()

for agent in agents:
    with st.container(border=True):
        st.subheader(f"👤 {agent.NAME}")

        st.write(f"**Employee ID:** {agent.AGENT_ID}")

        st.write("**Role & Responsibilities:**")
        st.write(agent.ROLE)

st.divider()
st.caption("SEOForge AI | 8 AI Employees")
