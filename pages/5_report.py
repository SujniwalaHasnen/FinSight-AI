"""Monthly Financial Report page for FinSight AI."""
import streamlit as st
from src.authentication import require_auth, get_current_user
from src.report_view import render_report_view

st.set_page_config(page_title="Monthly Report | FinSight AI", page_icon="📄", layout="wide")

require_auth()
user = get_current_user()
render_report_view(user_id=user["user_id"], user_name=user["name"])
