"""Gemini assistant grounded in a compact summary of the user's own data."""
import os
import pandas as pd


def build_finance_context(data):
    df = data.copy()
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0)
    df["Income/Expense"] = df["Income/Expense"].astype(str).str.title()
    expenses = df[df["Income/Expense"] == "Expense"]
    income = df[df["Income/Expense"] == "Income"]
    category = expenses.groupby("Category")["Amount"].sum().sort_values(ascending=False)
    monthly = expenses.groupby(expenses["Date"].dt.to_period("M"))["Amount"].sum()
    return "\n".join([
        f"Transactions available: {len(df)}",
        f"Total income: ₹{income.Amount.sum():.2f}",
        f"Total expenses: ₹{expenses.Amount.sum():.2f}",
        f"Net balance (income minus expenses): ₹{income.Amount.sum()-expenses.Amount.sum():.2f}",
        "Expense by category: " + (category.to_dict().__str__() if not category.empty else "No expense records"),
        "Expense by month: " + (monthly.astype(float).to_dict().__str__() if not monthly.empty else "No monthly records"),
        "Recent transactions: " + df.tail(15)[["Date", "Income/Expense", "Category", "Amount"]].to_json(orient="records", date_format="iso"),
    ])


def answer_question(question, data):
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        return ("Gemini API key is not configured. Add your key to the `.env` file as "
                "`GEMINI_API_KEY=your_key`, then restart the app.\n\n"
                "I can still show the dashboard totals and charts without the API key.")
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        prompt = f"""You are FinSight AI, a careful personal finance assistant.
Answer the user's question using ONLY the transaction context below. If the data does not contain the answer, say so. Use INR (₹), explain calculations simply, and never claim an unusual transaction is fraud. This is educational information, not regulated financial advice.

TRANSACTION CONTEXT:
{build_finance_context(data)}

USER QUESTION: {question}
"""
        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        return response.text or "Gemini returned an empty response. Please try again."
    except Exception as exc:
        return f"I could not contact Gemini. Check your API key and internet connection. Details: {type(exc).__name__}: {exc}"
