"""Monthly Category-Wise Budget Management for FinSight AI."""
import sqlite3
from calendar import month_name
from datetime import datetime, date
import pandas as pd
from database.database import get_connection, create_tables


def set_budget(user_id: int, category: str, month: int, year: int, amount: float) -> int:
    """Set or update monthly category budget for a specific user."""
    create_tables()
    conn = get_connection()
    try:
        cursor = conn.execute("""
            INSERT INTO budgets (User_id, Category, Month, Year, Amount)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(User_id, Category, Month, Year)
            DO UPDATE SET Amount = excluded.Amount, Created_At = CURRENT_TIMESTAMP
        """, (user_id, category.strip(), int(month), int(year), float(amount)))
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_budgets(user_id: int, month: int = None, year: int = None) -> list:
    """Retrieve saved budgets for a user, optionally filtered by month and year."""
    create_tables()
    conn = get_connection()
    try:
        query = "SELECT Id, Category, Month, Year, Amount, Created_At FROM budgets WHERE User_id = ?"
        params = [user_id]
        if month is not None:
            query += " AND Month = ?"
            params.append(int(month))
        if year is not None:
            query += " AND Year = ?"
            params.append(int(year))
        query += " ORDER BY Year DESC, Month DESC, Category ASC"
        cursor = conn.execute(query, params)
        cols = [c[0] for c in cursor.description]
        return [dict(zip(cols, row)) for row in cursor.fetchall()]
    finally:
        conn.close()


def delete_budget(user_id: int, budget_id: int) -> bool:
    """Delete a specific budget entry belonging to the user."""
    conn = get_connection()
    try:
        cursor = conn.execute("DELETE FROM budgets WHERE Id = ? AND User_id = ?", (budget_id, user_id))
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_category_monthly_spent(user_id: int, category: str, month: int, year: int, exclude_tx_id: int = None) -> float:
    """
    Calculate total EXPENSE spending for a category within a given month and year.
    Only EXPENSE records of the authenticated user are counted.
    """
    conn = get_connection()
    try:
        # SQLite strftime('%m', Date) returns two-digit month '01'..'12'
        month_str = f"{int(month):02d}"
        year_str = str(int(year))
        query = """
            SELECT COALESCE(SUM(Amount), 0.0)
            FROM transactions
            WHERE User_id = ?
              AND "Income/Expense" = 'Expense'
              AND Category = ?
              AND strftime('%Y', Date) = ?
              AND strftime('%m', Date) = ?
        """
        params = [user_id, category.strip(), year_str, month_str]
        if exclude_tx_id is not None:
            query += " AND Id != ?"
            params.append(exclude_tx_id)
        cursor = conn.execute(query, params)
        row = cursor.fetchone()
        return float(row[0]) if row and row[0] is not None else 0.0
    finally:
        conn.close()


def check_budget_limit(user_id: int, category: str, amount: float, transaction_date=None) -> dict:
    """
    Check if a new EXPENSE transaction would exceed the category's monthly budget.
    Income transactions are never restricted.
    """
    if transaction_date is None:
        dt = datetime.now()
    elif isinstance(transaction_date, (datetime, date)):
        dt = transaction_date
    else:
        try:
            dt = pd.to_datetime(transaction_date).to_pydatetime()
        except Exception:
            dt = datetime.now()

    month = dt.month
    year = dt.year
    amount = float(amount)

    conn = get_connection()
    try:
        row = conn.execute("""
            SELECT Amount FROM budgets
            WHERE User_id = ? AND Category = ? AND Month = ? AND Year = ?
        """, (user_id, category.strip(), month, year)).fetchone()
    finally:
        conn.close()

    if not row:
        return {
            "has_budget": False,
            "category": category,
            "month": month,
            "year": year,
            "month_label": f"{month_name[month]} {year}",
            "exceeded": False,
            "message": f"No budget configured for {category} in {month_name[month]} {year}."
        }

    budget_amount = float(row[0])
    current_spent = get_category_monthly_spent(user_id, category, month, year)
    new_total = current_spent + amount
    exceeded = new_total > budget_amount
    exceeded_by = (new_total - budget_amount) if exceeded else 0.0

    return {
        "has_budget": True,
        "category": category,
        "month": month,
        "year": year,
        "month_label": f"{month_name[month]} {year}",
        "budget_amount": budget_amount,
        "current_spent": current_spent,
        "new_total": new_total,
        "remaining_before": max(0.0, budget_amount - current_spent),
        "exceeded": exceeded,
        "exceeded_by": exceeded_by,
        "warning_message": (
            f"Budget Limit Exceeded! Your {category} budget for {month_name[month]} {year} is ₹{budget_amount:,.2f}. "
            f"You have already spent ₹{current_spent:,.2f}, and this transaction would exceed your budget by ₹{exceeded_by:,.2f}."
        ) if exceeded else None
    }


def get_budget_overview(user_id: int, month: int, year: int) -> pd.DataFrame:
    """
    Generate comprehensive budget overview comparing monthly category budget
    with actual expenses incurred by the authenticated user in that period.
    """
    budgets = get_budgets(user_id, month=month, year=year)
    if not budgets:
        return pd.DataFrame(columns=[
            "Id", "Category", "Monthly Budget", "Amount Spent",
            "Remaining Budget", "Utilization (%)", "Status"
        ])

    rows = []
    for b in budgets:
        cat = b["Category"]
        budget_amt = float(b["Amount"])
        spent = get_category_monthly_spent(user_id, cat, month, year)
        remaining = max(0.0, budget_amt - spent)
        utilization = (spent / budget_amt * 100.0) if budget_amt > 0 else 0.0

        if utilization > 100.0:
            status = "Budget Exceeded"
        elif utilization >= 80.0:
            status = "Near Budget Limit"
        else:
            status = "Within Budget"

        rows.append({
            "Id": b["Id"],
            "Category": cat,
            "Monthly Budget": budget_amt,
            "Amount Spent": spent,
            "Remaining Budget": remaining,
            "Utilization (%)": round(utilization, 1),
            "Status": status
        })

    return pd.DataFrame(rows)
