from io import BytesIO
import pandas as pd

from src.document_loader import load_data
from ml.isolation_tree import Display_unusual_transactions
from database import database as db


class Upload(BytesIO):
    name = "transactions.csv"


def test_date_is_parsed_and_duplicate_headers_are_normalized():
    raw = (b"Date,Account,Category,Note,Income/Expense,Note,Amount,Account\n"
           b"3/2/2022 10:11,CUB,Food,Brownie,Expense,,50,50\n")
    frame = load_data(Upload(raw))
    assert pd.api.types.is_datetime64_any_dtype(frame["Date"])
    assert frame.loc[0, "Account"] == "CUB"
    assert frame.loc[0, "Note"] == "Brownie"


def test_detector_returns_combined_fields():
    frame = pd.DataFrame({
        "Date": pd.date_range("2026-01-01", periods=12),
        "Amount": [100, 110, 120, 130, 140, 150, 160, 170, 180, 190, 200, 5000],
        "Category": ["Food"] * 12,
        "Income/Expense": ["Expense"] * 12,
        "Account": ["Bank"] * 12,
    })
    analysed, unusual = Display_unusual_transactions(frame)
    assert "Rule_Based_Unusual" in analysed
    assert "Isolation_Forest_Unusual" in analysed
    assert "Detection_Method" in unusual
    assert not unusual.empty


def test_import_appends_and_same_file_hash_is_idempotent(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.create_tables()
    db.create_user("test@example.com", "Test", "password123")
    user_id = db.get_user_id("test@example.com", "password123")
    frame = pd.DataFrame({
        "Date": [pd.Timestamp("2026-01-01")], "Amount": [125],
        "Category": ["Food"], "Income/Expense": ["Expense"],
        "Account": ["Bank"], "Note": ["Lunch"]
    })
    # Two identical rows in one statement can be two separate real purchases.
    duplicated_frame = pd.concat([frame, frame], ignore_index=True)
    first = db.save_transactions(duplicated_frame, user_id, "same-hash", "jan.csv")
    second = db.save_transactions(duplicated_frame, user_id, "same-hash", "jan.csv")
    assert first["inserted"] == 2
    assert second["already_uploaded"] is True
    assert len(db.get_data(user_id)) == 2
