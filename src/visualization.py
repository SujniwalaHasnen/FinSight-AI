
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from database.database import get_connection


# Consistent chart styling
sns.set_theme(style="whitegrid")


def fetch_visualization_data(user_id):
    """
    Fetch only the logged-in user's transactions
    from SQLite database.
    """

    conn = get_connection()

    try:
        query = """
            SELECT
                Id,
                User_id,
                "Income/Expense",
                Category,
                Date,
                Amount
            FROM transactions
            WHERE User_id = ?
            ORDER BY Date ASC
        """

        df = pd.read_sql_query(
            query,
            conn,
            params=(user_id,)
        )

        if df.empty:
            return df

        df["Date"] = pd.to_datetime(
            df["Date"],
            errors="coerce"
        )

        df["Amount"] = pd.to_numeric(
            df["Amount"],
            errors="coerce"
        ).fillna(0)

        df["Income/Expense"] = (
            df["Income/Expense"]
            .astype(str)
            .str.strip()
            .str.title()
        )

        df["Category"] = (
            df["Category"]
            .astype(str)
            .str.strip()
        )

        df = df.dropna(subset=["Date"])

        return df

    finally:
        conn.close()


# -----------------------------------------
# 1. Category Wise Pie Chart
# -----------------------------------------

def category_wise_visualization(df):

    expense_df = df[
        df["Income/Expense"] == "Expense"
    ]

    if expense_df.empty:
        return None

    category_data = (
        expense_df
        .groupby("Category")["Amount"]
        .sum()
        .sort_values(ascending=False)
    )

    fig, ax = plt.subplots(figsize=(8, 8))

    ax.pie(
        category_data,
        labels=category_data.index,
        autopct="%1.1f%%",
        startangle=90,
        pctdistance=0.75,
        wedgeprops={
            "edgecolor": "white",
            "linewidth": 2
        }
    )

    ax.set_title(
        "Category-wise Expense Distribution",
        fontsize=14,
        fontweight="bold",
        pad=20
    )

    ax.legend(loc="best")
    return fig


# -----------------------------------------
# 2. Monthly Income vs Expense Bar Chart
# -----------------------------------------

def month_wise_visualization(df):

    if df.empty:
        return None

    monthly_data = df.copy()

    monthly_data["Month"] = (
        monthly_data["Date"].dt.to_period("M")
    )

    monthly_summary = (
        monthly_data
        .pivot_table(
            index="Month",
            columns="Income/Expense",
            values="Amount",
            aggfunc="sum",
            fill_value=0
        )
    )

    # Ensure both columns always exist
    for column in ["Income", "Expense"]:
        if column not in monthly_summary.columns:
            monthly_summary[column] = 0

    monthly_summary = monthly_summary[
        ["Income", "Expense"]
    ]

    monthly_summary.index = (
        monthly_summary.index.astype(str)
    )

    fig, ax = plt.subplots(figsize=(9, 5))

    monthly_summary.plot(
        kind="bar",
        ax=ax,
        width=0.75,
        color=["#16A34A", "#EF4444"],
        edgecolor="white"
    )

    ax.set_title(
        "Monthly Income vs Expense",
        fontsize=14,
        fontweight="bold",
        pad=20
    )

    ax.set_xlabel("Month")
    ax.set_ylabel("Amount (₹)")

    ax.legend(
        ["Income", "Expense"],
        title="Transaction Type"
    )

    ax.tick_params(
        axis="x",
        rotation=35
    )

    ax.grid(
        axis="y",
        alpha=0.3
    )

    ax.set_axisbelow(True)

    fig.tight_layout()

    return fig


# -----------------------------------------
# 3. Highest Spending Category Bar Chart
# -----------------------------------------

def highest_spending_visualization(df):

    expense_df = df[
        df["Income/Expense"] == "Expense"
    ]

    if expense_df.empty:
        return None

    category_data = (
        expense_df
        .groupby("Category")["Amount"]
        .sum()
        .sort_values(ascending=True)
    )

    fig, ax = plt.subplots(figsize=(8, 5))

    bars = ax.barh(
        category_data.index,
        category_data.values,
        color="#3B82F6",
        edgecolor="white"
    )

    ax.set_title(
        "Highest Spending Categories",
        fontsize=14,
        fontweight="bold",
        pad=20
    )

    ax.set_xlabel("Total Expense (₹)")
    ax.set_ylabel("Category")

    # Show amount beside each bar
    ax.bar_label(
        bars,
        labels=[
            f"₹{value:,.0f}"
            for value in category_data.values
        ],
        padding=5
    )

    ax.grid(
        axis="x",
        alpha=0.3
    )

    ax.set_axisbelow(True)

    fig.tight_layout()

    return fig


# -----------------------------------------
# 4. Interactive Plotly Visualizations & Budget Analytics
# -----------------------------------------

def plotly_monthly_income_vs_expense(df):
    """Interactive monthly income vs expense comparison."""
    import plotly.graph_objects as go
    if df.empty:
        return None

    monthly_data = df.copy()
    monthly_data["Month"] = monthly_data["Date"].dt.to_period("M").astype(str)
    summary = monthly_data.pivot_table(
        index="Month", columns="Income/Expense", values="Amount",
        aggfunc="sum", fill_value=0
    )
    for col in ["Income", "Expense"]:
        if col not in summary.columns:
            summary[col] = 0

    months = list(summary.index)
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=months, y=summary["Income"], name="Income",
        marker_color="#10B981", text=[f"₹{v:,.0f}" for v in summary["Income"]],
        textposition="auto"
    ))
    fig.add_trace(go.Bar(
        x=months, y=summary["Expense"], name="Expense",
        marker_color="#EF4444", text=[f"₹{v:,.0f}" for v in summary["Expense"]],
        textposition="auto"
    ))
    fig.update_layout(
        barmode="group",
        title="Monthly Income vs Expenses",
        xaxis_title="Month",
        yaxis_title="Amount (₹)",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=50, b=30),
        height=380
    )
    return fig


def plotly_category_distribution(df):
    """Interactive expense distribution donut chart."""
    import plotly.express as px
    expenses = df[df["Income/Expense"].eq("Expense")]
    if expenses.empty:
        return None

    cat_data = expenses.groupby("Category")["Amount"].sum().reset_index()
    fig = px.pie(
        cat_data, values="Amount", names="Category",
        hole=0.45,
        title="Category-wise Expense Distribution",
        color_discrete_sequence=px.colors.qualitative.Prism
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=20, r=20, t=50, b=20),
        height=380
    )
    return fig


def plotly_spending_trend(df):
    """Interactive cumulative & daily spending line chart."""
    import plotly.graph_objects as go
    expenses = df[df["Income/Expense"].eq("Expense")].sort_values("Date")
    if expenses.empty:
        return None

    expenses["Day"] = expenses["Date"].dt.date
    daily = expenses.groupby("Day")["Amount"].sum().reset_index()
    daily["Cumulative"] = daily["Amount"].cumsum()

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=daily["Day"], y=daily["Amount"], mode="lines+markers",
        name="Daily Expense", line=dict(color="#3B82F6", width=2)
    ))
    fig.add_trace(go.Scatter(
        x=daily["Day"], y=daily["Cumulative"], mode="lines",
        name="Cumulative Expense", line=dict(color="#6366F1", width=2, dash="dash")
    ))
    fig.update_layout(
        title="Spending Timeline & Trajectory",
        xaxis_title="Date",
        yaxis_title="Amount (₹)",
        template="plotly_white",
        margin=dict(l=20, r=20, t=50, b=20),
        height=350,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    return fig


def plotly_budget_vs_actual(user_id, month, year):
    """Plotly chart comparing configured monthly budget with actual category spending."""
    import plotly.graph_objects as go
    from src.budget_manager import get_budget_overview
    overview = get_budget_overview(user_id, month, year)
    if overview.empty:
        return None

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=overview["Category"], x=overview["Monthly Budget"],
        name="Allocated Budget", orientation="h",
        marker_color="#94A3B8"
    ))
    fig.add_trace(go.Bar(
        y=overview["Category"], x=overview["Amount Spent"],
        name="Actual Spent", orientation="h",
        marker_color="#3B82F6"
    ))
    fig.update_layout(
        barmode="group",
        title=f"Budget vs Actual Spending ({month}/{year})",
        xaxis_title="Amount (₹)",
        yaxis_title="Category",
        template="plotly_white",
        margin=dict(l=20, r=20, t=50, b=20),
        height=max(320, len(overview) * 45),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    return fig

