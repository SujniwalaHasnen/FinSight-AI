"""Authentication page for FinSight AI."""
import streamlit as st
from database.database import create_tables
from src.authentication import is_authenticated, get_current_user, logout_user, render_auth_view
from src.ui_theme import apply_custom_css

create_tables()

st.set_page_config(
    page_title="FinSight AI | Authentication",
    page_icon="💰",
    layout="centered"
)

apply_custom_css()

if is_authenticated():
    user = get_current_user()
    user_name = user.get("name", "User")
    st.success(f"You are currently signed in as **{user_name}**.")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Sign Out", use_container_width=True, type="secondary"):
            logout_user()
    with c2:
        if st.button("Open Main Dashboard", use_container_width=True, type="primary"):
            st.switch_page("app.py")
else:
    render_auth_view()
