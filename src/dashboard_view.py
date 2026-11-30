"""Dashboard view for FinSight AI."""
import hashlib
from datetime import datetime
from calendar import month_name
import pandas as pd
import streamlit as st

from database.database import get_data, save_transactions
from src.document_loader import load_data
from ml.isolation_tree import Display_unusual_transactions
from src.budget_manager import get_budget_overview
from src.ui_theme import render_header


def render_dashboard(user_id: int, user_name: str):
    """Render the main financial intelligence dashboard."""
    now = datetime.now()
    current_month_name = month_name[now.month]

    render_header(
        title="Financial Dashboard",
        subtitle=f"Overview of your cumulative wealth, monthly spending & smart insights for {current_month_name} {now.year}",
        user_name=user_name
    )

    # ---------------- STATEMENT IMPORT SECTION ----------------
    with st.expander("📥 Import Financial Statements (CSV / Excel)", expanded=False):
        st.write("Upload your bank or expense statement. Uploads are appended to your private SQLite history; identical duplicate files are skipped safely.")
        uploaded_file = st.file_uploader(
            "Choose a statement file:",
            type=["csv", "xlsx", "xls"],
            key="dashboard_file_uploader",
            label_visibility="collapsed"
        )
        if uploaded_file is not None:
            file_bytes = uploaded_file.getvalue()
            file_hash = hashlib.sha256(file_bytes).hexdigest()
            process_key = f"{user_id}_{file_hash}"

            if st.session_state.get("processed_upload_key") != process_key:
                try:
                    with st.spinner("Analyzing statement and synchronizing database history..."):
                        uploaded_file.seek(0)
                        imported_df = load_data(uploaded_file)
                        result = save_transactions(imported_df, user_id, file_hash=file_hash, file_name=uploaded_file.name)
                        st.session_state.processed_upload_key = process_key
                        st.session_state.upload_result = result
                    if result["already_uploaded"]:
                        st.info("This exact file was already imported previously. No duplicate rows were added.")
                    else:
                        st.success(f"Import successful! Added {result['inserted']} new transaction(s) ({result['duplicates']} duplicates skipped).")
                except Exception as ex:
                    st.error(f"Error processing statement: {ex}")

    # ---------------- FETCH & CALCULATE USER DATA ----------------
    history_df = get_data(user_id)

    if history_df.empty:
        st.info("👋 Welcome to FinSight AI! No transactions have been recorded yet. You can upload a statement above or navigate to 'Wealth Management' to record your first income or expense.")
        return

    # Normalize dates and amounts
    history_df["Date"] = pd.to_datetime(history_df["Date"], errors="coerce")
    history_df["Amount"] = pd.to_numeric(history_df["Amount"], errors="coerce").fillna(0.0)

    analysed_df, unusual_df = Display_unusual_transactions(history_df)

    income_mask = history_df["Income/Expense"].eq("Income")
    expense_mask = history_df["Income/Expense"].eq("Expense")

    total_income = float(history_df.loc[income_mask, "Amount"].sum())
    total_expense = float(history_df.loc[expense_mask, "Amount"].sum())
    net_balance = total_income - total_expense

    # Current month metrics
    curr_month_mask = (
        history_df["Date"].dt.year.eq(now.year) &
        history_df["Date"].dt.month.eq(now.month) &
        expense_mask
    )
    current_month_expenses = float(history_df.loc[curr_month_mask, "Amount"].sum())

    # Budget metrics for current month
    budget_df = get_budget_overview(user_id, now.month, now.year)
    if not budget_df.empty:
        total_budget = float(budget_df["Monthly Budget"].sum())
        total_budget_spent = float(budget_df["Amount Spent"].sum())
        budget_util_pct = (total_budget_spent / total_budget * 100.0) if total_budget > 0 else 0.0
        budget_display = f"{budget_util_pct:.1f}% (₹{total_budget_spent:,.0f} / ₹{total_budget:,.0f})"
    else:
        budget_display = "No Active Budget"

    # ---------------- SUMMARY METRICS CARDS ----------------
    st.markdown("### 💼 Financial Health Snapshot")
    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        label="Total Income",
        value=f"₹{total_income:,.2f}",
        delta=None
    )
    c2.metric(
        label="Total Expenses",
        value=f"₹{total_expense:,.2f}",
        delta=None
    )
    c3.metric(
        label="Net Balance",
        value=f"₹{net_balance:,.2f}",
        delta=f"₹{net_balance:,.2f}" if net_balance >= 0 else f"-₹{abs(net_balance):,.2f}",
        delta_color="normal" if net_balance >= 0 else "inverse"
    )
    c4.metric(
        label=f"{current_month_name} Expenses",
        value=f"₹{current_month_expenses:,.2f}",
        delta=f"Budget: {budget_display}"
    )

    st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)

    # ---------------- RECENT TRANSACTIONS & ANOMALIES ----------------
    col_left, col_right = st.columns([3, 2], gap="large")

    with col_left:
        st.markdown("### 🕒 Recent Activity")
        recent_df = history_df.sort_values(by="Date", ascending=False).head(6).copy()
        display_recent = pd.DataFrame()
        display_recent["Date"] = recent_df["Date"].dt.strftime("%d %b %Y, %I:%M %p")
        display_recent["Type"] = recent_df["Income/Expense"]
        display_recent["Category"] = recent_df["Category"]
        display_recent["Amount"] = recent_df["Amount"].apply(lambda v: f"₹{v:,.2f}")
        display_recent["Note"] = recent_df["Note"].fillna("")
        st.dataframe(display_recent, use_container_width=True, hide_index=True)

    with col_right:
        st.markdown("### 🎯 Monthly Budget Status")
        if not budget_df.empty:
            for _, b_row in budget_df.iterrows():
                util = b_row["Utilization (%)"]
                cat = b_row["Category"]
                spent = b_row["Amount Spent"]
                b_amt = b_row["Monthly Budget"]
                st.write(f"**{cat}**: ₹{spent:,.0f} / ₹{b_amt:,.0f} ({util}%)")
                norm_progress = min(1.0, max(0.0, util / 100.0))
                st.progress(norm_progress)
        else:
            st.info("No budgets configured for this month. Set category budgets in Wealth Management to monitor your spending limits.")

    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)

    # ---------------- UNUSUAL TRANSACTIONS ----------------
    st.markdown("### ⚠️ Unusual Transactions (AI & Statistical Screening)")
    st.caption("Transactions flagged via hybrid analysis: explainable IQR & category/monthly spike rules OR Isolation Forest. Income records are excluded.")

    if unusual_df.empty:
        st.success("✨ All expense transactions are within expected historical patterns.")
    else:
        unusual_view = unusual_df.copy()
        if "Date" in unusual_view.columns:
            unusual_view["Date"] = pd.to_datetime(unusual_view["Date"]).dt.strftime("%d %b %Y")
        if "Amount" in unusual_view.columns:
            unusual_view["Amount"] = pd.to_numeric(unusual_view["Amount"]).apply(lambda v: f"₹{v:,.2f}")
        st.dataframe(unusual_view, use_container_width=True, hide_index=True)

    with st.expander("🔍 Complete Saved History Ledger"):
        ledger = history_df.sort_values(by="Date", ascending=False).copy()
        ledger["Date"] = ledger["Date"].dt.strftime("%d %b %Y, %I:%M %p")
        ledger["Amount"] = ledger["Amount"].apply(lambda v: f"₹{v:,.2f}")
        st.dataframe(ledger[["Id", "Date", "Income/Expense", "Category", "Amount", "Note", "Account"]], use_container_width=True, hide_index=True)
