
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

from services.gemini_service import generate_text, is_gemini_configured

st.title("🤖 AI Employee Management")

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

agent_options = {
    f"{a.AGENT_ID} - {a.NAME}": a for a in agents
}

st.success(f"Total AI Employees: {len(agents)}")

selected_name = st.selectbox(
    "Choose an AI Employee",
    list(agent_options.keys())
)

selected = agent_options[selected_name]

st.divider()
st.header(f"👤 {selected.NAME}")
st.write(f"**Employee ID:** {selected.AGENT_ID}")
st.write(f"**Role:** {selected.ROLE}")

if is_gemini_configured():
    st.success("Gemini API configured")
else:
    st.error("Gemini API key not found. Check Streamlit Secrets.")

task = st.text_area(
    "Assign a task",
    placeholder="Enter the task for this AI employee..."
)

if st.button("🚀 Run AI Task", type="primary"):
    if not task.strip():
        st.warning("Please enter a task.")
    elif not is_gemini_configured():
        st.error("Please configure your Gemini API key.")
    else:
        prompt = f"""
You are an AI employee in SEOForge AI.

Employee ID: {selected.AGENT_ID}
Employee Name: {selected.NAME}
Role: {selected.ROLE}

Your assigned task:
{task}

Instructions:
- Perform the task according to your assigned role.
- Give practical and professional recommendations.
- Never invent website data, analytics or SEO metrics.
- Clearly identify assumptions and missing information.
- Follow human approval requirements for high-risk actions.
- Do not claim an action was completed unless it was actually performed.
- Format your answer with headings and bullet points.
"""

        try:
            with st.spinner(f"{selected.NAME} is working..."):
                result = generate_text(prompt)

            st.success("AI task response generated!")
            st.subheader("📄 Employee Deliverable")
            st.markdown(result)

        except Exception as e:
            st.error(f"Gemini API error: {e}")

st.caption("SEOForge AI | 8 AI Employees")
