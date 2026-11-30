"""Monthly Report Generation View for FinSight AI."""
from datetime import date
from calendar import month_name
import streamlit as st
import pandas as pd

from src.report_data import generate_monthly_summary
from src.report import generate_monthly_pdf
from src.ui_theme import render_header


def render_report_view(user_id: int, user_name: str):
    """Render the Monthly Financial Report generator & preview."""
    render_header(
        title="Monthly Financial Report",
        subtitle="Generate, review and download official PDF statements with budget performance and anomaly screening",
        user_name=user_name
    )

    current_date = date.today()

    st.markdown("#### 📅 Select Reporting Period")
    col1, col2 = st.columns(2)

    with col1:
        selected_month = st.selectbox(
            "Report Month",
            options=list(range(1, 13)),
            format_func=lambda m: month_name[m],
            index=current_date.month - 1,
            key="report_gen_month"
        )

    with col2:
        year_options = list(range(current_date.year - 5, current_date.year + 2))
        selected_year = st.selectbox(
            "Report Year",
            options=year_options,
            index=year_options.index(current_date.year),
            key="report_gen_year"
        )

    report_key = (int(user_id), selected_year, selected_month)

    if st.button("Generate Monthly Statement & PDF", type="primary", use_container_width=True):
        try:
            with st.spinner("Compiling monthly transactions, budget tracking, and anomaly detection..."):
                summary = generate_monthly_summary(user_id, selected_year, selected_month)
                pdf_bytes = generate_monthly_pdf(summary)
                st.session_state["monthly_report_result"] = {
                    "key": report_key,
                    "pdf": pdf_bytes,
                    "summary": summary
                }
            st.success(f"Monthly report for {month_name[selected_month]} {selected_year} generated successfully!")
        except Exception as error:
            st.error(f"Unable to generate report: {error}")
            st.exception(error)

    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)

    report_result = st.session_state.get("monthly_report_result")

    if report_result is not None and report_result["key"] == report_key:
        summary = report_result["summary"]
        pdf_bytes = report_result["pdf"]

        st.markdown(f"### 📑 Financial Summary for {summary['month_label']}")
        if summary["transaction_count"] == 0:
            st.info("No transactions found for this period. You can still download an empty statement.")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Income", f"₹{summary['income']:,.2f}")
        m2.metric("Total Expenses", f"₹{summary['expense']:,.2f}")
        m3.metric("Net Savings", f"₹{summary['savings']:,.2f}")
        m4.metric("Savings Rate", f"{summary['savings_rate']:.1f}%")

        st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)

        col_left, col_right = st.columns(2, gap="large")

        with col_left:
            st.markdown("#### 🏆 Top Spending Categories")
            top_cats = summary.get("top_categories", pd.DataFrame())
            if not top_cats.empty:
                display_cats = top_cats.copy()
                display_cats["Amount"] = display_cats["Amount"].apply(lambda v: f"₹{v:,.2f}")
                st.dataframe(display_cats, use_container_width=True, hide_index=True)
            else:
                st.info("No expense categories recorded for this month.")

        with col_right:
            st.markdown("#### 🎯 Monthly Budget vs Actual")
            b_df = summary.get("budget_overview", pd.DataFrame())
            if not b_df.empty:
                b_display = b_df[["Category", "Monthly Budget", "Amount Spent", "Utilization (%)", "Status"]].copy()
                b_display["Monthly Budget"] = b_display["Monthly Budget"].apply(lambda v: f"₹{v:,.2f}")
                b_display["Amount Spent"] = b_display["Amount Spent"].apply(lambda v: f"₹{v:,.2f}")
                st.dataframe(b_display, use_container_width=True, hide_index=True)
            else:
                st.info("No category budgets were defined for this month.")

        st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)

        st.markdown("#### ⚠️ Potentially Unusual Expenses")
        unusual_df = summary.get("unusual_expenses", pd.DataFrame())
        if not unusual_df.empty:
            st.warning(f"{len(unusual_df)} potentially unusual transaction(s) flagged by combined detection:")
            unusual_display = unusual_df[["Date", "Category", "Amount", "Rule_Reason", "Detection_Method"]].copy()
            unusual_display["Date"] = pd.to_datetime(unusual_display["Date"]).dt.strftime("%d-%m-%Y")
            unusual_display["Amount"] = pd.to_numeric(unusual_display["Amount"]).apply(lambda v: f"₹{v:,.2f}")
            st.dataframe(unusual_display, use_container_width=True, hide_index=True)
        else:
            st.success("No unusual or anomalous transactions detected in this month's records.")

        st.markdown("<div style='margin-top: 25px;'></div>", unsafe_allow_html=True)
        st.markdown("#### 📥 Download Official PDF Report")
        file_name = f"FinSight_{selected_month:02d}_{selected_year}_Monthly_Report.pdf"
        st.download_button(
            label=f"⬇️ Download {file_name}",
            data=pdf_bytes,
            file_name=file_name,
            mime="application/pdf",
            type="primary",
            use_container_width=True
        )
    else:
        st.info("Select a month and year above, then click 'Generate Monthly Statement & PDF' to preview and download.")
