"""FinSight AI - Personal Finance Assistant & Wealth Intelligence Platform.

Main Streamlit Application Entrypoint.
"""
import streamlit as st
from database.database import create_tables
from src.authentication import is_authenticated, get_current_user, render_auth_view
from src.ui_theme import render_sidebar, apply_custom_css
from src.dashboard_view import render_dashboard
from src.wealth_view import render_wealth_management
from src.analytics_view import render_analytics_dashboard
from src.chatbot_view import render_chatbot_view
from src.report_view import render_report_view
from src.about_view import render_about_view

st.set_page_config(
    page_title="FinSight AI | Personal Finance Assistant",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply global SaaS styling & run DB migrations
apply_custom_css()
create_tables()

# ---------------- GATEWAY AUTHENTICATION CHECK ----------------
# Unauthenticated users cannot access the dashboard or any protected feature.
if not is_authenticated():
    render_auth_view()
    st.stop()
else:
    # ---------------- AUTHENTICATED USER SESSION ----------------
    user = get_current_user()
    user_id = user["user_id"]
    user_name = user["name"]
    user_email = user["email"]

    # Render unified professional sidebar navigation
    selected_section = render_sidebar(user_name, user_email)

    # ---------------- ROUTER ----------------
    if selected_section == "Dashboard":
        render_dashboard(user_id, user_name)

    elif selected_section == "Wealth Management":
        render_wealth_management(user_id, user_name)

    elif selected_section == "Visualizations & Analytics":
        render_analytics_dashboard(user_id, user_name)

    elif selected_section == "AI Financial Assistant":
        render_chatbot_view(user_id, user_name)

    elif selected_section == "Monthly Reports":
        render_report_view(user_id, user_name)

    elif selected_section == "About FinSight AI":
        render_about_view(user_name)
