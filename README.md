# FinSight AI - Personal Finance Assistant & Wealth Intelligence Platform

FinSight AI is a modern, production-grade personal financial management platform built with Streamlit, SQLite, Scikit-learn Machine Learning, Plotly, and Google Gemini Generative AI. It helps individuals track income and expenses with date-time precision, configure monthly category-wise budgets, detect anomalous spending patterns via hybrid statistical and ML screening, explore interactive analytics, consult a conversational AI assistant, and download official monthly PDF statements.

---

## 🌟 Key Features

1. **Authentication & User Management:**
   - Secure login and registration with SHA-256 password hashing.
   - Automatic, seamless migration for legacy plaintext passwords.
   - Strict session isolation ensuring each user only accesses their own financial data.
   - User display name shown across all headers and navigation (no database IDs displayed).

2. **Executive Financial Dashboard:**
   - Real-time financial health snapshot: Total Income, Total Expenses, Net Cash Flow / Balance, and Current Month Spending.
   - Active Monthly Budget utilization progress indicators.
   - Recent transaction activity feed with date, type, category, and notes.
   - Screening for unusual transactions combining explainable IQR rules and Isolation Forest models.
   - Idempotent statement uploader (CSV / Excel) with SHA-256 fingerprint deduplication.

3. **Wealth & Transaction Management:**
   - Record transactions with custom date and time inputs.
   - Categorization across standard finance categories with optional notes and account fields.
   - Search and filter records by category and specific date.
   - Safe transaction deletion with immediate budget and ledger recalculations.

4. **Monthly Category-Wise Budget Management:**
   - Define monthly budget spending caps for individual categories (e.g. Food, Apparel, Transportation).
   - Real-time budget validation when recording new expense transactions.
   - Proactive warnings alerting users if an expense exceeds the allocated monthly budget.
   - Explicit user confirmation workflow preventing accidental budget overspending.
   - Income transactions are never restricted or counted against expense budgets.
   - Category budget tracking categorized into *Within Budget*, *Near Budget Limit*, and *Budget Exceeded*.

5. **Visualizations & Interactive Analytics:**
   - Interactive Plotly visualizations for Monthly Income vs Expenses.
   - Donut charts for Category Expense Distribution.
   - Time-series spending trajectory lines with cumulative expense curves.
   - Budget vs. Actual spending horizontal bar comparisons.
   - Detailed month-over-month (MoM) financial tables with income/expense change metrics.

6. **AI Financial Assistant:**
   - Conversational AI powered by Google Gemini API and LangChain SQL database agent.
   - Grounded strictly in authenticated SQLite transaction records with data privacy isolation.
   - Integrated custom `unusual_transactions` tool for explaining flagged expenses.
   - Graceful local fallback answers when offline or when API keys are not configured.

7. **Monthly PDF Financial Reports:**
   - Generates structured, publication-quality monthly PDF statements using ReportLab.
   - Features executive summaries, category charts, budget performance tables, anomaly logs, and full transaction ledgers.
   - Addressed with the user's full name, period label, and INR currency formatting.

8. **Dedicated About Page:**
   - In-depth guide detailing platform objectives, end-to-end architecture, technology stack, and educational disclaimers.

---

## 🛠️ Technology Stack

- **Language:** Python 3.10+
- **Application Framework:** Streamlit (v1.54.0)
- **Database:** SQLite3 with Foreign Keys & PRAGMA integrity
- **Machine Learning:** Scikit-learn (Isolation Forest), NumPy, Pandas
- **Data Visualizations:** Plotly & Matplotlib / Seaborn
- **AI Integration:** Google Gemini API (`gemini-2.5-flash`), LangChain, LangGraph
- **PDF Generation:** ReportLab
- **Testing:** Pytest

---

## 📂 Project Structure

```text
FinSight-AI/
├── app.py                      # Main application entry point & router
├── requirements.txt            # Project dependencies
├── README.md                   # Complete documentation & guide
├── run_app.bat                 # Windows one-click startup batch script
├── .env.example                # Environment variable template
├── .gitignore                  # Git ignore rules
│
├── .streamlit/
│   └── config.toml             # Streamlit SaaS theme & navigation settings
│
├── database/
│   ├── database.py             # SQLite schema, tables, hashing & user queries
│   ├── transactions.py         # Transaction CRUD with datetime support
│   └── expense_tracker.db      # SQLite persistent database file
│
├── ml/
│   ├── __init__.py
│   └── isolation_tree.py       # Hybrid IQR rule-based + Isolation Forest ML
│
├── pages/
│   ├── 1_loging.py             # Authentication page
│   ├── 2_chatbot.py           # AI Financial Assistant
│   ├── 3_manage_wealth.py      # Wealth & Transaction Management
│   ├── 4_visualization.py      # Visualizations & Analytics
│   ├── 5_report.py             # Monthly PDF Report Generator
│   └── 6_about.py              # About FinSight AI
│
├── src/
│   ├── __init__.py
│   ├── authentication.py       # Session state, login/logout, profile helpers
│   ├── budget_manager.py       # Monthly category budget management & checks
│   ├── dashboard_view.py       # Main dashboard layout & overview metrics
│   ├── wealth_view.py          # Wealth management view & transaction forms
│   ├── analytics_view.py       # Plotly charts & MoM breakdown view
│   ├── chatbot_view.py         # AI assistant conversational interface
│   ├── report_view.py          # Monthly report preview & download view
│   ├── about_view.py           # About page presentation
│   ├── ui_theme.py             # Custom SaaS styling, CSS & components
│   ├── document_loader.py      # CSV / Excel ingestion & normalization
│   ├── report_data.py          # Summary compilation for monthly statements
│   ├── report.py               # ReportLab PDF statement builder
│   ├── system_prompt.py        # System prompt for SQL AI agent
│   ├── visualization.py        # Chart builders (Plotly & Matplotlib)
│   └── ai_assistant.py         # Gemini API client utilities
│
├── Data/
│   └── expense_data_1.csv      # Sample financial transactions dataset
│
└── tests/
    ├── test_core.py            # Core tests (ingestion, ML, database)
    └── test_enhanced.py        # Tests for hashing, datetime, budgets & PDF
```

---

## 🚀 Installation & Local Setup

### 1. Prerequisites
- Python 3.10 or newer installed.
- Git (optional, for version control).

### 2. Clone or Extract Project
Open the project directory in your terminal or VS Code:
```powershell
cd c:\Users\sujni\MY_PROJECTS\ML_PROJECTS\FinSight-AI
```

### 3. Create & Activate Virtual Environment
```powershell
python -m venv .venv
.venv\Scripts\activate
```

If PowerShell restricts script execution, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\activate
```

### 4. Install Dependencies
```powershell
pip install -r requirements.txt
```

---

## 🔑 Environment Configuration

1. Copy `.env.example` to create `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Open `.env` and configure your Google Gemini API key:
   ```text
   GEMINI_API_KEY=your_actual_google_gemini_api_key
   ```
> **Note:** FinSight AI runs seamlessly even without an API key. Dashboard metrics, wealth management, budget tracking, visualizations, and PDF generation function locally without external internet access.

---

## ▶️ Running the Application

### Option A: Quick Launch (Windows)
Double-click `run_app.bat` or run:
```powershell
.\run_app.bat
```

### Option B: Direct Streamlit Launch
```powershell
streamlit run app.py
```

Your browser will automatically open:
```text
http://localhost:8501
```

---

## 🧪 Running Automated Tests

Run the full automated test suite (all 9 unit & integration tests):
```powershell
python -m pytest
```

Expected output:
```text
tests\test_core.py ...                                                   [ 33%]
tests\test_enhanced.py ......                                            [100%]
============================== 9 passed in 3.88s ==============================
```

---

## 📖 How to Use FinSight AI

1. **Sign In or Register:**
   - Unauthenticated users are directed to the login page first.
   - Register a new account or sign in with an existing account.
2. **Explore Dashboard:**
   - Review your total income, total expenses, net savings, and current month spending.
   - Upload any CSV or Excel statement via the statement importer.
3. **Manage Wealth & Set Budgets:**
   - Go to **Wealth Management**.
   - Add new income or expense transactions with exact date and time.
   - Switch to **Monthly Budget Management** to establish category caps (e.g., Food: ₹5,000 for November 2026).
   - If an expense transaction exceeds the active category budget, a clear warning will appear requiring explicit confirmation before recording.
4. **View Visualizations:**
   - Explore interactive Plotly charts, category distribution, and spending trajectories.
   - Compare configured budgets against actual category expenses.
5. **Consult AI Assistant:**
   - Ask questions like *"Which category is highest?"* or *"Show me unusual transactions"*.
6. **Download Monthly Statements:**
   - Select a month and year to generate and download an official PDF report.
7. **Read About Page:**
   - Learn more about the platform's vision, machine learning models, and architecture.

---

## ⚠️ Disclaimer
FinSight AI is an educational and analytical personal finance application. Its outputs are intended to support financial awareness and should not be considered regulated financial advice. Statistical anomaly flags represent review prompts rather than proof of error or fraud.
