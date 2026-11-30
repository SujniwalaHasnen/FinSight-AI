"""Wealth & Transaction Management with Monthly Category Budgeting for FinSight AI."""
from datetime import datetime, date, time
from calendar import month_name
import pandas as pd
import streamlit as st

from database.transactions import add_transaction, get_transactions, delete_transaction
from src.budget_manager import (
    set_budget,
    get_budgets,
    delete_budget,
    get_budget_overview,
    check_budget_limit
)
from src.ui_theme import render_header

CATEGORIES = [
    "Food", "Other", "Transportation", "Social Life", "Household",
    "Apparel", "Education", "Salary", "Allowance", "Self-development",
    "Beauty", "Gift", "Petty cash"
]


def render_wealth_management(user_id: int, user_name: str):
    """Render the Wealth & Budget Management section."""
    render_header(
        title="Wealth & Budget Management",
        subtitle="Manage your personal cash flow, record transactions with datetime, and control monthly category budgets",
        user_name=user_name
    )

    all_transactions = get_transactions(user_id)
    income = sum(t["Amount"] for t in all_transactions if t["Income/Expense"] == "Income")
    expense = sum(t["Amount"] for t in all_transactions if t["Income/Expense"] == "Expense")
    net_balance = income - expense

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Income", f"₹{income:,.2f}")
    c2.metric("Total Expenses", f"₹{expense:,.2f}")
    c3.metric("Net Balance", f"₹{net_balance:,.2f}", delta=f"₹{net_balance:,.2f}" if net_balance >= 0 else f"-₹{abs(net_balance):,.2f}")

    st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)

    tab_view, tab_add, tab_budget, tab_delete = st.tabs([
        "📋 View & Search Transactions",
        "➕ Add Transaction",
        "🎯 Monthly Budget Management",
        "🗑️ Delete Transaction"
    ])

    # ================= TAB 1: VIEW & SEARCH =================
    with tab_view:
        st.subheader("Transaction History")
        with st.form("filter_tx_form"):
            f_col1, f_col2 = st.columns(2)
            with f_col1:
                search_cat = st.selectbox("Filter by Category", ["All Categories"] + CATEGORIES)
            with f_col2:
                selected_dt = st.date_input("Filter by Specific Date", value=None, format="DD/MM/YYYY")
            apply_filter = st.form_submit_button("Apply Filters", use_container_width=True)

        if apply_filter:
            records = get_transactions(
                user_id=user_id,
                category=None if search_cat == "All Categories" else search_cat,
                selected_date=selected_dt
            )
        else:
            records = all_transactions

        if records:
            df_display = pd.DataFrame(records)
            df_display["Date"] = pd.to_datetime(df_display["Date"]).dt.strftime("%d %b %Y, %I:%M %p")
            df_display["Amount"] = df_display["Amount"].apply(lambda v: f"₹{v:,.2f}")
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            st.caption(f"Showing {len(records)} transaction record(s).")
        else:
            st.info("No transactions found matching your criteria.")

    # ================= TAB 2: ADD TRANSACTION (WITH DATE/TIME & BUDGET VALIDATION) =================
    with tab_add:
        st.subheader("➕ Add New Transaction")
        st.write("Record expenses or income with precise date, time, and optional notes. Expense entries are automatically checked against your configured category budget.")

        now = datetime.now()

        with st.form("add_tx_form"):
            t_type = st.selectbox("Transaction Type", ["Expense", "Income"])
            t_cat = st.selectbox("Category", CATEGORIES)
            t_amt = st.number_input("Amount (₹)", min_value=1.0, value=100.0, step=50.0)

            dt_col1, dt_col2 = st.columns(2)
            with dt_col1:
                t_date = st.date_input("Transaction Date", value=now.date(), format="DD/MM/YYYY")
            with dt_col2:
                t_time = st.time_input("Transaction Time", value=now.time())

            t_note = st.text_input("Note / Description (Optional)", placeholder="e.g. Dinner with clients")
            t_account = st.text_input("Account / Payment Method (Optional)", placeholder="e.g. HDFC Bank, UPI, Cash")

            submit_tx = st.form_submit_button("Verify & Save Transaction", use_container_width=True, type="primary")

        if submit_tx:
            combined_datetime = datetime.combine(t_date, t_time)

            if t_type == "Expense":
                budget_check = check_budget_limit(user_id, t_cat, t_amt, combined_datetime)
                if budget_check["has_budget"] and budget_check["exceeded"]:
                    st.session_state["pending_transaction"] = {
                        "type": t_type,
                        "category": t_cat,
                        "amount": t_amt,
                        "datetime": combined_datetime,
                        "note": t_note,
                        "account": t_account,
                        "warning": budget_check["warning_message"]
                    }
                else:
                    try:
                        tx_id = add_transaction(
                            user_id=user_id,
                            transaction_type=t_type,
                            category=t_cat,
                            amount=t_amt,
                            transaction_datetime=combined_datetime,
                            note=t_note,
                            account=t_account
                        )
                        st.success(f"Expense recorded successfully (ID: {tx_id})!")
                        if not budget_check["has_budget"]:
                            st.info(f"Note: No monthly budget is set for {t_cat} in {month_name[t_date.month]} {t_date.year}.")
                        st.rerun()
                    except Exception as ex:
                        st.error(f"Error adding transaction: {ex}")
            else:
                # Income transactions are never restricted by expense budgets
                try:
                    tx_id = add_transaction(
                        user_id=user_id,
                        transaction_type=t_type,
                        category=t_cat,
                        amount=t_amt,
                        transaction_datetime=combined_datetime,
                        note=t_note,
                        account=t_account
                    )
                    st.success(f"Income of ₹{t_amt:,.2f} recorded successfully (ID: {tx_id})!")
                    st.rerun()
                except Exception as ex:
                    st.error(f"Error adding transaction: {ex}")

        # If a pending transaction exceeded budget, ask for explicit user confirmation
        if "pending_transaction" in st.session_state:
            pending = st.session_state["pending_transaction"]
            st.warning(f"⚠️ **{pending['warning']}**")
            st.write("This transaction will push your category spending over your defined monthly limit. Please choose how you wish to proceed:")
            confirm_col1, confirm_col2 = st.columns(2)
            with confirm_col1:
                if st.button("Proceed and Record Anyway", type="primary", use_container_width=True):
                    try:
                        tx_id = add_transaction(
                            user_id=user_id,
                            transaction_type=pending["type"],
                            category=pending["category"],
                            amount=pending["amount"],
                            transaction_datetime=pending["datetime"],
                            note=pending["note"],
                            account=pending["account"]
                        )
                        del st.session_state["pending_transaction"]
                        st.success(f"Transaction recorded with budget override (ID: {tx_id})!")
                        st.rerun()
                    except Exception as ex:
                        st.error(f"Error saving transaction: {ex}")
            with confirm_col2:
                if st.button("Cancel & Adjust", use_container_width=True):
                    del st.session_state["pending_transaction"]
                    st.info("Transaction cancelled. You can adjust the amount or date.")
                    st.rerun()

    # ================= TAB 3: MONTHLY CATEGORY-WISE BUDGET MANAGEMENT =================
    with tab_budget:
        st.subheader("🎯 Monthly Category-Wise Budget Management")
        st.write("Establish spending caps for specific expense categories on a monthly basis. Monitor actual expenses vs planned budgets in real-time.")

        curr_year = datetime.now().year
        curr_month = datetime.now().month

        col_b1, col_b2 = st.columns([1, 1], gap="large")

        with col_b1:
            st.markdown("#### Set / Update Monthly Budget")
            with st.form("set_budget_form"):
                b_month = st.selectbox(
                    "Budget Month",
                    options=list(range(1, 13)),
                    format_func=lambda m: month_name[m],
                    index=curr_month - 1
                )
                b_year = st.selectbox(
                    "Budget Year",
                    options=list(range(curr_year - 2, curr_year + 3)),
                    index=2
                )
                b_category = st.selectbox("Expense Category", CATEGORIES)
                b_amount = st.number_input("Monthly Budget Amount (₹)", min_value=100.0, value=5000.0, step=500.0)

                submit_budget = st.form_submit_button("Save Budget Configuration", use_container_width=True, type="primary")

            if submit_budget:
                try:
                    set_budget(user_id, b_category, b_month, b_year, b_amount)
                    st.success(f"Budget for {b_category} ({month_name[b_month]} {b_year}) set to ₹{b_amount:,.2f}!")
                    st.rerun()
                except Exception as ex:
                    st.error(f"Error saving budget: {ex}")

        with col_b2:
            st.markdown("#### Select Period for Budget Overview")
            view_m_col, view_y_col = st.columns(2)
            with view_m_col:
                view_month = st.selectbox(
                    "View Month",
                    options=list(range(1, 13)),
                    format_func=lambda m: month_name[m],
                    index=curr_month - 1,
                    key="budget_view_month"
                )
            with view_y_col:
                view_year = st.selectbox(
                    "View Year",
                    options=list(range(curr_year - 2, curr_year + 3)),
                    index=2,
                    key="budget_view_year"
                )

        st.markdown(f"### Budget Status for {month_name[view_month]} {view_year}")
        overview_df = get_budget_overview(user_id, view_month, view_year)

        if not overview_df.empty:
            for _, row in overview_df.iterrows():
                with st.container():
                    stat = row["Status"]
                    cat = row["Category"]
                    b_amt = row["Monthly Budget"]
                    spent = row["Amount Spent"]
                    rem = row["Remaining Budget"]
                    util = row["Utilization (%)"]

                    if stat == "Budget Exceeded":
                        status_badge = f"<span class='badge-exceeded'>Budget Exceeded ({util}%)</span>"
                    elif stat == "Near Budget Limit":
                        status_badge = f"<span class='badge-near'>Near Limit ({util}%)</span>"
                    else:
                        status_badge = f"<span class='badge-within'>Within Budget ({util}%)</span>"

                    st.markdown(f"""
                    <div style="background: white; border: 1px solid #E2E8F0; border-radius: 10px; padding: 14px 18px; margin-bottom: 12px;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                            <span style="font-size: 16px; font-weight: 700; color: #0F172A;">{cat}</span>
                            {status_badge}
                        </div>
                        <div style="display: flex; gap: 24px; font-size: 14px; color: #475569; margin-bottom: 8px;">
                            <div>Budget: <strong>₹{b_amt:,.2f}</strong></div>
                            <div>Spent: <strong>₹{spent:,.2f}</strong></div>
                            <div>Remaining: <strong>₹{rem:,.2f}</strong></div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    st.progress(min(1.0, max(0.0, util / 100.0)))

            with st.expander("🗑️ Remove a Budget Limit"):
                budget_options = {
                    f"{b['Category']} ({month_name[b['Month']]} {b['Year']}) - ₹{b['Amount']:,.2f}": b["Id"]
                    for b in get_budgets(user_id, month=view_month, year=view_year)
                }
                if budget_options:
                    selected_del = st.selectbox("Select budget to remove", list(budget_options.keys()))
                    if st.button("Delete Selected Budget", type="secondary"):
                        delete_budget(user_id, budget_options[selected_del])
                        st.success("Budget removed.")
                        st.rerun()
        else:
            st.info(f"No budgets configured for {month_name[view_month]} {view_year}. Use the form above to add a monthly category budget.")

    # ================= TAB 4: DELETE TRANSACTION =================
    with tab_delete:
        st.subheader("🗑️ Delete Transaction")
        if all_transactions:
            del_id = st.selectbox(
                "Select Transaction to Delete",
                options=[t["Id"] for t in all_transactions],
                format_func=lambda tid: next(
                    (f"ID: {t['Id']} | {t['Income/Expense']} | {t['Category']} | ₹{t['Amount']:,.2f} | {t['Date']}"
                     for t in all_transactions if t["Id"] == tid),
                    f"ID: {tid}"
                )
            )

            selected_item = next(t for t in all_transactions if t["Id"] == del_id)
            st.write(f"**Transaction:** {selected_item['Income/Expense']} - {selected_item['Category']} (₹{selected_item['Amount']:,.2f}) on {selected_item['Date']}")

            confirm_del = st.checkbox("I confirm that I want to permanently delete this transaction record.")
            if st.button("Delete Transaction", type="primary", use_container_width=True):
                if confirm_del:
                    if delete_transaction(user_id, del_id):
                        st.success("Transaction removed. Budget calculations and analytics updated.")
                        st.rerun()
                    else:
                        st.error("Transaction not found.")
                else:
                    st.warning("Please check the confirmation box to delete.")
        else:
            st.info("No transaction records available to delete.")
