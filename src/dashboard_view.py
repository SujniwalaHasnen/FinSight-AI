"""Dashboard view for FinSight AI."""
import hashlib
from datetime import datetime
from calendar import month_name
import pandas as pd
import streamlit as st

from database.database import (
    get_data,
    save_transactions,
    get_category_normal_limits,
    set_category_normal_limit,
)
from database.transactions import set_transaction_normal_override
from src.document_loader import load_data
from ml.isolation_tree import Display_unusual_transactions
from src.budget_manager import get_budget_overview
from src.ui_theme import render_header

EXPENSE_CATEGORIES = [
    "Food", "Transportation", "Household", "Social Life", "Apparel",
    "Education", "Self-development", "Beauty", "Gift", "Petty cash", "Other"
]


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

    # ---------------- FIRST-TIME NORMAL EXPENSE LIMIT ONBOARDING ----------------
    override_msg = st.session_state.pop("normal_override_msg", None)
    if override_msg:
        st.success(override_msg)

    normal_limits = get_category_normal_limits(user_id)
    if not normal_limits and not st.session_state.get("dismiss_normal_limit_setup"):
        with st.expander("🛡️ First-Time Setup: Set Your Normal Expense Limits (Optional)", expanded=True):
            st.write(
                "Define your usual single-transaction limit per category (for example, **Food up to ₹500**). "
                "Expenses up to your limit stay **Normal** and won't be flagged by Isolation Forest or statistical rules; "
                "expenses above your limit will appear in Unusual Transactions. You can customize all categories in "
                "**Wealth Management → 🛡️ Normal Expense Limits**."
            )
            with st.form("dashboard_quick_normal_limit"):
                ql_c1, ql_c2, ql_c3 = st.columns([2, 2, 1.4])
                with ql_c1:
                    ql_cat = st.selectbox("Expense Category", EXPENSE_CATEGORIES, key="dash_ql_cat")
                with ql_c2:
                    ql_amt = st.number_input("Max Normal Amount (₹)", min_value=1.0, value=500.0, step=50.0, key="dash_ql_amt")
                with ql_c3:
                    st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                    save_ql = st.form_submit_button("Save Limit", type="primary", use_container_width=True)
            if save_ql:
                set_category_normal_limit(user_id, ql_cat, ql_amt)
                st.session_state["normal_override_msg"] = (
                    f"Normal limit saved: {ql_cat} expenses up to ₹{ql_amt:,.2f} will always remain Normal."
                )
                st.rerun()
            if st.button("Skip for now (Use AI Default)", key="skip_normal_limit_setup"):
                st.session_state["dismiss_normal_limit_setup"] = True
                st.rerun()

    # ---------------- FETCH & CALCULATE USER DATA ----------------
    history_df = get_data(user_id)

    if history_df.empty:
        st.info("👋 Welcome to FinSight AI! No transactions have been recorded yet. You can upload a statement above or navigate to 'Wealth Management' to record your first income or expense.")
        return

    # Normalize dates and amounts
    history_df["Date"] = pd.to_datetime(history_df["Date"], errors="coerce")
    history_df["Amount"] = pd.to_numeric(history_df["Amount"], errors="coerce").fillna(0.0)

    analysed_df, unusual_df = Display_unusual_transactions(history_df, normal_limits=normal_limits)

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
    if normal_limits:
        active_summary = ", ".join(f"{cat} ≤ ₹{amt:,.0f}" for cat, amt in normal_limits.items())
        st.caption(f"🛡️ **Active Normal Limits:** {active_summary} (Manage in Wealth Management → Normal Expense Limits)")

    if unusual_df.empty:
        st.success("✨ All expense transactions are within expected historical patterns.")
    else:
        st.warning(f"{len(unusual_df)} unusual transaction(s) flagged. Click **Mark Normal** beside any transaction you recognize as normal so it stays hidden even after logging in again.")

        h1, h2, h3, h4, h5, h6 = st.columns([1.2, 1.2, 1.2, 2.4, 1.7, 1.3])
        h1.markdown("**Date**")
        h2.markdown("**Category**")
        h3.markdown("**Amount**")
        h4.markdown("**Detection & Reason**")
        h5.markdown("**Note / Account**")
        h6.markdown("**Action**")
        st.markdown("<hr style='margin: 4px 0 10px 0; border-color: #E2E8F0;'>", unsafe_allow_html=True)

        for _, row in unusual_df.iterrows():
            tx_id = row.get("Id")
            dt_val = pd.to_datetime(row.get("Date"), errors="coerce")
            date_str = dt_val.strftime("%d %b %Y") if pd.notna(dt_val) else str(row.get("Date", ""))
            cat_str = str(row.get("Category", ""))
            amt_val = float(pd.to_numeric(row.get("Amount"), errors="coerce") or 0.0)
            reason_str = str(row.get("Rule_Reason") or "").strip()
            method_str = str(row.get("Detection_Method") or "").strip()
            reason_display = method_str if not reason_str else f"{method_str}: {reason_str}"
            note_acc = " / ".join(
                part for part in [str(row.get("Note") or "").strip(), str(row.get("Account") or "").strip()] if part
            ) or "—"

            c1, c2, c3, c4, c5, c6 = st.columns([1.2, 1.2, 1.2, 2.4, 1.7, 1.3])
            c1.write(date_str)
            c2.write(cat_str)
            c3.write(f"**₹{amt_val:,.2f}**")
            c4.caption(reason_display or "Flagged")
            c5.caption(note_acc)

            if tx_id is not None and pd.notna(tx_id):
                if c6.button(
                    "Mark Normal",
                    key=f"mark_normal_{int(tx_id)}",
                    use_container_width=True,
                    help="Mark this transaction as Normal so it does not appear in unusual transactions again."
                ):
                    set_transaction_normal_override(user_id, int(tx_id), True)
                    st.session_state["normal_override_msg"] = (
                        f"Marked {cat_str} (₹{amt_val:,.2f} on {date_str}) as Normal. "
                        "It will remain Normal across future logins."
                    )
                    st.rerun()

    reviewed_df = analysed_df[analysed_df["Anomaly_Status"].eq("Normal (Reviewed)")] if not analysed_df.empty else pd.DataFrame()
    if not reviewed_df.empty:
        with st.expander(f"✅ Previously Marked as Normal ({len(reviewed_df)})", expanded=False):
            st.caption("These transactions were manually marked as Normal by you and are excluded from Unusual Transactions across logins.")
            for _, r_row in reviewed_df.sort_values("Date", ascending=False).iterrows():
                r_id = r_row.get("Id")
                r_dt = pd.to_datetime(r_row.get("Date"), errors="coerce")
                r_date_str = r_dt.strftime("%d %b %Y") if pd.notna(r_dt) else str(r_row.get("Date", ""))
                r_cat = str(r_row.get("Category", ""))
                r_amt = float(pd.to_numeric(r_row.get("Amount"), errors="coerce") or 0.0)
                rc1, rc2, rc3, rc4 = st.columns([1.5, 1.5, 1.5, 1.5])
                rc1.write(r_date_str)
                rc2.write(r_cat)
                rc3.write(f"₹{r_amt:,.2f}")
                if r_id is not None and pd.notna(r_id):
                    if rc4.button("Restore Flag", key=f"restore_normal_{int(r_id)}", use_container_width=True):
                        set_transaction_normal_override(user_id, int(r_id), False)
                        st.session_state["normal_override_msg"] = (
                            f"Restored unusual screening for {r_cat} (₹{r_amt:,.2f} on {r_date_str})."
                        )
                        st.rerun()

    with st.expander("🔍 Complete Saved History Ledger"):
        ledger = history_df.sort_values(by="Date", ascending=False).copy()
        ledger["Date"] = ledger["Date"].dt.strftime("%d %b %Y, %I:%M %p")
        ledger["Amount"] = ledger["Amount"].apply(lambda v: f"₹{v:,.2f}")
        st.dataframe(ledger[["Id", "Date", "Income/Expense", "Category", "Amount", "Note", "Account"]], use_container_width=True, hide_index=True)
