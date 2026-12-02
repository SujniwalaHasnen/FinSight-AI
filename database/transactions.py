from datetime import datetime, date
from database.database import get_connection


# =====================================
# 1. ADD TRANSACTION (WITH DATE & TIME)
# =====================================

def add_transaction(user_id, transaction_type, category, amount, transaction_datetime=None, note="", account=""):
    """
    Add a new transaction with date, time, note, and account.
    Backward-compatible: defaults to current timestamp if transaction_datetime is omitted.
    """
    conn = get_connection()

    try:
        if transaction_datetime is None:
            date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(transaction_datetime, (datetime, date)):
            if isinstance(transaction_datetime, datetime):
                date_str = transaction_datetime.strftime("%Y-%m-%d %H:%M:%S")
            else:
                date_str = f"{transaction_datetime.strftime('%Y-%m-%d')} 12:00:00"
        else:
            date_str = str(transaction_datetime)

        cursor = conn.execute("""
            INSERT INTO transactions
            (User_id, "Income/Expense", Category, Amount, Date, Note, Account)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, transaction_type, category, float(amount), date_str, str(note or ""), str(account or "")))

        conn.commit()
        return cursor.lastrowid

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# =====================================
# 2. FETCH / FILTER TRANSACTIONS
# =====================================

def get_transactions(user_id, category=None, selected_date=None, start_date=None, end_date=None):

    conn = get_connection()

    try:
        query = """
            SELECT Id, "Income/Expense", Category, Date, Amount, Account, Note
            FROM transactions
            WHERE User_id = ?
        """

        params = [user_id]

        # Category filter
        if category and category.strip():

            query += " AND Category LIKE ?"
            params.append(f"%{category.strip()}%")

        # Specific Date filter
        if selected_date:

            query += " AND DATE(Date) = ?"
            params.append(selected_date.isoformat() if hasattr(selected_date, "isoformat") else str(selected_date))

        # Date range filter
        if start_date:
            query += " AND DATE(Date) >= ?"
            params.append(start_date.isoformat() if hasattr(start_date, "isoformat") else str(start_date))

        if end_date:
            query += " AND DATE(Date) <= ?"
            params.append(end_date.isoformat() if hasattr(end_date, "isoformat") else str(end_date))

        query += " ORDER BY Date DESC, Id DESC"

        cursor = conn.execute(query, params)

        columns = [col[0] for col in cursor.description]

        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    finally:
        conn.close()


# =====================================
# 3. DELETE TRANSACTION
# =====================================

def delete_transaction(user_id, transaction_id):

    conn = get_connection()

    try:
        cursor = conn.execute("""
            DELETE FROM transactions
            WHERE Id = ? AND User_id = ?
        """, (transaction_id, user_id))

        conn.commit()

        return cursor.rowcount > 0

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# =====================================
# 4. MARK TRANSACTION AS NORMAL
# =====================================

def set_transaction_normal_override(user_id, transaction_id, is_normal=True):
    """Persistently mark or unmark an unusual transaction as Normal for the given user."""
    conn = get_connection()

    try:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(transactions)")}
        if "Is_Normal_Override" not in columns:
            conn.execute('ALTER TABLE transactions ADD COLUMN "Is_Normal_Override" INTEGER DEFAULT 0')

        cursor = conn.execute("""
            UPDATE transactions
            SET Is_Normal_Override = ?
            WHERE Id = ? AND User_id = ?
        """, (1 if is_normal else 0, int(transaction_id), int(user_id)))

        conn.commit()
        return cursor.rowcount > 0

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
