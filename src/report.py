from io import BytesIO
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak, KeepTogether
)


PAGE_WIDTH, PAGE_HEIGHT = A4
LEFT_MARGIN = 18 * mm
RIGHT_MARGIN = 18 * mm
CONTENT_WIDTH = PAGE_WIDTH - LEFT_MARGIN - RIGHT_MARGIN


def format_amount(amount):
    try:
        return f"Rs. {float(amount):,.2f}"
    except (TypeError, ValueError):
        return "Rs. 0.00"


def _chart_buffer(fig):
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=170, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def create_monthly_chart(summary):
    income = float(summary.get("income", 0) or 0)
    expense = float(summary.get("expense", 0) or 0)
    fig, ax = plt.subplots(figsize=(7, 2.65))
    bars = ax.bar(["Income", "Expense"], [income, expense],
                  color=["#16A34A", "#EF4444"], width=0.48)
    ax.set_title("Monthly Income vs Expense", fontsize=12, fontweight="bold", pad=9)
    ax.set_ylabel("Amount (Rs.)", fontsize=9)
    ax.tick_params(axis="both", labelsize=8)
    ax.grid(axis="y", alpha=0.22)
    ax.set_axisbelow(True)
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in (income, expense)],
                 padding=3, fontsize=8)
    fig.tight_layout()
    return _chart_buffer(fig)


def create_category_chart(summary):
    category_df = summary.get("category_summary", pd.DataFrame())
    if category_df is None or category_df.empty:
        return None
    chart_df = category_df.sort_values("Amount", ascending=True).tail(8)
    height = max(2.4, min(3.4, 0.38 * len(chart_df) + 0.8))
    fig, ax = plt.subplots(figsize=(7, height))
    bars = ax.barh(chart_df["Category"].astype(str), chart_df["Amount"],
                   color="#3B82F6", height=0.58)
    ax.set_title("Category-wise Expense Distribution", fontsize=12,
                 fontweight="bold", pad=9)
    ax.set_xlabel("Expense (Rs.)", fontsize=9)
    ax.tick_params(axis="both", labelsize=8)
    ax.grid(axis="x", alpha=0.22)
    ax.set_axisbelow(True)
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in chart_df["Amount"]],
                 padding=3, fontsize=8)
    fig.tight_layout()
    return _chart_buffer(fig)


def add_page_number(canvas, document):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(LEFT_MARGIN, 11 * mm, "FinSight AI | Personal Finance Report")
    canvas.drawRightString(PAGE_WIDTH - RIGHT_MARGIN, 11 * mm,
                           f"Page {document.page}")
    canvas.setStrokeColor(colors.HexColor("#E2E8F0"))
    canvas.setLineWidth(0.5)
    canvas.line(LEFT_MARGIN, 15 * mm, PAGE_WIDTH - RIGHT_MARGIN, 15 * mm)
    canvas.restoreState()


def _make_table(data, widths, header_color="#1E3A8A", font_size=8.5,
                right_align_cols=(), cell_padding=5):
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_color)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("LEADING", (0, 0), (-1, -1), font_size + 2),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F1F5F9")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), cell_padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), cell_padding),
    ]
    for col in right_align_cols:
        commands.append(("ALIGN", (col, 1), (col, -1), "RIGHT"))
    table.setStyle(TableStyle(commands))
    return table


def generate_monthly_pdf(summary):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=RIGHT_MARGIN, leftMargin=LEFT_MARGIN,
        topMargin=15 * mm, bottomMargin=21 * mm,
        title=f"FinSight AI Monthly Report - {summary.get('month_label', '')}",
        author="FinSight AI",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=21, leading=24, alignment=TA_CENTER,
        textColor=colors.HexColor("#1E3A8A"), spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle", parent=styles["Normal"], fontSize=10,
        leading=13, alignment=TA_CENTER, textColor=colors.HexColor("#64748B"),
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "SectionHeading", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=12, leading=15, textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=8, spaceAfter=5, keepWithNext=True,
    )
    normal_style = ParagraphStyle(
        "ReportNormal", parent=styles["Normal"], fontSize=8.5, leading=11,
        spaceAfter=3,
    )
    small_style = ParagraphStyle(
        "ReportSmall", parent=normal_style, fontSize=7.5, leading=9.5,
    )

    story = [
        Paragraph("FinSight AI", title_style),
        Paragraph("Monthly Financial Report", subtitle_style),
        Paragraph(f"<b>Prepared for:</b> {escape(str(summary.get('user_name', 'User')))}", normal_style),
        Paragraph(f"<b>Report Period:</b> {escape(str(summary.get('month_label', '')))}", normal_style),
        Paragraph(f"<b>Transactions:</b> {int(summary.get('transaction_count', 0))}", normal_style),
        Spacer(1, 5),
        Paragraph("1. Financial Overview", section_style),
    ]

    summary_data = [
        ["Metric", "Amount"],
        ["Total Income", format_amount(summary.get("income", 0))],
        ["Total Expense", format_amount(summary.get("expense", 0))],
        ["Net Savings", format_amount(summary.get("savings", 0))],
        ["Savings Rate", f"{float(summary.get('savings_rate', 0)):.2f}%"],
    ]
    story.append(_make_table(summary_data, [CONTENT_WIDTH * 0.57, CONTENT_WIDTH * 0.43],
                             font_size=8.5, right_align_cols=(1,)))
    story += [
        Paragraph("2. Income vs Expense", section_style),
        Image(create_monthly_chart(summary), width=CONTENT_WIDTH, height=CONTENT_WIDTH * 2.65 / 7),
        Paragraph("3. Category-wise Expense Analysis", section_style),
    ]

    category_chart = create_category_chart(summary)
    if category_chart is not None:
        # Keep the heading and its chart together to prevent orphan headings.
        story.append(Image(category_chart, width=CONTENT_WIDTH,
                           height=min(72 * mm, CONTENT_WIDTH * 3.4 / 7)))
    else:
        story.append(Paragraph("No expense category data is available for this month.", normal_style))

    # Page 2: readable summaries and anomaly table.
    story.append(PageBreak())
    story.append(Paragraph("4. Top Spending Categories", section_style))
    top_df = summary.get("top_categories", pd.DataFrame())
    if top_df is not None and not top_df.empty:
        top_data = [["Category", "Total Expense"]]
        for _, row in top_df.iterrows():
            top_data.append([escape(str(row["Category"])), format_amount(row["Amount"])])
        story.append(_make_table(top_data, [CONTENT_WIDTH * 0.58, CONTENT_WIDTH * 0.42],
                                 header_color="#334155", right_align_cols=(1,)))
    else:
        story.append(Paragraph("No expense categories are available.", normal_style))

    # Optional Monthly Budget Performance table
    b_df = summary.get("budget_overview", pd.DataFrame())
    if b_df is not None and not b_df.empty:
        story.append(Spacer(1, 4))
        story.append(Paragraph("5. Monthly Budget vs Actual Spending", section_style))
        b_data = [["Category", "Budget", "Spent", "Utilization", "Status"]]
        for _, b_row in b_df.iterrows():
            b_data.append([
                escape(str(b_row["Category"])),
                format_amount(b_row["Monthly Budget"]),
                format_amount(b_row["Amount Spent"]),
                f"{float(b_row['Utilization (%)']):.1f}%",
                escape(str(b_row["Status"]))
            ])
        story.append(_make_table(
            b_data,
            [CONTENT_WIDTH * 0.28, CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.14, CONTENT_WIDTH * 0.14],
            header_color="#1E3A8A", font_size=7.5, right_align_cols=(1, 2, 3),
        ))

    story.append(Paragraph("6. Potentially Unusual Transactions", section_style))
    story.append(Paragraph(
        "Detection combines explainable rule-based checks and Isolation Forest. "
        "A flag is a review prompt, not proof of fraud or an error.", small_style
    ))
    unusual_df = summary.get("unusual_expenses", pd.DataFrame())
    if unusual_df is not None and not unusual_df.empty:
        unusual_data = [["Date", "Category", "Amount", "Detection"]]
        for _, row in unusual_df.iterrows():
            dt = pd.to_datetime(row.get("Date"), errors="coerce")
            date_text = dt.strftime("%d-%m-%Y") if pd.notna(dt) else str(row.get("Date", ""))
            unusual_data.append([
                date_text, escape(str(row.get("Category", ""))),
                format_amount(row.get("Amount", 0)),
                escape(str(row.get("Detection_Method", "Combined"))),
            ])
        story.append(_make_table(
            unusual_data,
            [27 * mm, 38 * mm, 37 * mm, CONTENT_WIDTH - 102 * mm],
            header_color="#B45309", font_size=7.5, right_align_cols=(2,),
        ))
    else:
        story.append(Paragraph(
            "No potentially unusual expenses were detected by the rule-based checks or Isolation Forest.",
            normal_style
        ))

    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "<b>Disclaimer:</b> This report is generated from the transactions recorded "
        "in FinSight AI. Potentially unusual expenses are statistical indicators, "
        "not confirmed errors or fraud. This report is for informational purposes "
        "only and is not regulated financial advice.",
        small_style,
    ))

    # Page 3 onward: full-width transaction ledger with repeated headers.
    story.append(PageBreak())
    story.append(Paragraph("7. Detailed Transaction Ledger", section_style))
    transactions = summary.get("transactions", pd.DataFrame())
    if transactions is not None and not transactions.empty:
        transaction_data = [["Date", "Type", "Category", "Amount"]]
        for _, row in transactions.iterrows():
            dt = pd.to_datetime(row.get("Date"), errors="coerce")
            date_text = dt.strftime("%d-%m-%Y") if pd.notna(dt) else str(row.get("Date", ""))
            transaction_data.append([
                date_text,
                escape(str(row.get("Income/Expense", ""))),
                escape(str(row.get("Category", ""))),
                format_amount(row.get("Amount", 0)),
            ])
        story.append(_make_table(
            transaction_data,
            [30 * mm, 31 * mm, 66 * mm, CONTENT_WIDTH - 127 * mm],
            font_size=7.0, right_align_cols=(3,), cell_padding=2.2,
        ))
    else:
        story.append(Paragraph("No transactions found for this month.", normal_style))

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    buffer.seek(0)
    return buffer.getvalue()
