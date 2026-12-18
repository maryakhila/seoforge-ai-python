
import streamlit as st
from services.supabase_service import get_supabase_client


def login_user(email, password):
    supabase = get_supabase_client()

    if supabase is None:
        return None, "Supabase connection unavailable."

    try:
        response = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })

        user = response.user

        if user is None:
            return None, "Invalid email or password."

        profile = (
            supabase.table("user_profiles")
            .select("id, full_name, role, agent_id, client_id")
            .eq("id", str(user.id))
            .maybe_single()
            .execute()
        )

        if not profile.data:
            supabase.auth.sign_out()
            return None, "User profile not found."

        return {
            "id": str(user.id),
            "email": user.email,
            "full_name": profile.data["full_name"],
            "role": profile.data["role"],
            "agent_id": profile.data.get("agent_id"),
            "client_id": profile.data.get("client_id"),
        }, None

    except Exception:
        return None, "Login failed. Check your credentials."


def logout_user():
    try:
        supabase = get_supabase_client()
        if supabase:
            supabase.auth.sign_out()
    except Exception:
        pass

    for key in ["user", "logged_in"]:
        st.session_state.pop(key, None)
