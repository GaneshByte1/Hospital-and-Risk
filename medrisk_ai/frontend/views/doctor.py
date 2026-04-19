"""
MedRisk AI — Doctor Dashboard
Patient queue, detail view with SHAP explanation, status actions, escalation.
Used for both General and Specialist doctors.
"""
import streamlit as st
import requests
import plotly.graph_objects as go
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from frontend.components.patient_card import render_patient_card
from frontend.components.risk_gauge import create_risk_gauge
from frontend.components.copilot_widget import render_copilot_widget

API_URL = "http://127.0.0.1:8000"


def render_doctor_dashboard():
    """Main doctor dashboard — works for General and Specialist roles."""
    role = st.session_state.user_role
    role_emoji = "👨‍⚕️" if role == "General Doctor" else "🩺"
    risk_filter = "Low" if role == "General Doctor" else "Medium"

    st.markdown(f"""
    <div class="app-header">
        <h1>{role_emoji} {role} Dashboard</h1>
        <p>View assigned patients, SHAP explanations, and manage case status</p>
    </div>
    """, unsafe_allow_html=True)

    # Tabs
    tab1, tab2 = st.tabs(["📋 My Patient Queue", "🔍 Patient Detail View"])

    with tab1:
        render_doctor_queue(risk_filter)

    with tab2:
        render_patient_detail()

    # Copilot
    st.markdown("---")
    patient_ctx = None
    if st.session_state.get("selected_patient_id"):
        patient_ctx = _get_patient_context(st.session_state.selected_patient_id)
    render_copilot_widget(patient_ctx)


def render_doctor_queue(default_risk: str):
    """Show patient queue sorted by wait time."""
    st.markdown("### 📋 Patient Queue")

    col1, col2 = st.columns([3, 1])
    with col1:
        risk_view = st.selectbox(
            "Filter by Risk Level",
            ["All", "Low", "Medium", "High", "Critical"],
            index=["All", "Low", "Medium", "High", "Critical"].index(default_risk)
        )
    with col2:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    try:
        params = {"status": "Waiting", "limit": 50}
        if risk_view != "All":
            params["risk_category"] = risk_view

        response = requests.get(f"{API_URL}/api/patients", params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            patients = data.get("patients", [])

            if not patients:
                st.info(f"No {risk_view.lower() if risk_view != 'All' else ''} risk patients waiting.")
                return

            st.markdown(f"**{len(patients)} patients in queue**")

            for i, patient in enumerate(patients):
                col1, col2 = st.columns([4, 1])
                with col1:
                    render_patient_card(patient)
                with col2:
                    st.markdown("<br>", unsafe_allow_html=True)
                    if st.button("👁️ View", key=f"view_{patient['id']}", use_container_width=True):
                        st.session_state.selected_patient_id = patient["id"]
                        st.rerun()

                    if st.button("▶️ Start", key=f"start_{patient['id']}", use_container_width=True):
                        _update_status(patient["id"], "In Progress")

                    if st.button("✅ Done", key=f"done_{patient['id']}", use_container_width=True):
                        _update_status(patient["id"], "Completed")

        else:
            st.error("Failed to load queue.")

    except requests.exceptions.ConnectionError:
        st.warning("⚠️ Backend API not available.")
    except Exception as e:
        st.error(f"Error: {str(e)}")

    # Also show in-progress patients
    st.markdown("---")
    st.markdown("### 🔄 In Progress")
    try:
        response = requests.get(f"{API_URL}/api/patients", params={"status": "In Progress", "limit": 20}, timeout=10)
        if response.status_code == 200:
            in_progress = response.json().get("patients", [])
            if in_progress:
                for patient in in_progress:
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        render_patient_card(patient)
                    with col2:
                        st.markdown("<br>", unsafe_allow_html=True)
                        if st.button("✅ Complete", key=f"complete_{patient['id']}", use_container_width=True):
                            _update_status(patient["id"], "Completed")
                        if st.button("⬆️ Escalate", key=f"esc_{patient['id']}", use_container_width=True):
                            st.session_state[f"escalate_{patient['id']}"] = True
                            st.rerun()

                        # Escalation form
                        if st.session_state.get(f"escalate_{patient['id']}"):
                            reason = st.text_input("Reason:", key=f"esc_reason_{patient['id']}")
                            if st.button("Submit", key=f"esc_submit_{patient['id']}"):
                                _escalate_patient(patient["id"], reason)
                                st.session_state[f"escalate_{patient['id']}"] = False
                                st.rerun()
            else:
                st.info("No patients currently in progress.")
    except:
        pass


def render_patient_detail():
    """Detailed patient view with SHAP explanation."""
    patient_id = st.session_state.get("selected_patient_id")
    if not patient_id:
        st.info("Select a patient from the queue to view details.")
        return

    try:
        response = requests.get(f"{API_URL}/api/patients/{patient_id}", timeout=10)
        if response.status_code != 200:
            st.error("Patient not found.")
            return

        patient = response.json()
    except requests.exceptions.ConnectionError:
        st.warning("⚠️ Backend API not available.")
        return
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return

    st.markdown(f"### 🔍 Patient: {patient.get('name', 'Unknown')}")

    # Risk gauge and summary
    col1, col2, col3 = st.columns([1, 1, 2])

    with col1:
        risk_score = patient.get("risk_score", 0)
        risk_category = patient.get("risk_category", "Unknown")
        fig = create_risk_gauge(risk_score, risk_category)
        st.plotly_chart(fig, use_container_width=True, key="detail_gauge")

    with col2:
        st.markdown(f"""
        <div style="background: #1e1e2e; border-radius: 12px; padding: 16px;">
            <div style="margin-bottom: 12px;">
                <div style="font-size: 12px; color: #78909c;">STATUS</div>
                <div style="font-size: 18px; font-weight: 700; color: #e0e0e0;">{patient.get('status', 'N/A')}</div>
            </div>
            <div style="margin-bottom: 12px;">
                <div style="font-size: 12px; color: #78909c;">ASSIGNED TO</div>
                <div style="font-size: 14px; color: #e0e0e0;">{patient.get('assigned_doctor', 'Unassigned')}</div>
            </div>
            <div style="margin-bottom: 12px;">
                <div style="font-size: 12px; color: #78909c;">MODEL</div>
                <div style="font-size: 14px; color: #e0e0e0;">{patient.get('model_used', 'N/A')}</div>
            </div>
            <div>
                <div style="font-size: 12px; color: #78909c;">CONFIDENCE</div>
                <div style="font-size: 14px; color: #e0e0e0;">{(patient.get('prediction_confidence', 0) or 0):.1%}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("##### 📋 Clinical Summary")
        st.markdown(f"""
        - **Age:** {patient.get('age', 'N/A')} | **Gender:** {patient.get('gender', 'N/A')}
        - **Chief Complaint:** {patient.get('chief_complaint', 'N/A')}
        - **Severity:** {patient.get('symptoms_severity', 'N/A')}
        - **Medical History:** {patient.get('medical_history', 'None')}
        - **Medications:** {patient.get('current_medications', 'None')}
        """)

    # SHAP Explanation
    st.markdown("---")
    st.markdown("##### 🧠 SHAP Feature Explanation")
    shap_data = patient.get("shap_explanation")
    if shap_data and isinstance(shap_data, dict):
        st.markdown(f"**{shap_data.get('human_explanation', 'No explanation available.')}**")

        top_features = shap_data.get("top_features", [])
        if top_features:
            fig = go.Figure()
            features = [f["feature"].replace("_", " ").title() for f in reversed(top_features)]
            importances = [f["importance"] for f in reversed(top_features)]
            colors = ["#F44336" if v > 0.1 else "#FF9800" if v > 0.05 else "#4CAF50" for v in reversed(importances)]

            fig.add_trace(go.Bar(
                x=importances,
                y=features,
                orientation='h',
                marker_color=colors,
                text=[f"{v:.4f}" for v in importances],
                textposition='outside',
            ))
            fig.update_layout(
                title="Top Contributing Features (SHAP Importance)",
                xaxis_title="SHAP Impact",
                height=300,
                margin=dict(t=40, b=20, l=10, r=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font={"color": "#e0e0e0"},
                xaxis={"gridcolor": "#333"},
                yaxis={"gridcolor": "#333"},
            )
            st.plotly_chart(fig, use_container_width=True, key="shap_chart")
    else:
        st.info("SHAP explanation not available for this patient.")

    # Actions
    st.markdown("---")
    st.markdown("##### ⚡ Actions")
    act_col1, act_col2, act_col3, act_col4 = st.columns(4)
    with act_col1:
        if st.button("▶️ Start Treatment", use_container_width=True):
            _update_status(patient_id, "In Progress")
    with act_col2:
        if st.button("✅ Mark Completed", use_container_width=True):
            _update_status(patient_id, "Completed")
    with act_col3:
        if st.button("🔄 Re-Assess Risk", use_container_width=True):
            _reassess_patient(patient_id)
    with act_col4:
        if st.button("⬆️ Escalate", use_container_width=True):
            st.session_state["show_escalate_form"] = True

    if st.session_state.get("show_escalate_form"):
        reason = st.text_input("Escalation reason:", key="escalate_reason_detail")
        if st.button("Submit Escalation", key="escalate_submit_detail"):
            _escalate_patient(patient_id, reason)
            st.session_state["show_escalate_form"] = False
            st.rerun()


def _update_status(patient_id: str, new_status: str):
    """Update patient status via API."""
    try:
        response = requests.put(
            f"{API_URL}/api/patients/{patient_id}/status",
            json={"status": new_status},
            timeout=10
        )
        if response.status_code == 200:
            st.success(f"Status updated to: {new_status}")
            st.rerun()
        else:
            st.error(f"Failed to update status: {response.text}")
    except Exception as e:
        st.error(f"Error: {str(e)}")


def _escalate_patient(patient_id: str, reason: str):
    """Escalate patient via API."""
    try:
        response = requests.post(
            f"{API_URL}/api/patients/{patient_id}/escalate",
            json={"reason": reason or "Clinical judgment", "user_role": st.session_state.user_role},
            timeout=10
        )
        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                st.success(f"Patient escalated to {result.get('to_doctor', 'N/A')} ({result.get('to_tier', 'N/A')})")
            else:
                st.error(result.get("error", "Escalation failed"))
        else:
            st.error(f"Escalation failed: {response.text}")
    except Exception as e:
        st.error(f"Error: {str(e)}")


def _reassess_patient(patient_id: str):
    """Re-run ML prediction for a patient."""
    try:
        response = requests.post(f"{API_URL}/api/patients/{patient_id}/reassess", timeout=15)
        if response.status_code == 200:
            result = response.json()
            old_risk = result.get("old_risk", "N/A")
            new_risk = result.get("patient", {}).get("risk_category", "N/A")
            if result.get("risk_changed"):
                st.warning(f"⚠️ Risk level changed: {old_risk} → {new_risk}")
            else:
                st.success(f"Risk level unchanged: {new_risk}")
            st.rerun()
        else:
            st.error("Re-assessment failed.")
    except Exception as e:
        st.error(f"Error: {str(e)}")


def _get_patient_context(patient_id: str) -> dict:
    """Get patient context for the Copilot."""
    try:
        response = requests.get(f"{API_URL}/api/patients/{patient_id}", timeout=5)
        if response.status_code == 200:
            patient = response.json()
            return {"patient": patient}
    except:
        pass
    return None
