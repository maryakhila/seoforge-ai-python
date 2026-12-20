        if not email or not password:
            st.warning("Please enter email and password.")

        else:
            try:
                user, error = login_user(email, password)

                if error:
                    st.error(error)

                elif isinstance(user, dict):
                    st.session_state.user = user
                    st.session_state.logged_in = True
                    st.session_state.show_login = False
                    st.rerun()

                else:
                    st.error("Invalid login response.")

            except Exception as e:
                st.error(f"Login failed: {e}")


# ==================================================
# PUBLIC WEBSITE / LOGIN ROUTING
# ==================================================

if not st.session_state.logged_in:

    if st.session_state.show_login:

        public_navigation = st.navigation(
            [
                st.Page(
                    login_screen,
                    title="Login",
                    icon="🔐"
                )
            ],
            position="hidden"
        )

    else:

        public_navigation = st.navigation(
            [
