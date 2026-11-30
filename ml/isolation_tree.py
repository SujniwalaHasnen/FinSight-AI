"""Combined rule-based + Isolation Forest transaction anomaly detection."""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

NUMERIC = ["LogAmount", "Hour", "DayOfWeek"]
CATEGORICAL = ["Category", "Account"]


def build_features(data):
    df = data.copy()
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce")
    df = df.dropna(subset=["Date", "Amount"]).copy()
    if "Account" not in df: df["Account"] = ""
    if "Category" not in df: df["Category"] = "Other"
    df["Hour"] = df["Date"].dt.hour
    df["DayOfWeek"] = df["Date"].dt.dayofweek
    df["LogAmount"] = np.log1p(df["Amount"].abs())
    expense_df = df[df["Income/Expense"].astype(str).str.strip().str.lower().eq("expense")].copy()
    X = expense_df[NUMERIC + CATEGORICAL].copy()
    return X, df, expense_df


def make_preprocessor():
    return ColumnTransformer(transformers=[
        ("num", SimpleImputer(strategy="median"), NUMERIC),
        ("cat", Pipeline([("imputer", SimpleImputer(strategy="constant", fill_value="Unknown")),
                          ("encoder", OneHotEncoder(handle_unknown="ignore"))]), CATEGORICAL)
    ])


def _rule_detection(expenses):
    result = expenses.copy()
    result["Rule_Based_Unusual"] = False
    result["Rule_Reason"] = ""
    if result.empty:
        return result
    amounts = result["Amount"].astype(float)
    reasons = pd.Series("", index=result.index, dtype=object)
    if len(result) >= 4:
        q1, q3 = amounts.quantile(.25), amounts.quantile(.75)
        upper = q3 + 1.5 * (q3 - q1)
        mask = amounts > upper
        reasons.loc[mask] = "Amount above global IQR upper fence"
    # Monthly-spend spike rule: compare each month with the previous three
    # calendar months, using only months that precede the month being assessed.
    monthly = result.assign(_Month=result["Date"].dt.to_period("M")).groupby("_Month")["Amount"].sum()
    if len(monthly.index) >= 4:
        first_month, last_month = monthly.index.min(), monthly.index.max()
        complete_months = pd.period_range(first_month, last_month, freq="M")
        monthly = monthly.reindex(complete_months, fill_value=0)
        for position in range(3, len(monthly)):
            current_month = monthly.index[position]
            previous_average = float(monthly.iloc[position-3:position].mean())
            current_total = float(monthly.iloc[position])
            if previous_average > 0 and current_total > 2 * previous_average:
                month_mask = result["Date"].dt.to_period("M").eq(current_month)
                for idx in result.index[month_mask]:
                    note = "Monthly expense total exceeds 2x the previous 3-month average"
                    reasons.loc[idx] = (reasons.loc[idx] + "; " + note).strip("; ")

    # Category-specific rule catches a transaction far above its own category baseline.
    for category, indexes in result.groupby("Category").groups.items():
        vals = amounts.loc[indexes]
        if len(vals) >= 5:
            median = vals.median()
            if median > 0:
                mask = vals > median * 3
                for idx in vals.index[mask]:
                    note = f"Amount over 3x {category} median"
                    reasons.loc[idx] = (reasons.loc[idx] + "; " + note).strip("; ")
    result["Rule_Reason"] = reasons
    result["Rule_Based_Unusual"] = reasons.ne("")
    return result


def detect_transactions(data, contamination=0.05):
    """Run both detectors on the complete SQLite history for one user."""
    X, df, expenses = build_features(data)
    df["Isolation_Forest_Unusual"] = False
    df["Isolation_Score"] = np.nan
    df["Rule_Based_Unusual"] = False
    df["Rule_Reason"] = ""
    df["Anomaly_Status"] = "Not Evaluated"
    if expenses.empty:
        return df

    rules = _rule_detection(expenses)
    df.loc[rules.index, "Rule_Based_Unusual"] = rules["Rule_Based_Unusual"]
    df.loc[rules.index, "Rule_Reason"] = rules["Rule_Reason"]
    if len(X) >= 5:
        model = Pipeline([("preprocessor", make_preprocessor()),
                          ("isolation_forest", IsolationForest(n_estimators=200,
                           contamination=contamination, random_state=42))])
        model.fit(X)
        predictions = model.predict(X)
        scores = model.decision_function(X)
        df.loc[expenses.index, "Isolation_Forest_Unusual"] = predictions == -1
        df.loc[expenses.index, "Isolation_Score"] = scores
    df.loc[expenses.index, "Anomaly_Status"] = "Normal"
    combined = df["Rule_Based_Unusual"] | df["Isolation_Forest_Unusual"]
    df.loc[combined, "Anomaly_Status"] = "Unusual"
    df.loc[df.index.intersection(rules.index[rules["Rule_Based_Unusual"]]), "Anomaly_Status"] = "Unusual"
    income = df["Income/Expense"].astype(str).str.strip().str.lower().eq("income")
    df.loc[income, "Anomaly_Status"] = "Income - Not Evaluated"
    df["Detection_Method"] = ""
    df.loc[df["Rule_Based_Unusual"], "Detection_Method"] = "Rule-based"
    df.loc[df["Isolation_Forest_Unusual"], "Detection_Method"] = df.loc[df["Isolation_Forest_Unusual"], "Detection_Method"].apply(
        lambda x: "Isolation Forest" if not x else x + " + Isolation Forest")
    return df


def train_model(Data):
    X, df, expense_df = build_features(Data)
    model = Pipeline([("preprocessor", make_preprocessor()),
                      ("isolation_forest", IsolationForest(n_estimators=200, contamination=0.05, random_state=42))])
    if len(X) >= 5:
        model.fit(X)
    return model, df, expense_df, X


def Detect_unusual_transactions(Data):
    return detect_transactions(Data)


def Display_unusual_transactions(Data):
    df = detect_transactions(Data)
    anomalies = df[df["Anomaly_Status"].eq("Unusual")].copy()
    columns = [c for c in ["Date", "Category", "Amount", "Account", "Rule_Reason", "Isolation_Score", "Detection_Method", "Anomaly_Status"] if c in anomalies]
    return df, anomalies[columns].sort_values("Isolation_Score", na_position="last")
