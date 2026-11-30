"""Visualizations & Financial Analytics page for FinSight AI."""
import streamlit as st
from src.authentication import require_auth, get_current_user
from src.analytics_view import render_analytics_dashboard

st.set_page_config(page_title="Analytics | FinSight AI", page_icon="📊", layout="wide")

require_auth()
user = get_current_user()
render_analytics_dashboard(user_id=user["user_id"], user_name=user["name"])
