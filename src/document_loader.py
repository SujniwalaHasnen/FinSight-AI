"""Import and normalize transaction files before persisting them."""
import numpy as np
import pandas as pd


def _first_present(frame, names):
    for name in names:
        if name in frame.columns:
            return frame[name]
    return pd.Series([None] * len(frame), index=frame.index)


def load_data(file):
    """Read CSV/XLSX robustly, including duplicate headers in bank exports."""
    file.seek(0)
    if file.name.lower().endswith(".csv"):
        data = pd.read_csv(file, encoding="utf-8-sig")
    elif file.name.lower().endswith((".xlsx", ".xls")):
        data = pd.read_excel(file)
    else:
        raise ValueError("Unsupported file. Please upload CSV or Excel (.xlsx/.xls).")

    # pandas mangles duplicate headers as Account.1 / Note.1. Prefer the
    # first meaningful account field and the first available note field.
    data.columns = [str(c).strip() for c in data.columns]
    required = {"Date", "Amount", "Category", "Income/Expense"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError("Missing required column(s): " + ", ".join(sorted(missing)))

    normalized = pd.DataFrame(index=data.index)
    normalized["Date"] = pd.to_datetime(data["Date"], errors="coerce", dayfirst=False)
    normalized["Amount"] = pd.to_numeric(data["Amount"].astype(str).str.replace(",", "", regex=False), errors="coerce")
    normalized["Category"] = data["Category"].astype("string").str.strip()
    allowed_categories = ["Food", "Other", "Transportation", "Social Life", "Household", "Apparel", "Education", "Salary", "Allowance", "Self-development", "Beauty", "Gift", "Petty cash"]
    category_lookup = {value.casefold(): value for value in allowed_categories}
    normalized["Category"] = normalized["Category"].map(lambda value: category_lookup.get(str(value).strip().casefold(), "Other"))
    normalized["Income/Expense"] = data["Income/Expense"].astype("string").str.strip().str.title()
    normalized["Account"] = _first_present(data, ["Account", "Account.1"]).astype("string").str.strip()
    normalized["Note"] = _first_present(data, ["Note", "Note.1", "Subcategory"]).astype("string").str.strip()

    normalized = normalized.dropna(subset=["Date", "Amount", "Category"])
    normalized = normalized[normalized["Income/Expense"].isin(["Income", "Expense"])]
    normalized = normalized[normalized["Amount"].ge(0)].copy()
    if normalized.empty:
        raise ValueError("No valid transactions found. Check Date, Amount, Category and Income/Expense columns.")
    normalized["Category"] = normalized["Category"].replace({"<NA>": "Other", "": "Other"})
    normalized["Account"] = normalized["Account"].fillna("").replace("<NA>", "")
    normalized["Note"] = normalized["Note"].fillna("").replace("<NA>", "")
    return normalized.reset_index(drop=True)


def Feature_engineering(Data):
    """Feature engineering is performed on the supplied SQLite history frame."""
    from ml.isolation_tree import build_features
    return build_features(Data)


def preprocing_data(Data):
    """Backward-compatible preprocessing API."""
    from ml.isolation_tree import make_preprocessor, build_features
    X, df, expense_df = build_features(Data)
    return make_preprocessor(), df, expense_df, X
