import streamlit as st
import uuid
import re
from datetime import date
from services.supabase_service import get_supabase_client
from services.orchestrator import (
    create_work_plan,
    AGENT_RESPONSIBILITIES,
    VALID_PRIORITIES
)
st.set_page_config(
    page_title="Project Manager - Work Plans",
    page_icon="📋",
    layout="wide"
)
st.title("📋 Work Plans & Task Assignment")
st.caption("Generate, review, edit and assign AI Employee tasks.")
# ==================================================
# DATABASE CONNECTION
# ==================================================
supabase = get_supabase_client()
if supabase is None:
    st.error("Supabase connection is not configured.")
    st.stop()
# ==================================================
# SESSION STATE
# ==================================================
DEFAULT_STATE = {
    "generated_work_plan": None,
    "work_plan_client_id": None,
    "work_plan_client_name": None,
    "work_plan_website": None,
    "work_plan_objective": None,
    "work_plan_deadline": None,
    "work_plan_id": None,
    "work_plan_assigned": False,
