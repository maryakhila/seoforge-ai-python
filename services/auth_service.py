
import streamlit as st
from services.supabase_service import get_supabase_client


def login_user(email, password):

    supabase = get_supabase_client()

    if supabase is None:
        return None, "Supabase connection unavailable."

    # Step 1: Authenticate user
    try:
        response = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })

        user = response.user

        if user is None:
            return None, "Authentication failed. Check your login details."

    except Exception as e:
        return None, f"Supabase Authentication Error: {str(e)}"

    # Step 2: Get user profile
    try:
        profile_response = (
            supabase.table("user_profiles")
            .select("id, full_name, role, agent_id, client_id")
            .eq("id", str(user.id))
            .limit(1)
            .execute()
        )

        profiles = profile_response.data or []

        if not profiles:
            return None, (
                "Login successful, but user profile was not found. "
                "Please create a user_profiles record for this account."
            )

        profile = profiles[0]

        user_data = {
            "id": str(user.id),
            "email": user.email,
            "full_name": profile.get("full_name"),
            "role": profile.get("role"),
            "agent_id": profile.get("agent_id"),
            "client_id": profile.get("client_id"),
        }

        return user_data, None

    except Exception as e:
        return None, f"User Profile Error: {str(e)}"


def logout_user():

    try:
        supabase = get_supabase_client()

        if supabase:
            supabase.auth.sign_out()

    except Exception:
        pass

    for key in ["user", "logged_in"]:
        st.session_state.pop(key, None)
