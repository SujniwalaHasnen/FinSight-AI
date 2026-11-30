"""Professional UI Theme and Custom Components for FinSight AI."""
import streamlit as st


def apply_custom_css():
    """Inject modern, clean, production-grade SaaS CSS styles."""
    st.markdown("""
    <style>
    /* Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    /* Global Typography */
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }

    /* Page container adjustments */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    /* Hide default Streamlit deploy/menu buttons slightly for clean SaaS feel */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Modern Card Styles */
    .saas-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 22px 24px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -2px rgba(0, 0, 0, 0.05);
        margin-bottom: 20px;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .saas-card:hover {
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.07), 0 4px 6px -4px rgba(0, 0, 0, 0.05);
    }

    /* Metric Cards */
    .metric-container {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .metric-title {
        font-size: 13px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748B;
        margin-bottom: 6px;
    }
    .metric-value {
        font-size: 24px;
        font-weight: 700;
        color: #0F172A;
    }
    .metric-positive {
        color: #059669;
    }
    .metric-negative {
        color: #DC2626;
    }

    /* User Welcome Badge in Header */
    .user-welcome-banner {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
        border-radius: 16px;
        padding: 24px 28px;
        color: #FFFFFF;
        margin-bottom: 24px;
        box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.25);
    }
    .welcome-text-title {
        font-size: 24px;
        font-weight: 700;
        margin: 0;
        color: #FFFFFF;
    }
    .welcome-text-sub {
        font-size: 14px;
        color: #94A3B8;
        margin-top: 4px;
    }
    .user-avatar-pill {
        display: flex;
        align-items: center;
        gap: 12px;
        background: rgba(255, 255, 255, 0.12);
        padding: 8px 16px;
        border-radius: 40px;
        border: 1px solid rgba(255, 255, 255, 0.2);
    }

    /* Sidebar Brand Styling */
    .sidebar-brand-box {
        padding: 12px 8px 20px 8px;
        border-bottom: 1px solid #E2E8F0;
        margin-bottom: 16px;
    }
    .sidebar-brand-title {
        font-size: 20px;
        font-weight: 800;
        color: #0F172A;
        letter-spacing: -0.02em;
        margin: 0;
    }
    .sidebar-brand-tagline {
        font-size: 11px;
        font-weight: 500;
        color: #64748B;
        margin-top: 2px;
    }
    .sidebar-user-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 16px;
    }
    .sidebar-user-name {
        font-size: 14px;
        font-weight: 600;
        color: #0F172A;
    }
    .sidebar-user-email {
        font-size: 12px;
        color: #64748B;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }

    /* Budget Status Badges */
    .badge-within {
        background-color: #DEF7EC;
        color: #03543F;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        display: inline-block;
    }
    .badge-near {
        background-color: #FEF08A;
        color: #854D0E;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        display: inline-block;
    }
    .badge-exceeded {
        background-color: #FDE8E8;
        color: #9B1C1C;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        display: inline-block;
    }
    </style>
    """, unsafe_allow_html=True)


def render_header(title: str, subtitle: str, user_name: str = None):
    """Render consistent, professional page header."""
    apply_custom_css()
    if user_name:
        st.markdown(f"""
        <div class="user-welcome-banner">
            <div>
                <h1 class="welcome-text-title">{title}</h1>
                <div class="welcome-text-sub">{subtitle}</div>
            </div>
            <div class="user-avatar-pill">
                <div style="width: 36px; height: 36px; border-radius: 50%; background: #3B82F6; display: flex; align-items: center; justify-content: center; font-weight: 700; color: white;">
                    {user_name[0].upper() if user_name else 'U'}
                </div>
                <div>
                    <div style="font-size: 13px; font-weight: 600; line-height: 1.2;">Welcome,</div>
                    <div style="font-size: 14px; font-weight: 700; color: #FFFFFF;">{user_name}</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="margin-bottom: 24px;">
            <h1 style="font-size: 28px; font-weight: 800; color: #0F172A; margin-bottom: 6px;">{title}</h1>
            <p style="font-size: 14px; color: #64748B; margin: 0;">{subtitle}</p>
        </div>
        """, unsafe_allow_html=True)


def render_sidebar(user_name: str, user_email: str) -> str:
    """Render consistent modern sidebar with user profile, navigation, and logout."""
    apply_custom_css()
    with st.sidebar:
        st.markdown(f"""
        <div class="sidebar-brand-box">
            <div style="display: flex; align-items: center; gap: 10px;">
                <div style="width: 36px; height: 36px; border-radius: 10px; background: linear-gradient(135deg, #1E3A8A 0%, #3B82F6 100%); display: flex; align-items: center; justify-content: center; color: white; font-size: 18px; font-weight: 800;">
                    Fin
                </div>
                <div>
                    <div class="sidebar-brand-title">FinSight AI</div>
                    <div class="sidebar-brand-tagline">Personal Finance Platform</div>
                </div>
            </div>
        </div>
        <div class="sidebar-user-card">
            <div style="font-size: 11px; text-transform: uppercase; color: #94A3B8; font-weight: 700; margin-bottom: 4px;">Logged in as</div>
            <div class="sidebar-user-name">Welcome, {user_name}!</div>
            <div class="sidebar-user-email">{user_email}</div>
        </div>
        """, unsafe_allow_html=True)

        # Import streamlit_option_menu
        try:
            from streamlit_option_menu import option_menu
            selected = option_menu(
                menu_title=None,
                options=[
                    "Dashboard",
                    "Wealth Management",
                    "Visualizations & Analytics",
                    "AI Financial Assistant",
                    "Monthly Reports",
                    "About FinSight AI"
                ],
                icons=[
                    "speedometer2",
                    "wallet2",
                    "graph-up-arrow",
                    "robot",
                    "file-earmark-pdf",
                    "info-circle"
                ],
                default_index=st.session_state.get("active_nav_index", 0),
                styles={
                    "container": {"padding": "0!important", "background-color": "transparent"},
                    "icon": {"color": "#64748B", "font-size": "15px"},
                    "nav-link": {
                        "font-size": "14px",
                        "text-align": "left",
                        "margin": "4px 0px",
                        "padding": "9px 14px",
                        "border-radius": "8px",
                        "color": "#334155",
                        "font-weight": "500",
                        "--hover-color": "#F1F5F9",
                    },
                    "nav-link-selected": {
                        "background-color": "#1E3A8A",
                        "color": "#FFFFFF",
                        "font-weight": "600",
                        "icon-color": "#FFFFFF",
                    },
                }
            )
        except Exception:
            # Fallback native radio if option_menu not available
            selected = st.radio(
                "Navigation",
                options=[
                    "Dashboard",
                    "Wealth Management",
                    "Visualizations & Analytics",
                    "AI Financial Assistant",
                    "Monthly Reports",
                    "About FinSight AI"
                ]
            )

        st.markdown("<div style='margin-top: 30px;'></div>", unsafe_allow_html=True)
        from src.authentication import logout_user
        if st.button("Sign Out", use_container_width=True, type="secondary"):
            logout_user()

        return selected
