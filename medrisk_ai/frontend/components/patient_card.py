"""
MedRisk AI — Patient Card Component
Reusable patient card for dashboards.
"""
import streamlit as st


def render_patient_card(patient: dict, show_actions: bool = True, on_click_key: str = None):
    """
    Render a patient info card with vitals, risk score, and action buttons.
    """
    risk_category = patient.get("risk_category", "Unknown")
    risk_score = patient.get("risk_score", 0)
    status = patient.get("status", "Unknown")

    # Risk colors
    risk_colors = {
        "Low": "#4CAF50",
        "Medium": "#FF9800",
        "High": "#F44336",
        "Critical": "#B71C1C",
    }
    risk_color = risk_colors.get(risk_category, "#9E9E9E")

    # Status colors
    status_colors = {
        "Waiting": "#2196F3",
        "In Progress": "#FF9800",
        "Completed": "#4CAF50",
        "Escalated": "#F44336",
    }
    status_color = status_colors.get(status, "#9E9E9E")

    # Emergency indicator
    emergency_html = ""
    if patient.get("is_emergency"):
        emergency_html = """
        <div style="background: linear-gradient(135deg, #B71C1C, #F44336); color: white; 
                    padding: 4px 10px; border-radius: 4px; font-size: 12px; font-weight: 700;
                    text-align: center; animation: pulse 1.5s infinite; margin-bottom: 8px;">
            🚨 EMERGENCY
        </div>
        """

    card_html = f"""
    <style>
    @keyframes pulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.6; }}
    }}
    </style>
    <div style="background: linear-gradient(135deg, #1e1e2e, #2a2a3e); border-radius: 12px; 
                padding: 16px; border-left: 4px solid {risk_color}; margin-bottom: 12px;
                box-shadow: 0 4px 15px rgba(0,0,0,0.3);">
        {emergency_html}
        <div style="display: flex; justify-content: space-between; align-items: start;">
            <div>
                <div style="font-size: 16px; font-weight: 700; color: #e0e0e0; margin-bottom: 2px;">
                    {patient.get('name', 'Unknown')}
                </div>
                <div style="font-size: 13px; color: #90a4ae;">
                    {patient.get('age', 'N/A')} yrs • {patient.get('gender', 'N/A')} • 
                    {patient.get('chief_complaint', 'No complaint listed')[:40]}
                </div>
            </div>
            <div style="text-align: right;">
                <div style="background: {risk_color}; color: white; padding: 3px 10px; 
                            border-radius: 12px; font-size: 12px; font-weight: 600;">
                    {risk_category} ({risk_score:.0%})
                </div>
                <div style="background: {status_color}22; color: {status_color}; padding: 2px 8px; 
                            border-radius: 8px; font-size: 11px; margin-top: 4px; font-weight: 500;">
                    {status}
                </div>
            </div>
        </div>
        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 12px;">
            <div style="text-align: center; padding: 6px; background: #263238; border-radius: 8px;">
                <div style="font-size: 11px; color: #78909c;">HR</div>
                <div style="font-size: 15px; font-weight: 600; color: #e0e0e0;">{patient.get('heart_rate', 'N/A')}</div>
                <div style="font-size: 10px; color: #546e7a;">bpm</div>
            </div>
            <div style="text-align: center; padding: 6px; background: #263238; border-radius: 8px;">
                <div style="font-size: 11px; color: #78909c;">SpO2</div>
                <div style="font-size: 15px; font-weight: 600; color: #e0e0e0;">{patient.get('spo2', 'N/A')}</div>
                <div style="font-size: 10px; color: #546e7a;">%</div>
            </div>
            <div style="text-align: center; padding: 6px; background: #263238; border-radius: 8px;">
                <div style="font-size: 11px; color: #78909c;">BP</div>
                <div style="font-size: 15px; font-weight: 600; color: #e0e0e0;">{patient.get('blood_pressure_sys', 'N/A')}/{patient.get('blood_pressure_dia', 'N/A')}</div>
                <div style="font-size: 10px; color: #546e7a;">mmHg</div>
            </div>
        </div>
        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 6px;">
            <div style="text-align: center; padding: 6px; background: #263238; border-radius: 8px;">
                <div style="font-size: 11px; color: #78909c;">Temp</div>
                <div style="font-size: 15px; font-weight: 600; color: #e0e0e0;">{patient.get('temperature', 'N/A')}</div>
                <div style="font-size: 10px; color: #546e7a;">°C</div>
            </div>
            <div style="text-align: center; padding: 6px; background: #263238; border-radius: 8px;">
                <div style="font-size: 11px; color: #78909c;">RR</div>
                <div style="font-size: 15px; font-weight: 600; color: #e0e0e0;">{patient.get('respiratory_rate', 'N/A')}</div>
                <div style="font-size: 10px; color: #546e7a;">/min</div>
            </div>
            <div style="text-align: center; padding: 6px; background: #263238; border-radius: 8px;">
                <div style="font-size: 11px; color: #78909c;">Glucose</div>
                <div style="font-size: 15px; font-weight: 600; color: #e0e0e0;">{patient.get('blood_glucose', 'N/A') or 'N/A'}</div>
                <div style="font-size: 10px; color: #546e7a;">mg/dL</div>
            </div>
        </div>
        <div style="margin-top: 10px; font-size: 12px; color: #78909c;">
            📋 {patient.get('medical_history', 'None')} &nbsp;|&nbsp; 
            👨‍⚕️ {patient.get('assigned_doctor', 'Unassigned')}
        </div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)


def render_patient_mini_card(patient: dict):
    """Render a compact patient card for queue views."""
    risk_category = patient.get("risk_category", "Unknown")
    risk_colors = {"Low": "#4CAF50", "Medium": "#FF9800", "High": "#F44336", "Critical": "#B71C1C"}
    color = risk_colors.get(risk_category, "#9E9E9E")

    emergency = "🚨 " if patient.get("is_emergency") else ""

    html = f"""
    <div style="background: #1a1a2e; border-radius: 8px; padding: 10px 14px; 
                border-left: 3px solid {color}; margin-bottom: 8px;
                display: flex; justify-content: space-between; align-items: center;">
        <div>
            <span style="color: #e0e0e0; font-weight: 600; font-size: 14px;">
                {emergency}{patient.get('name', 'Unknown')}
            </span>
            <span style="color: #78909c; font-size: 12px; margin-left: 8px;">
                {patient.get('age', '')} yrs
            </span>
        </div>
        <div style="background: {color}; color: white; padding: 2px 8px; border-radius: 10px; 
                    font-size: 11px; font-weight: 600;">
            {risk_category} {patient.get('risk_score', 0):.0%}
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)
