"""AI Financial Assistant Chatbot view for FinSight AI."""
import os
import streamlit as st
import pandas as pd
from dotenv import load_dotenv

from database.database import get_data
from ml.isolation_tree import Display_unusual_transactions
from src.system_prompt import get_system_prompt
from src.ui_theme import render_header

load_dotenv()


def get_agent_for_user(user_id: int):
    """Safely build the LangChain SQL + Custom Tool Agent for the authenticated user."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        return None, "Gemini API key is not configured. Please add `GEMINI_API_KEY=your_key` to your `.env` file."

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_community.utilities import SQLDatabase
        from langchain_community.agent_toolkits import SQLDatabaseToolkit
        from langgraph.checkpoint.memory import InMemorySaver
        from langchain.agents import create_agent
        from langchain_core.tools import tool

        
        llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", google_api_key=api_key)
        db_path = "sqlite:///database/expense_tracker.db"
        data_base = SQLDatabase.from_uri(db_path)
        toolkit = SQLDatabaseToolkit(llm=llm, db=data_base)
        tools = toolkit.get_tools()

        @tool
        def unusual_transactions():
            """
            Detect and return unusual expense transactions
            for the currently authenticated user.
            """
            data = get_data(user_id)
            if data.empty:
                return []
            df, unusual = Display_unusual_transactions(data)
            return unusual.to_dict(orient="records")

        tools.append(unusual_transactions)

        prompt_str = get_system_prompt().replace("<AUTHENTICATED_USER_ID>", str(user_id))

        agent = create_agent(
            model=llm,
            tools=tools,
            system_prompt=prompt_str,
            checkpointer=InMemorySaver()
        )
        return agent, None
    except Exception as ex:
        return None, f"Could not initialize AI Agent: {ex}"


def local_data_answer(question: str, user_id: int, user_name: str) -> str:
    """Fallback local intelligent response when Gemini API key is missing or offline."""
    df = get_data(user_id)
    if df.empty:
        return f"Hello {user_name}! I am FinSight AI. You currently have no transactions recorded in your SQLite database. Please upload a statement or add transactions to analyze your wealth."

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0)
    income = float(df[df["Income/Expense"].eq("Income")]["Amount"].sum())
    expense = float(df[df["Income/Expense"].eq("Expense")]["Amount"].sum())
    net = income - expense

    q_lower = question.lower()
    if "total" in q_lower or "how much" in q_lower or "spend" in q_lower:
        top_cat = df[df["Income/Expense"].eq("Expense")].groupby("Category")["Amount"].sum().sort_values(ascending=False)
        top_str = f"Your highest expense category is **{top_cat.index[0]}** (₹{top_cat.iloc[0]:,.2f})." if not top_cat.empty else ""
        return (
            f"Here is your financial summary from the database:\n\n"
            f"- **Total Income:** ₹{income:,.2f}\n"
            f"- **Total Expenses:** ₹{expense:,.2f}\n"
            f"- **Net Balance:** ₹{net:,.2f}\n"
            f"- **Total Transactions:** {len(df):,}\n\n"
            f"{top_str}\n\n"
            f"*(Note: To enable generative open-ended chat, provide a valid `GEMINI_API_KEY` in your `.env` file.)*"
        )
    elif "highest" in q_lower or "category" in q_lower:
        top_cat = df[df["Income/Expense"].eq("Expense")].groupby("Category")["Amount"].sum().sort_values(ascending=False)
        if top_cat.empty:
            return "No expense records are available to analyze categories."
        lines = [f"- **{cat}**: ₹{amt:,.2f} ({(amt/expense*100):.1f}%)" for cat, amt in top_cat.head(5).items()]
        return "Top Spending Categories:\n" + "\n".join(lines)
    elif "unusual" in q_lower or "anomaly" in q_lower or "flag" in q_lower:
        _, anomalies = Display_unusual_transactions(df)
        if anomalies.empty:
            return "Good news! No unusual or suspicious expense transactions were detected in your saved history."
        return f"We detected **{len(anomalies)}** potentially unusual expense transactions in your history. Check the Dashboard for details on rule-based and Isolation Forest detection scores."
    else:
        return (
            f"Your saved ledger contains {len(df)} transactions with ₹{income:,.2f} total income and ₹{expense:,.2f} total expenses. "
            f"To ask free-form AI questions with natural language reasoning, configure your Gemini API key in `.env`."
        )


def render_chatbot_view(user_id: int, user_name: str):
    """Render the AI Financial Assistant chat interface."""
    render_header(
        title="AI Financial Assistant",
        subtitle="Conversational financial intelligence grounded in your private transaction history",
        user_name=user_name
    )

    st.markdown("##### 💡 Quick Questions:")
    q_cols = st.columns(4)
    quick_q = None
    if q_cols[0].button("💰 Total Spending & Balance", use_container_width=True):
        quick_q = "How much did I spend in total and what is my net balance?"
    if q_cols[1].button("🏷️ Highest Category", use_container_width=True):
        quick_q = "Which category has the highest expenses and what percentage is it?"
    if q_cols[2].button("🚨 Unusual Transactions", use_container_width=True):
        quick_q = "Show me any unusual transactions and explain why they were flagged."
    if q_cols[3].button("📊 Compare Monthly Trends", use_container_width=True):
        quick_q = "Compare my spending month over month and summarize key trends."

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    # Display chat history
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask a question about your personal finances, budgets, or anomalies...")
    prompt = quick_q or user_input

    if prompt:
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("FinSight AI is analyzing your records..."):
                agent, err = get_agent_for_user(user_id)
                if agent:
                    try:
                        res = agent.invoke(
                            {"messages": [{"role": "user", "content": prompt}]},
                            {"configurable": {"thread_id": str(user_id)}}
                        )
                        last_msg = res["messages"][-1]
                        ans = getattr(last_msg, "text", str(last_msg))
                    except Exception as exc:
                        ans = f"Error during AI reasoning: {exc}\n\nFalling back to verified database summary:\n\n" + local_data_answer(prompt, user_id, user_name)
                else:
                    ans = local_data_answer(prompt, user_id, user_name)

                st.markdown(ans)
                st.session_state.chat_messages.append({"role": "assistant", "content": ans})
