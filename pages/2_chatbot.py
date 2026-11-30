"""AI Financial Assistant page for FinSight AI."""
import streamlit as st
from src.authentication import require_auth, get_current_user
from src.chatbot_view import render_chatbot_view

st.set_page_config(page_title="AI Assistant | FinSight AI", page_icon="🤖", layout="wide")

require_auth()
user = get_current_user()
render_chatbot_view(user_id=user["user_id"], user_name=user["name"])
