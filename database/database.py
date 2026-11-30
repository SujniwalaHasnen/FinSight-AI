import sqlite3
import hashlib
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "expense_tracker.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_tables():
    conn = get_connection()
    try:
        conn.execute("""CREATE TABLE IF NOT EXISTS Users(
            User_id INTEGER PRIMARY KEY AUTOINCREMENT,
            Email TEXT UNIQUE NOT NULL, Name TEXT NOT NULL, Password TEXT NOT NULL
        );""")
        conn.execute("""CREATE TABLE IF NOT EXISTS transactions(
            Id INTEGER PRIMARY KEY AUTOINCREMENT,
            User_id INTEGER REFERENCES Users(User_id),
            "Income/Expense" TEXT NOT NULL CHECK("Income/Expense" IN ('Income','Expense')),
            Category TEXT NOT NULL CHECK(Category IN ('Food','Other','Transportation','Social Life','Household','Apparel','Education','Salary','Allowance','Self-development','Beauty','Gift','Petty cash')),
            Date TIMESTAMP DEFAULT CURRENT_TIMESTAMP, Amount REAL,
            Account TEXT DEFAULT '', Note TEXT DEFAULT '', Transaction_Fingerprint TEXT
        );""")
        # Safe, additive migration for databases created by earlier versions.
        columns = {row[1] for row in conn.execute("PRAGMA table_info(transactions)")}
        for name, definition in [("Account", "TEXT DEFAULT ''"), ("Note", "TEXT DEFAULT ''"), ("Transaction_Fingerprint", "TEXT")]:
            if name not in columns:
                conn.execute(f'ALTER TABLE transactions ADD COLUMN "{name}" {definition}')
        conn.execute("""CREATE TABLE IF NOT EXISTS upload_batches(
            Id INTEGER PRIMARY KEY AUTOINCREMENT, User_id INTEGER NOT NULL REFERENCES Users(User_id),
            File_Hash TEXT NOT NULL, File_Name TEXT, Uploaded_At TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            Row_Count INTEGER DEFAULT 0, UNIQUE(User_id, File_Hash)
        );""")
        # Monthly Category-Wise Budget Table
        conn.execute("""CREATE TABLE IF NOT EXISTS budgets(
            Id INTEGER PRIMARY KEY AUTOINCREMENT,
            User_id INTEGER NOT NULL REFERENCES Users(User_id),
            Category TEXT NOT NULL,
            Month INTEGER NOT NULL CHECK(Month BETWEEN 1 AND 12),
            Year INTEGER NOT NULL CHECK(Year >= 2000),
            Amount REAL NOT NULL CHECK(Amount >= 0),
            Created_At TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(User_id, Category, Month, Year)
        );""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions(User_id, Date)")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_transactions_fingerprint ON transactions(User_id, Transaction_Fingerprint) WHERE Transaction_Fingerprint IS NOT NULL")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_budgets_user_period ON budgets(User_id, Year, Month)")
        conn.commit()
    finally:
        conn.close()


def save_transactions(df, user_id, file_hash=None, file_name=None):
    """Append new rows; retain all prior months and skip an identical upload."""
    conn = get_connection()
    try:
        if conn.execute("SELECT 1 FROM Users WHERE User_id=?", (user_id,)).fetchone() is None:
            raise ValueError(f"User ID {user_id} does not exist.")
        if file_hash and conn.execute("SELECT 1 FROM upload_batches WHERE User_id=? AND File_Hash=?", (user_id, file_hash)).fetchone():
            return {"inserted": 0, "duplicates": len(df), "already_uploaded": True}

        work = df.copy()
        defaults = {"Account": "", "Note": ""}
        for col, value in defaults.items():
            if col not in work.columns: work[col] = value
        work["Date"] = pd.to_datetime(work["Date"], errors="coerce")
        work["Amount"] = pd.to_numeric(work["Amount"], errors="coerce")
        work = work.dropna(subset=["Date", "Amount", "Category"])
        inserted = 0
        # Preserve repeated identical rows inside one statement (they can be
        # legitimate separate purchases), while matching their occurrence
        # number against earlier uploads to avoid overlapping-file duplicates.
        occurrences = {}
        for row in work.to_dict("records"):
            date_value = row["Date"].strftime("%Y-%m-%d %H:%M:%S")
            values = [str(row["Income/Expense"]).strip().title(), str(row["Category"]).strip(), date_value,
                      float(row["Amount"]), str(row.get("Account") or ""), str(row.get("Note") or "")]
            base_fingerprint = hashlib.sha256("|".join(map(str, values)).encode("utf-8")).hexdigest()
            occurrences[base_fingerprint] = occurrences.get(base_fingerprint, 0) + 1
            fingerprint = f"{base_fingerprint}:{occurrences[base_fingerprint]}"
            cursor = conn.execute("""INSERT OR IGNORE INTO transactions
                (User_id, "Income/Expense", Category, Date, Amount, Account, Note, Transaction_Fingerprint)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", (user_id, *values, fingerprint))
            inserted += cursor.rowcount
        if file_hash:
            conn.execute("INSERT INTO upload_batches(User_id, File_Hash, File_Name, Row_Count) VALUES (?, ?, ?, ?)",
                         (user_id, file_hash, file_name, inserted))
        conn.commit()
        return {"inserted": inserted, "duplicates": len(work) - inserted, "already_uploaded": False}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_data(user_id):
    conn = get_connection()
    try:
        return pd.read_sql_query('''SELECT Id, User_id, "Income/Expense", Category, Date, Amount, Account, Note
            FROM transactions WHERE User_id=? ORDER BY Date, Id''', conn, params=(user_id,))
    finally:
        conn.close()


def hash_password(password: str) -> str:
    """Secure SHA-256 password hash."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_user_id(email, password):
    """Authenticate user with SHA-256 hash or migrate legacy plaintext password seamlessly."""
    conn = get_connection()
    try:
        row = conn.execute("SELECT User_id, Password FROM Users WHERE Email=?", (email.strip(),)).fetchone()
        if not row:
            return None
        user_id, stored_password = row[0], row[1]
        hashed = hash_password(password)
        if stored_password == hashed:
            return user_id
        # Safe migration for legacy plaintext password
        if stored_password == password:
            conn.execute("UPDATE Users SET Password=? WHERE User_id=?", (hashed, user_id))
            conn.commit()
            return user_id
        return None
    finally:
        conn.close()


def get_user_profile(user_id):
    """Retrieve user details (name, email) without exposing password."""
    conn = get_connection()
    try:
        row = conn.execute("SELECT User_id, Email, Name FROM Users WHERE User_id=?", (user_id,)).fetchone()
        if row:
            return {"user_id": row[0], "email": row[1], "name": row[2]}
        return None
    finally:
        conn.close()


def create_user(email, name, password):
    """Create a new user with securely hashed password."""
    conn = get_connection()
    try:
        hashed = hash_password(password)
        conn.execute("INSERT INTO Users (Email, Name, Password) VALUES (?, ?, ?)", (email.strip(), name.strip(), hashed))
        conn.commit()
    finally:
        conn.close()
