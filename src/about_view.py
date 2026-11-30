"""About Page for FinSight AI - Mission, Architecture & Feature Guide."""
import streamlit as st
from src.ui_theme import render_header


def render_about_view(user_name: str = None):
    """Render the comprehensive, professional About FinSight AI page."""
    render_header(
        title="About FinSight AI",
        subtitle="AI-Powered Personal Finance Management, Anomaly Detection & Financial Intelligence",
        user_name=user_name
    )

    # Overview Banner
    st.markdown("""
    <div style="background: white; border: 1px solid #E2E8F0; border-radius: 14px; padding: 24px; margin-bottom: 24px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
        <h3 style="color: #0F172A; margin-top: 0; font-size: 20px; font-weight: 700;">Overview</h3>
        <p style="font-size: 15px; line-height: 1.6; color: #334155;">
            <strong>FinSight AI</strong> is an AI-powered Personal Finance Assistant designed to help individuals understand, monitor, and manage their personal finances more effectively.
        </p>
        <p style="font-size: 15px; line-height: 1.6; color: #334155;">
            Managing personal finances manually can make it difficult to track expenses, understand spending habits, identify unusual transactions, and maintain monthly budgets. FinSight AI simplifies this process by combining structured financial data management, Machine Learning, data analytics, and Generative AI in a single interactive application.
        </p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.markdown("""
        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 14px; padding: 22px; height: 100%; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
            <h3 style="color: #1E3A8A; margin-top: 0; font-size: 18px; font-weight: 700;">🎯 Our Objectives</h3>
            <ul style="color: #334155; line-height: 1.8; font-size: 14px; padding-left: 20px;">
                <li><strong>Simplify Management:</strong> Seamless personal expense and income tracking with date, time, and category classification.</li>
                <li><strong>Meaningful Insights:</strong> Provide instant clarity on monthly net savings, spending velocity, and category allocations.</li>
                <li><strong>Anomaly Detection:</strong> Screen unusual expenses through explainable statistical benchmarks and Isolation Forest models.</li>
                <li><strong>Budget Discipline:</strong> Prevent overspending with real-time proactive warnings before exceeding monthly category budgets.</li>
                <li><strong>Clarity Through Data:</strong> Present interactive charts, month-over-month comparisons, and downloadable statements.</li>
                <li><strong>AI-Powered Interface:</strong> Answer financial queries in natural language grounded strictly in verified SQLite records.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 14px; padding: 22px; height: 100%; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
            <h3 style="color: #1E3A8A; margin-top: 0; font-size: 18px; font-weight: 700;">⚡ How It Works</h3>
            <ol style="color: #334155; line-height: 1.8; font-size: 14px; padding-left: 20px;">
                <li><strong>Authentication:</strong> The user registers or signs in with encrypted credentials.</li>
                <li><strong>Transaction Ingestion:</strong> The user manages manual entries or imports CSV/Excel statements idempotently.</li>
                <li><strong>Persistent Storage:</strong> All records are securely isolated in a local SQLite database by user ID.</li>
                <li><strong>Intelligence Engine:</strong> Machine Learning and IQR statistical rules process historical records.</li>
                <li><strong>Visual Analytics:</strong> Interactive dashboards display financial summaries and spending trends.</li>
                <li><strong>Budget Monitoring:</strong> Proactive checks ensure category budgets are maintained throughout the month.</li>
                <li><strong>AI Assistant:</strong> The Gemini agent answers financial questions using verified data tools.</li>
                <li><strong>Reporting:</strong> The system compiles official monthly PDF statements.</li>
            </ol>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)

    # Key Features Grid
    st.markdown("### 🌟 Key Platform Features")
    f_col1, f_col2, f_col3, f_col4 = st.columns(4)

    with f_col1:
        st.markdown("""
        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px; margin-bottom: 16px;">
            <div style="font-weight: 700; color: #1E3A8A; margin-bottom: 6px;">1. Personal Dashboard</div>
            <div style="font-size: 13px; color: #64748B;">Comprehensive view of income, expenses, net balance, monthly metrics, and recent activity.</div>
        </div>
        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px;">
            <div style="font-weight: 700; color: #1E3A8A; margin-bottom: 6px;">5. Budget Management</div>
            <div style="font-size: 13px; color: #64748B;">Configure monthly category budgets and receive real-time warnings before transactions exceed limits.</div>
        </div>
        """, unsafe_allow_html=True)

    with f_col2:
        st.markdown("""
        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px; margin-bottom: 16px;">
            <div style="font-weight: 700; color: #1E3A8A; margin-bottom: 6px;">2. Wealth Management</div>
            <div style="font-size: 13px; color: #64748B;">Record transactions with precise date, time, category, and notes. Filter, search, and delete records safely.</div>
        </div>
        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px;">
            <div style="font-weight: 700; color: #1E3A8A; margin-bottom: 6px;">6. Financial Analytics</div>
            <div style="font-size: 13px; color: #64748B;">Interactive Plotly charts for monthly income vs expense, category breakdowns, and spending trends.</div>
        </div>
        """, unsafe_allow_html=True)

    with f_col3:
        st.markdown("""
        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px; margin-bottom: 16px;">
            <div style="font-weight: 700; color: #1E3A8A; margin-bottom: 6px;">3. Auto-Categorization</div>
            <div style="font-size: 13px; color: #64748B;">Standardized mapping and normalization of transaction inputs into recognized personal finance categories.</div>
        </div>
        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px;">
            <div style="font-weight: 700; color: #1E3A8A; margin-bottom: 6px;">7. AI Financial Assistant</div>
            <div style="font-size: 13px; color: #64748B;">Grounded in Google Gemini API with SQL tooling to answer queries about spending patterns and anomalies.</div>
        </div>
        """, unsafe_allow_html=True)

    with f_col4:
        st.markdown("""
        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px; margin-bottom: 16px;">
            <div style="font-weight: 700; color: #1E3A8A; margin-bottom: 6px;">4. Anomaly Detection</div>
            <div style="font-size: 13px; color: #64748B;">Hybrid screening: statistical IQR fence checks, monthly spike rules, and Isolation Forest ML models.</div>
        </div>
        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px;">
            <div style="font-weight: 700; color: #1E3A8A; margin-bottom: 6px;">8. Monthly PDF Reports</div>
            <div style="font-size: 13px; color: #64748B;">Export structured PDF reports formatted with tables, charts, budget summaries, and transaction ledgers.</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)

    # Technology Stack
    st.markdown("### 🛠️ Technology Stack")
    t1, t2, t3, t4 = st.columns(4)
    t1.markdown("""
    - **Language:** Python
    - **UI Framework:** Streamlit
    - **Database:** SQLite
    """)
    t2.markdown("""
    - **Data Processing:** Pandas, NumPy
    - **Machine Learning:** Scikit-learn
    - **Anomaly Detection:** Isolation Forest & IQR
    """)
    t3.markdown("""
    - **AI Integration:** Google Gemini API
    - **Agent Framework:** LangChain & LangGraph
    - **Security:** SHA-256 Hashing
    """)
    t4.markdown("""
    - **Visualizations:** Plotly & Matplotlib
    - **PDF Generation:** ReportLab
    - **Validation:** Pytest
    """)

    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)

    # Vision & Disclaimer
    st.markdown("""
    <div style="background: #F1F5F9; border-left: 4px solid #1E3A8A; border-radius: 8px; padding: 16px 20px; margin-bottom: 20px;">
        <h4 style="margin: 0 0 6px 0; color: #0F172A; font-size: 16px; font-weight: 700;">Our Vision</h4>
        <p style="margin: 0; font-size: 14px; color: #475569; line-height: 1.6;">
            Our goal is to make personal financial management more accessible, understandable, and data-driven by bringing together traditional financial tracking and modern AI/ML technologies.
        </p>
    </div>

    <div style="background: #FFFBEB; border-left: 4px solid #F59E0B; border-radius: 8px; padding: 16px 20px;">
        <h4 style="margin: 0 0 6px 0; color: #92400E; font-size: 15px; font-weight: 700;">⚠️ Important Disclaimer</h4>
        <p style="margin: 0; font-size: 13.5px; color: #B45309; line-height: 1.5;">
            FinSight AI is an educational and analytical personal finance application. Its outputs are intended to support financial awareness and should not be considered regulated financial advice. Anomaly flags are statistical review prompts, not proof of error or fraud.
        </p>
    </div>
    """, unsafe_allow_html=True)
