
import streamlit as st
from services.supabase_service import get_supabase_client

st.title("Supabase Connection Test")

if st.button("Test Supabase Connection"):
    try:
        supabase = get_supabase_client()

        if supabase is None:
            st.error("Supabase credentials missing. Check Streamlit Secrets.")
        else:
            result = supabase.table("agent_tasks").select("task_id").limit(1).execute()
            st.success("Supabase connected successfully!")
            st.write("Database query successful.")
    except Exception as e:
        st.error(f"Connection failed: {e}")
