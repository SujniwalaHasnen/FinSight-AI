"""About FinSight AI Page."""
import streamlit as st
from src.authentication import require_auth, get_current_user
from src.about_view import render_about_view

st.set_page_config(page_title="About | FinSight AI", page_icon="ℹ️", layout="wide")

user = get_current_user()
render_about_view(user_name=user.get("name") if user else None)
