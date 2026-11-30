"""Wealth and Transaction Management page for FinSight AI."""
import streamlit as st
from src.authentication import require_auth, get_current_user
from src.wealth_view import render_wealth_management

st.set_page_config(page_title="Wealth Management | FinSight AI", page_icon="💳", layout="wide")

require_auth()
user = get_current_user()
render_wealth_management(user_id=user["user_id"], user_name=user["name"])
