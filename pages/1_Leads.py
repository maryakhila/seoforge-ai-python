import streamlit as st
st.title("🎯 Lead Generation")
st.caption("Collect and qualify leads from approved sources.")
st.info("Connect Apify and configure an actor to retrieve real leads.")
st.text_input("Business category", placeholder="e.g. dental clinics")
st.text_input("Location", placeholder="e.g. Riga, Latvia")
if st.button("Prepare lead search", type="primary"):
    st.warning("No scraping is started yet. Configure Apify actor ID and input schema first.")
