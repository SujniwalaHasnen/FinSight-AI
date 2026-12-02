"""Authentication and session management module for FinSight AI."""
import re
import streamlit as st
from database.database import (
    create_tables,
    get_user_id,
    create_user,
    get_user_profile,
    get_connection
)

create_tables()


def is_authenticated() -> bool:
    """Check if a user session is active and authenticated."""
    return st.session_state.get("user_id") is not None


def get_current_user() -> dict:
    """Get authenticated user info from session state, refreshing from DB if name is missing."""
    user_id = st.session_state.get("user_id")
    if not user_id:
        return {}

    user_name = st.session_state.get("user_name")
    user_email = st.session_state.get("user_email")

    if not user_name or not user_email:
        profile = get_user_profile(user_id)
        if profile:
            st.session_state.user_name = profile["name"]
            st.session_state.user_email = profile["email"]
            user_name = profile["name"]
            user_email = profile["email"]

    return {
        "user_id": user_id,
        "name": user_name or "Valued User",
        "email": user_email or ""
    }


def login_user(user_id: int, name: str, email: str):
    """Store authenticated user details in session state."""
    st.session_state.user_id = user_id
    st.session_state.user_name = name
    st.session_state.user_email = email


def logout_user():
    """Clear session state keys and log the user out completely."""
    user_id = st.session_state.get("user_id")
    keys_to_clear = [
        "user_id", "user_name", "user_email", "processed_upload_key",
        "upload_result", "history_df", "unusual_transactions",
        "chat_messages", "monthly_report_result", "pending_transaction",
        "normal_override_msg", "normal_limit_msg", "dismiss_normal_limit_setup"
    ]
    if user_id is not None:
        keys_to_clear.extend([
            f"active_chat_session_{user_id}",
            f"chat_history_selector_{user_id}",
            f"_sync_chat_selector_{user_id}"
        ])
    for key in keys_to_clear:
        if key in st.session_state:
            del st.session_state[key]
    st.rerun()


def require_auth() -> bool:
    """Enforce authentication on protected pages. Stops execution if unauthenticated."""
    if not is_authenticated():
        st.error("Access Restricted: Please login from the main page to access this feature.")
        st.info("You must be logged in to view transactions, analytics, and reports.")
        st.stop()
        return False
    return True


def render_auth_view():
    """Render a modern, sleek SaaS login & registration interface."""
    st.markdown("""
        <div style="text-align: center; margin-bottom: 24px;">
            <div style="display: inline-flex; align-items: center; justify-content: center; width: 64px; height: 64px; border-radius: 16px; background: linear-gradient(135deg, #1E3A8A 0%, #3B82F6 100%); color: white; font-size: 32px; box-shadow: 0 10px 25px -5px rgba(59, 130, 246, 0.4); margin-bottom: 12px;">
                Fin
            </div>
            <h1 style="font-size: 28px; font-weight: 700; color: #0F172A; margin: 0 0 6px 0;">FinSight AI</h1>
            <p style="font-size: 15px; color: #64748B; margin: 0;">Personal Finance Assistant & Wealth Intelligence</p>
        </div>
    """, unsafe_allow_html=True)

    tab_login, tab_register = st.tabs(["Secure Login", "Create Account"])

    with tab_login:
        with st.form("finsight_login_form"):
            email = st.text_input("Email Address", placeholder="name@example.com")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submit = st.form_submit_button("Sign In to FinSight AI", use_container_width=True, type="primary")

        if submit:
            if not email.strip() or not password:
                st.warning("Please enter both your email address and password.")
            else:
                try:
                    uid = get_user_id(email=email.strip(), password=password)
                    if uid is not None:
                        profile = get_user_profile(uid)
                        user_name = profile["name"] if profile else "User"
                        user_email = profile["email"] if profile else email.strip()
                        login_user(uid, user_name, user_email)
                        st.success(f"Welcome back, {user_name}! Loading your dashboard...")
                        st.rerun()
                    else:
                        st.error("Invalid email address or password. Please try again.")
                except Exception as ex:
                    st.error(f"Login could not be completed: {ex}")

    with tab_register:
        with st.form("finsight_register_form", clear_on_submit=True):
            reg_name = st.text_input("Full Name", placeholder="e.g. Hasnen Sujniwala")
            reg_email = st.text_input("Email Address", placeholder="name@example.com")
            reg_pass = st.text_input("Password", type="password", placeholder="At least 8 characters")
            reg_confirm = st.text_input("Confirm Password", type="password", placeholder="Re-enter your password")
            submit_reg = st.form_submit_button("Create My Account", use_container_width=True, type="primary")

        if submit_reg:
            if not all([reg_name.strip(), reg_email.strip(), reg_pass, reg_confirm]):
                st.warning("All fields are required. Please fill out the registration form.")
            elif not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", reg_email.strip()):
                st.warning("Please provide a valid email address.")
            elif len(reg_pass) < 8:
                st.warning("For security, passwords must contain at least 8 characters.")
            elif reg_pass != reg_confirm:
                st.error("Passwords do not match. Please verify your entries.")
            else:
                try:
                    create_user(email=reg_email.strip(), name=reg_name.strip(), password=reg_pass)
                    st.success("Account created successfully! You can now switch to the Secure Login tab.")
                except Exception as ex:
                    if "UNIQUE constraint failed" in str(ex):
                        st.error("An account with this email address already exists. Please sign in.")
                    else:
                        st.error(f"Account registration error: {ex}")
