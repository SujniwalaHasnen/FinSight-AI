"""Visualizations and Financial Analytics view for FinSight AI."""
from datetime import datetime
from calendar import month_name
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

from src.visualization import (
    fetch_visualization_data,
    category_wise_visualization,
    month_wise_visualization,
    highest_spending_visualization,
    plotly_monthly_income_vs_expense,
    plotly_category_distribution,
    plotly_spending_trend,
    plotly_budget_vs_actual
)
from src.budget_manager import get_budget_overview
from src.ui_theme import render_header


def render_analytics_dashboard(user_id: int, user_name: str):
    """Render comprehensive analytics & visualization dashboard."""
    render_header(
        title="Visualizations & Analytics",
        subtitle="Interactive trends, category breakdowns, and monthly budget performance",
        user_name=user_name
    )

    df = fetch_visualization_data(user_id)

    if df.empty:
        st.info("No transaction records available. Please import a statement or add transactions to view analytics.")
        return

    income_df = df[df["Income/Expense"] == "Income"]
    expense_df = df[df["Income/Expense"] == "Expense"]
    total_income = float(income_df["Amount"].sum())
    total_expense = float(expense_df["Amount"].sum())
    net_savings = total_income - total_expense
    total_transactions = len(df)

    # Summary Cards
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Income", f"₹{total_income:,.2f}")
    c2.metric("Total Expenses", f"₹{total_expense:,.2f}")
    c3.metric("Net Savings", f"₹{net_savings:,.2f}", delta=f"₹{net_savings:,.2f}" if net_savings >= 0 else f"-₹{abs(net_savings):,.2f}")
    c4.metric("Transactions", f"{total_transactions:,}")

    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)

    # Interactive Plotly Charts
    chart_col1, chart_col2 = st.columns(2, gap="large")

    with chart_col1:
        st.markdown("#### 📅 Monthly Income vs Expenses")
        fig_bar = plotly_monthly_income_vs_expense(df)
        if fig_bar:
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            mpl_fig = month_wise_visualization(df)
            if mpl_fig:
                st.pyplot(mpl_fig, use_container_width=True)
                plt.close(mpl_fig)

    with chart_col2:
        st.markdown("#### 🍰 Expense Category Distribution")
        fig_pie = plotly_category_distribution(df)
        if fig_pie:
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            mpl_fig = category_wise_visualization(df)
            if mpl_fig:
                st.pyplot(mpl_fig, use_container_width=True)
                plt.close(mpl_fig)

    st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)

    # Spending Trend Line Chart
    st.markdown("#### 📈 Expense Spending Trajectory")
    trend_fig = plotly_spending_trend(df)
    if trend_fig:
        st.plotly_chart(trend_fig, use_container_width=True)

    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)

    # Budget vs Actual Analytics
    st.markdown("#### 🎯 Monthly Budget vs Actual Performance")
    now = datetime.now()
    b_col1, b_col2 = st.columns([1, 1])
    with b_col1:
        b_month = st.selectbox(
            "Select Month for Budget Analysis",
            options=list(range(1, 13)),
            format_func=lambda m: month_name[m],
            index=now.month - 1,
            key="analytics_b_month"
        )
    with b_col2:
        b_year = st.selectbox(
            "Select Year",
            options=list(range(now.year - 3, now.year + 2)),
            index=3,
            key="analytics_b_year"
        )

    b_fig = plotly_budget_vs_actual(user_id, b_month, b_year)
    if b_fig:
        st.plotly_chart(b_fig, use_container_width=True)
        overview_table = get_budget_overview(user_id, b_month, b_year)
        st.dataframe(overview_table[["Category", "Monthly Budget", "Amount Spent", "Remaining Budget", "Utilization (%)", "Status"]], use_container_width=True, hide_index=True)
    else:
        st.info(f"No category budgets configured for {month_name[b_month]} {b_year}. Set budgets in Wealth Management to unlock budget comparison charts.")

    st.markdown("<div style='margin-top: 25px;'></div>", unsafe_allow_html=True)

    # Month-over-Month Comparison
    st.markdown("#### 📊 Month-over-Month Detailed Breakdown")
    monthly_comparison = df.copy()
    monthly_comparison["Month"] = monthly_comparison["Date"].dt.to_period("M")
    monthly_pivot = monthly_comparison.pivot_table(
        index="Month", columns="Income/Expense", values="Amount",
        aggfunc="sum", fill_value=0
    )
    for metric in ["Income", "Expense"]:
        if metric not in monthly_pivot.columns:
            monthly_pivot[metric] = 0
    monthly_pivot = monthly_pivot[["Income", "Expense"]].sort_index()
    monthly_pivot["Net Cash Flow"] = monthly_pivot["Income"] - monthly_pivot["Expense"]
    monthly_pivot["Income MoM Change"] = monthly_pivot["Income"].diff().fillna(0)
    monthly_pivot["Expense MoM Change"] = monthly_pivot["Expense"].diff().fillna(0)
    monthly_pivot.index = monthly_pivot.index.astype(str)

    display_mom = monthly_pivot.reset_index().rename(columns={"index": "Month"})
    for col in ["Income", "Expense", "Net Cash Flow", "Income MoM Change", "Expense MoM Change"]:
        display_mom[col] = display_mom[col].apply(lambda v: f"₹{v:,.2f}")
    st.dataframe(display_mom, use_container_width=True, hide_index=True)
