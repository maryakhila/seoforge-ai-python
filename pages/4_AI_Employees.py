
import streamlit as st

from agents import (
    seo_director,
    lead_generator,
    seo_strategist,
    analytics_specialist,
    seo_executive,
    technical_seo,
    content_writer,
    link_builder,
)

from services.gemini_service import generate_text, is_gemini_configured

st.title("🤖 AI Employee Management")

agents = [
    seo_director,
    lead_generator,
    seo_strategist,
    analytics_specialist,
    seo_executive,
    technical_seo,
    content_writer,
    link_builder,
]

agent_options = {
    f"{a.AGENT_ID} - {a.NAME}": a for a in agents
}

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
    placeholder="Example: Create an SEO audit checklist for a website."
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
- Give practical and professional SEO recommendations.
- Do not invent website data, analytics or metrics.
- Clearly mention assumptions and missing information.
- Format your answer with headings and bullet points.
"""

        try:
            with st.spinner("AI employee is working..."):
                result = generate_text(prompt)

            st.success("Task completed!")
            st.subheader("📄 AI Employee Deliverable")
            st.markdown(result)

        except Exception as e:
            st.error(f"Gemini API error: {e}")

st.caption("Exactly 8 AI employees.")
