"""AI Financial Assistant Chatbot view for FinSight AI."""
import os
import streamlit as st
import pandas as pd
from dotenv import load_dotenv

from database.database import (
    get_data,
    get_category_normal_limits,
    create_chat_session,
    get_chat_sessions,
    get_chat_messages,
    save_chat_message,
    delete_chat_session,
)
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
            df, unusual = Display_unusual_transactions(data, normal_limits=get_category_normal_limits(user_id))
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
        _, anomalies = Display_unusual_transactions(df, normal_limits=get_category_normal_limits(user_id))
        if anomalies.empty:
            return "Good news! No unusual or suspicious expense transactions were detected in your saved history."
        return f"We detected **{len(anomalies)}** potentially unusual expense transactions in your history. Check the Dashboard for details on rule-based and Isolation Forest detection scores."
    else:
        return (
            f"Your saved ledger contains {len(df)} transactions with ₹{income:,.2f} total income and ₹{expense:,.2f} total expenses. "
            f"To ask free-form AI questions with natural language reasoning, configure your Gemini API key in `.env`."
        )


def _extract_agent_text(last_msg) -> str:
    """Safely extract plain text from a LangChain message object."""
    raw = getattr(last_msg, "text", None) or getattr(last_msg, "content", None) or str(last_msg)
    if isinstance(raw, list):
        return "\n".join(str(part.get("text", part)) if isinstance(part, dict) else str(part) for part in raw)
    return str(raw)


def render_chatbot_view(user_id: int, user_name: str):
    """Render the AI Financial Assistant chat interface with persistent multi-chat history."""
    render_header(
        title="AI Financial Assistant",
        subtitle="Conversational financial intelligence grounded in your private transaction history",
        user_name=user_name
    )

    # ---------------- CHAT HISTORY & NEW CHAT CONTROLS ----------------
    sessions = get_chat_sessions(user_id)
    session_ids = [s["Id"] for s in sessions]
    active_key = f"active_chat_session_{user_id}"
    selector_key = f"chat_history_selector_{user_id}"
    sync_key = f"_sync_chat_selector_{user_id}"

    if active_key not in st.session_state:
        st.session_state[active_key] = session_ids[0] if session_ids else None
    elif st.session_state[active_key] is not None and st.session_state[active_key] not in session_ids:
        st.session_state[active_key] = session_ids[0] if session_ids else None

    active_sid = st.session_state[active_key]
    options = ([None] + session_ids) if active_sid is None else session_ids

    # Sync widget state BEFORE st.selectbox is instantiated to avoid StreamlitAPIException
    if sessions:
        if (
            st.session_state.pop(sync_key, False)
            or selector_key not in st.session_state
            or st.session_state[selector_key] not in options
        ):
            st.session_state[selector_key] = active_sid
    else:
        st.session_state.pop(sync_key, None)
        st.session_state.pop(selector_key, None)

    ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([3.4, 1.1, 1.1])
    with ctrl_col1:
        if sessions:
            session_lookup = {s["Id"]: s for s in sessions}

            def _format_session(sid):
                if sid is None:
                    return "✨ New Chat (Current)"
                s = session_lookup[sid]
                ts = str(s.get("Updated_At", ""))[:16]
                return f"💬 {s['Title']} ({s['Message_Count']} msgs • {ts})"

            selected_sid = st.selectbox(
                "Previous Chats",
                options=options,
                format_func=_format_session,
                key=selector_key,
                label_visibility="collapsed"
            )
            if selected_sid != active_sid:
                st.session_state[active_key] = selected_sid
                st.rerun()
        else:
            st.caption("No saved chats yet. Start your first conversation below!")

    with ctrl_col2:
        if st.button("➕ New Chat", key="btn_new_chat", type="primary", use_container_width=True):
            st.session_state[active_key] = None
            st.session_state[sync_key] = True
            st.rerun()

    with ctrl_col3:
        if active_sid is not None:
            if st.button("🗑️ Delete Chat", key="btn_delete_chat", use_container_width=True):
                delete_chat_session(user_id, active_sid)
                remaining = get_chat_sessions(user_id)
                next_sid = remaining[0]["Id"] if remaining else None
                st.session_state[active_key] = next_sid
                st.session_state[sync_key] = True
                st.rerun()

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

    # ---------------- LOAD & DISPLAY PERSISTENT MESSAGES ----------------
    prior_messages = get_chat_messages(user_id, active_sid) if active_sid is not None else []

    if not prior_messages:
        st.info("👋 Ask any question about your expenses, budgets, or unusual transactions. All conversations are saved automatically so you can view them anytime.")
    else:
        for message in prior_messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

    user_input = st.chat_input("Ask a question about your personal finances, budgets, or anomalies...")
    prompt = quick_q or user_input

    if prompt:
        if active_sid is None:
            active_sid = create_chat_session(user_id, title="New Chat")
            st.session_state[active_key] = active_sid
            st.session_state[sync_key] = True

        save_chat_message(user_id, active_sid, "user", prompt)
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("FinSight AI is analyzing your records..."):
                agent, err = get_agent_for_user(user_id)
                if agent:
                    try:
                        thread_id = f"{user_id}_{active_sid}"
                        payload_messages = [{"role": "user", "content": prompt}]
                        # Re-hydrate LangGraph memory if resuming an older SQLite chat after restart
                        try:
                            state = agent.get_state({"configurable": {"thread_id": thread_id}})
                            existing_in_mem = state.values.get("messages", []) if state and state.values else []
                        except Exception:
                            existing_in_mem = []
                        if not existing_in_mem and prior_messages:
                            payload_messages = [
                                {"role": m["role"], "content": m["content"]} for m in prior_messages[-10:]
                            ] + payload_messages

                        res = agent.invoke(
                            {"messages": payload_messages},
                            {"configurable": {"thread_id": thread_id}}
                        )
                        ans = _extract_agent_text(res["messages"][-1])
                    except Exception as exc:
                        ans = f"Error during AI reasoning: {exc}\n\nFalling back to verified database summary:\n\n" + local_data_answer(prompt, user_id, user_name)
                else:
                    ans = local_data_answer(prompt, user_id, user_name)

                st.markdown(ans)
                save_chat_message(user_id, active_sid, "assistant", ans)
                st.rerun()
