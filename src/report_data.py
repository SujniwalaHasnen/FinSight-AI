import pandas as pd
from datetime import date
from calendar import month_name
from database.database import get_connection, get_data, get_category_normal_limits
from ml.isolation_tree import detect_transactions


def fetch_monthly_transactions(user_id, year, month):
    start = date(year, month, 1)
    end = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    conn = get_connection()
    try:
        df = pd.read_sql_query('''SELECT Id, User_id, "Income/Expense", Category, Date, Amount, Account, Note
            FROM transactions WHERE User_id=? AND DATE(Date)>=? AND DATE(Date)<? ORDER BY Date, Id''',
            conn, params=(user_id, start.isoformat(), end.isoformat()))
        user = pd.read_sql_query("SELECT Name FROM Users WHERE User_id=?", conn, params=(user_id,))
        name = user.iloc[0]["Name"] if not user.empty else "User"
    finally:
        conn.close()
    if not df.empty:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce")
        df = df.dropna(subset=["Date", "Amount"])
        df["Income/Expense"] = df["Income/Expense"].astype(str).str.strip().str.title()
    return name, df


def generate_monthly_summary(user_id, year, month):
    # Detector sees the complete accumulated SQLite history, not just the
    # latest upload or selected month. The report then selects the chosen month.
    history = get_data(user_id)
    normal_limits = get_category_normal_limits(user_id)
    detected_history = detect_transactions(history, normal_limits=normal_limits)
    start = pd.Timestamp(year=year, month=month, day=1)
    end = start + pd.offsets.MonthBegin(1)
    df = detected_history[(detected_history["Date"] >= start) & (detected_history["Date"] < end)].copy() if not detected_history.empty else detected_history
    conn = get_connection()
    try:
        user = pd.read_sql_query("SELECT Name FROM Users WHERE User_id=?", conn, params=(user_id,))
        user_name = user.iloc[0]["Name"] if not user.empty else "User"
    finally:
        conn.close()
    month_label = f"{month_name[month]} {year}"
    income_df = df[df["Income/Expense"].eq("Income")] if not df.empty else df
    expense_df = df[df["Income/Expense"].eq("Expense")] if not df.empty else df
    total_income = float(income_df["Amount"].sum()) if not df.empty else 0.0
    total_expense = float(expense_df["Amount"].sum()) if not df.empty else 0.0
    savings = total_income - total_expense
    category_summary = (expense_df.groupby("Category")["Amount"].sum().sort_values(ascending=False).reset_index()
                        if not expense_df.empty else pd.DataFrame(columns=["Category", "Amount"]))
    unusual = expense_df[expense_df["Anomaly_Status"].eq("Unusual")].copy() if not expense_df.empty else pd.DataFrame()
    from src.budget_manager import get_budget_overview
    budget_overview = get_budget_overview(user_id, month, year)
    return {
        "user_name": user_name, "month_label": month_label, "year": year, "month": month,
        "transactions": df, "income": total_income, "expense": total_expense, "savings": savings,
        "savings_rate": (savings / total_income * 100) if total_income > 0 else 0,
        "transaction_count": len(df), "category_summary": category_summary,
        "top_categories": category_summary.head(3), "unusual_expenses": unusual,
        "budget_overview": budget_overview
    }
