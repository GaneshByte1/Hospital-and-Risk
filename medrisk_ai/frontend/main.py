"""
MedRisk AI — Streamlit Main Entry Point
Role-based login, navigation, and global theming.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import streamlit as st

# ─── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="MedRisk AI — Hospital Intelligence",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS Theme ─────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Import Google Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    /* Global Styles */
    .stApp {
        font-family: 'Inter', sans-serif;
    }
    
    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1117, #161b22);
        border-right: 1px solid #21262d;
    }
    
    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {
        color: #e0e0e0 !important;
    }
    
    /* Card Styles */
    .metric-card {
        background: linear-gradient(135deg, #1e1e2e, #2a2a3e);
        border-radius: 12px;
        padding: 20px;
        border: 1px solid #333;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    }
    
    .metric-value {
        font-size: 32px;
        font-weight: 800;
        background: linear-gradient(135deg, #667eea, #764ba2);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    .metric-label {
        font-size: 14px;
        color: #78909c;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    /* Header Banner */
    .app-header {
        background: linear-gradient(135deg, #0d1117 0%, #1a237e 50%, #0d47a1 100%);
        border-radius: 16px;
        padding: 24px 32px;
        margin-bottom: 24px;
        border: 1px solid #1a237e44;
        box-shadow: 0 8px 32px rgba(26, 35, 126, 0.3);
    }
    
    .app-header h1 {
        color: #ffffff;
        margin: 0;
        font-size: 28px;
        font-weight: 800;
    }
    
    .app-header p {
        color: #b0bec5;
        margin: 4px 0 0 0;
        font-size: 14px;
    }
    
    /* Emergency Banner */
    .emergency-banner {
        background: linear-gradient(135deg, #B71C1C, #F44336);
        border-radius: 12px;
        padding: 16px 24px;
        margin-bottom: 16px;
        animation: emergency-pulse 1.5s infinite;
        color: white;
        font-weight: 700;
        text-align: center;
        font-size: 16px;
    }
    
    @keyframes emergency-pulse {
        0%, 100% { opacity: 1; box-shadow: 0 0 20px rgba(244, 67, 54, 0.5); }
        50% { opacity: 0.85; box-shadow: 0 0 40px rgba(244, 67, 54, 0.8); }
    }
    
    /* Status Badges */
    .status-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.5px;
    }
    
    /* Smooth Transitions */
    .stButton > button {
        transition: all 0.3s ease;
        border-radius: 8px;
        font-weight: 500;
    }
    
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
    }
    
    /* Tab Styling */  
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 8px 16px;
    }
    
    /* Expander */
    .streamlit-expanderHeader {
        font-weight: 600;
        font-size: 15px;
    }
    
    /* Divider */
    hr {
        border: none;
        border-top: 1px solid #21262d;
        margin: 16px 0;
    }
</style>
""", unsafe_allow_html=True)


# ─── Session State Initialization ──────────────────────────────────────────────
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_role" not in st.session_state:
    st.session_state.user_role = None
if "user_name" not in st.session_state:
    st.session_state.user_name = None
if "selected_patient_id" not in st.session_state:
    st.session_state.selected_patient_id = None


# ─── Login Page ────────────────────────────────────────────────────────────────
def show_login():
    """Display the login screen with role selection."""
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("""
        <div style="text-align: center; padding: 40px 0 20px 0;">
            <div style="font-size: 64px; margin-bottom: 16px;">🏥</div>
            <h1 style="color: #e0e0e0; font-size: 36px; font-weight: 800; margin: 0;">
                MedRisk AI
            </h1>
            <p style="color: #78909c; font-size: 16px; margin: 8px 0 32px 0;">
                Hospital Intelligence & Risk Prediction System
            </p>
        </div>
        """, unsafe_allow_html=True)

        with st.form("login_form"):
            st.markdown("### 🔑 Sign In")
            name = st.text_input("Your Name", placeholder="Enter your name")
            role = st.selectbox(
                "Select Role",
                ["Receptionist", "General Doctor", "Specialist Doctor", "Supervisor Doctor", "Admin"],
            )
            submitted = st.form_submit_button("Sign In", type="primary")

            if submitted:
                if name:
                    st.session_state.logged_in = True
                    st.session_state.user_name = name
                    st.session_state.user_role = role
                    st.rerun()
                else:
                    st.error("Please enter your name.")

        st.markdown("""
        <div style="text-align: center; margin-top: 32px; color: #546e7a; font-size: 12px;">
            <p>Demo credentials — enter any name and select your role.</p>
            <p>Powered by ML Risk Prediction • Smart Triage • Grok AI Copilot</p>
        </div>
        """, unsafe_allow_html=True)


# ─── Sidebar Navigation ───────────────────────────────────────────────────────
def show_sidebar():
    """Display sidebar with role info and navigation."""
    with st.sidebar:
        st.markdown(f"""
        <div style="text-align: center; padding: 16px 0; border-bottom: 1px solid #21262d; margin-bottom: 16px;">
            <div style="font-size: 36px;">🏥</div>
            <div style="font-size: 18px; font-weight: 700; color: #e0e0e0; margin-top: 4px;">MedRisk AI</div>
            <div style="font-size: 12px; color: #78909c;">v1.0.0</div>
        </div>
        """, unsafe_allow_html=True)

        # User info
        role_emoji = {
            "Receptionist": "🧑‍💼",
            "General Doctor": "👨‍⚕️",
            "Specialist Doctor": "🩺",
            "Supervisor Doctor": "👨‍🔬",
            "Admin": "⚙️",
        }
        emoji = role_emoji.get(st.session_state.user_role, "👤")

        st.markdown(f"""
        <div style="background: #161b22; border-radius: 10px; padding: 12px; margin-bottom: 20px;
                    border: 1px solid #21262d;">
            <div style="font-size: 14px; font-weight: 600; color: #e0e0e0;">
                {emoji} {st.session_state.user_name}
            </div>
            <div style="font-size: 12px; color: #78909c; margin-top: 2px;">
                {st.session_state.user_role}
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # Logout
        if st.button("🚪 Sign Out", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_role = None
            st.session_state.user_name = None
            st.rerun()


# ─── Main Router ───────────────────────────────────────────────────────────────
def main():
    """Main application router."""
    if not st.session_state.logged_in:
        show_login()
        return

    show_sidebar()
    role = st.session_state.user_role

    # Import and render role-specific page
    if role == "Receptionist":
        from frontend.views.receptionist import render_receptionist_dashboard
        render_receptionist_dashboard()

    elif role in ("General Doctor", "Specialist Doctor"):
        from frontend.views.doctor import render_doctor_dashboard
        render_doctor_dashboard()

    elif role == "Supervisor Doctor":
        from frontend.views.supervisor import render_supervisor_dashboard
        render_supervisor_dashboard()

    elif role == "Admin":
        from frontend.views.admin import render_admin_dashboard
        render_admin_dashboard()

    else:
        st.error(f"Unknown role: {role}")


if __name__ == "__main__":
    main()
