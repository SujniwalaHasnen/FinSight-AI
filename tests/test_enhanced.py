"""Comprehensive test suite for FinSight AI enhancements."""
import os
from datetime import datetime, date
import pytest
import pandas as pd

from database import database as db
from database import transactions as tx
from src import budget_manager as bm
from src.report_data import generate_monthly_summary
from src.report import generate_monthly_pdf


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    """Create an isolated test database for every test."""
    db_file = tmp_path / "test_fin.db"
    monkeypatch.setattr(db, "DB_PATH", db_file)
    db.create_tables()
    return db_file


def test_password_hashing_and_legacy_migration(test_db):
    """Test SHA-256 password storage, login verification, and automatic plaintext migration."""
    # 1. New user registration with hashed password
    db.create_user("modern@example.com", "Modern User", "SecretPass123")
    user_id = db.get_user_id("modern@example.com", "SecretPass123")
    assert user_id is not None
    assert db.get_user_id("modern@example.com", "WrongPassword") is None

    # Check that plaintext is not stored
    conn = db.get_connection()
    row = conn.execute("SELECT Password FROM Users WHERE User_id=?", (user_id,)).fetchone()
    stored_hash = row[0]
    assert stored_hash != "SecretPass123"
    assert stored_hash == db.hash_password("SecretPass123")

    # 2. Legacy user with plaintext password in DB
    conn.execute("INSERT INTO Users (Email, Name, Password) VALUES ('legacy@example.com', 'Legacy User', 'Plain1234')")
    conn.commit()
    conn.close()

    # Verify that legacy user can log in and gets migrated automatically
    legacy_uid = db.get_user_id("legacy@example.com", "Plain1234")
    assert legacy_uid is not None

    conn = db.get_connection()
    migrated_row = conn.execute("SELECT Password FROM Users WHERE User_id=?", (legacy_uid,)).fetchone()
    conn.close()
    assert migrated_row[0] == db.hash_password("Plain1234")


def test_user_profile_returns_display_name_not_id(test_db):
    """Ensure user profile returns actual name instead of internal database ID."""
    db.create_user("hasnen@example.com", "Hasnen Sujniwala", "Password99")
    uid = db.get_user_id("hasnen@example.com", "Password99")
    profile = db.get_user_profile(uid)

    assert profile is not None
    assert profile["name"] == "Hasnen Sujniwala"
    assert profile["email"] == "hasnen@example.com"
    assert "password" not in profile


def test_add_transaction_with_datetime(test_db):
    """Test adding transactions with explicit custom date, time, and notes."""
    db.create_user("user1@example.com", "User One", "Pass12345")
    uid = db.get_user_id("user1@example.com", "Pass12345")

    custom_dt = datetime(2025, 6, 15, 14, 30, 0)
    tx_id = tx.add_transaction(
        user_id=uid,
        transaction_type="Expense",
        category="Food",
        amount=450.0,
        transaction_datetime=custom_dt,
        note="Cafe lunch",
        account="HDFC Bank"
    )
    assert tx_id > 0

    records = tx.get_transactions(uid)
    assert len(records) == 1
    t = records[0]
    assert t["Category"] == "Food"
    assert t["Amount"] == 450.0
    assert "2025-06-15" in str(t["Date"])
    assert t["Note"] == "Cafe lunch"
    assert t["Account"] == "HDFC Bank"


def test_budget_management_and_validation(test_db):
    """Test category budget setting, overview, and proactive warning limits."""
    db.create_user("budget_user@example.com", "Budget User", "Pass12345")
    uid = db.get_user_id("budget_user@example.com", "Pass12345")

    # Set monthly budget for Food in November 2026: ₹5,000
    bm.set_budget(user_id=uid, category="Food", month=11, year=2026, amount=5000.0)

    # 1. When no expenses yet, check within budget
    check1 = bm.check_budget_limit(uid, "Food", 2000.0, datetime(2026, 11, 5, 10, 0, 0))
    assert check1["has_budget"] is True
    assert check1["exceeded"] is False
    assert check1["budget_amount"] == 5000.0

    # Add expense of ₹4,500
    tx.add_transaction(
        user_id=uid,
        transaction_type="Expense",
        category="Food",
        amount=4500.0,
        transaction_datetime=datetime(2026, 11, 5, 12, 0, 0)
    )

    # 2. Check overview: spent 4500, remaining 500, util 90% -> Near Budget Limit
    overview = bm.get_budget_overview(uid, month=11, year=2026)
    assert len(overview) == 1
    row = overview.iloc[0]
    assert row["Category"] == "Food"
    assert row["Monthly Budget"] == 5000.0
    assert row["Amount Spent"] == 4500.0
    assert row["Remaining Budget"] == 500.0
    assert row["Utilization (%)"] == 90.0
    assert row["Status"] == "Near Budget Limit"

    # 3. New expense of ₹1,000 would push total to ₹5,500 (exceeds by ₹500)
    check2 = bm.check_budget_limit(uid, "Food", 1000.0, datetime(2026, 11, 10, 18, 0, 0))
    assert check2["has_budget"] is True
    assert check2["exceeded"] is True
    assert check2["exceeded_by"] == 500.0
    assert "Budget Limit Exceeded!" in check2["warning_message"]
    assert "₹5,000.00" in check2["warning_message"]
    assert "₹4,500.00" in check2["warning_message"]
    assert "₹500.00" in check2["warning_message"]

    # 4. Income transactions are NOT restricted or counted toward expense budgets
    income_check = bm.check_budget_limit(uid, "Salary", 50000.0, datetime(2026, 11, 1, 10, 0, 0))
    assert income_check["has_budget"] is False

    # 5. Historical months do not collide
    hist_overview = bm.get_budget_overview(uid, month=10, year=2026)
    assert hist_overview.empty


def test_delete_transaction_updates_budget_and_analytics(test_db):
    """Deleting a transaction must immediately recalculate remaining budget and spending."""
    db.create_user("del_user@example.com", "Delete User", "Pass12345")
    uid = db.get_user_id("del_user@example.com", "Pass12345")

    bm.set_budget(uid, "Apparel", 8, 2026, 3000.0)

    tx_id = tx.add_transaction(uid, "Expense", "Apparel", 2500.0, datetime(2026, 8, 12, 11, 0, 0))
    spent_before = bm.get_category_monthly_spent(uid, "Apparel", 8, 2026)
    assert spent_before == 2500.0

    # Delete transaction
    deleted = tx.delete_transaction(uid, tx_id)
    assert deleted is True

    spent_after = bm.get_category_monthly_spent(uid, "Apparel", 8, 2026)
    assert spent_after == 0.0


def test_pdf_report_generation_with_user_name_and_budget(test_db):
    """Test generating a monthly summary and compiling a valid PDF report."""
    db.create_user("pdf_user@example.com", "Sujniwala Hasnen", "Pass12345")
    uid = db.get_user_id("pdf_user@example.com", "Pass12345")

    tx.add_transaction(uid, "Income", "Salary", 40000.0, datetime(2026, 5, 1, 9, 0, 0))
    tx.add_transaction(uid, "Expense", "Food", 3500.0, datetime(2026, 5, 10, 13, 0, 0))
    bm.set_budget(uid, "Food", 5, 2026, 5000.0)

    summary = generate_monthly_summary(uid, 2026, 5)
    assert summary["user_name"] == "Sujniwala Hasnen"
    assert summary["income"] == 40000.0
    assert summary["expense"] == 3500.0
    assert summary["savings"] == 36500.0
    assert "budget_overview" in summary
    assert not summary["budget_overview"].empty

    pdf_bytes = generate_monthly_pdf(summary)
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 1000
    assert pdf_bytes.startswith(b"%PDF")
