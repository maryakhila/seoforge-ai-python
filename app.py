import streamlit as st
from services.gemini_service import is_gemini_configured

st.set_page_config(page_title="SEOForge AI", page_icon="🚀", layout="wide")

st.title("🚀 SEOForge AI")
st.caption("Autonomous Multi-Agent SEO Agency Management System")

st.sidebar.success("Python + Streamlit edition")
st.sidebar.info("Use the pages in the sidebar to manage the agency.")

st.subheader("Agency Overview")
cols = st.columns(4)
for col, label, value in zip(
    cols,
    ["AI Employees", "Active Leads", "Active Projects", "Pending Tasks"],
    ["8", "—", "—", "—"],
):
    col.metric(label, value)

st.warning(
    "Live metrics will appear after connecting real data sources. "
    "No demo numbers are presented as real business data."
)

st.subheader("System status")
st.write("Python dashboard: ready")
st.write("Gemini API:", "Configured" if is_gemini_configured() else "Not configured")
st.write("Supabase: configure credentials in `.env` to enable database storage.")
st.write("Apify, Gmail, Stripe, GA4 and Search Console integrations require setup.")

st.subheader("Workflow")
st.markdown(
    "1. Find leads → 2. Review and prepare proposal → 3. Client approval → "
    "4. Create project → 5. Assign tasks to AI employees → "
    "6. Human review → 7. Deliver reports → 8. Update billing."
)
