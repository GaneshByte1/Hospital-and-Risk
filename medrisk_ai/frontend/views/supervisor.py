"""
MedRisk AI — Supervisor Dashboard
High-risk/critical patients, emergency alerts, override panel, hospital-wide view.
"""
import streamlit as st
import requests
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from frontend.components.patient_card import render_patient_card
from frontend.components.risk_gauge import create_risk_gauge
from frontend.components.copilot_widget import render_copilot_widget
from utils.alerts import format_alert_sound_html

API_URL = "http://127.0.0.1:8000"


def render_supervisor_dashboard():
    """Main supervisor dashboard."""
    st.markdown("""
    <div class="app-header">
        <h1>👨‍🔬 Supervisor Dashboard</h1>
        <p>Emergency alerts, high-risk patients, assignment overrides, and hospital-wide oversight</p>
    </div>
    """, unsafe_allow_html=True)

    # Check for active alerts
    _check_emergency_alerts()

    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "🚨 Emergency Alerts",
        "📋 Critical Patients",
        "🔄 Override Panel",
        "🏥 Hospital Overview"
    ])

    with tab1:
        render_emergency_alerts()

    with tab2:
        render_critical_patients()

    with tab3:
        render_override_panel()

    with tab4:
        render_hospital_overview()

    # Copilot
    st.markdown("---")
    patient_ctx = None
    if st.session_state.get("selected_patient_id"):
        try:
            resp = requests.get(f"{API_URL}/api/patients/{st.session_state.selected_patient_id}", timeout=5)
            if resp.status_code == 200:
                patient_ctx = {"patient": resp.json()}
        except:
            pass
    render_copilot_widget(patient_ctx)


def _check_emergency_alerts():
    """Check for active alerts and show banner."""
    try:
        response = requests.get(f"{API_URL}/api/alerts", params={"status": "active"}, timeout=5)
        if response.status_code == 200:
            alerts = response.json().get("alerts", [])
            active_count = len(alerts)

            if active_count > 0:
                # Emergency banner
                st.markdown(f"""
                <div class="emergency-banner">
                    🚨 {active_count} ACTIVE EMERGENCY ALERT{'S' if active_count > 1 else ''} — IMMEDIATE ATTENTION REQUIRED
                </div>
                """, unsafe_allow_html=True)

                # Sound notification
                st.components.v1.html(format_alert_sound_html(), height=0)
    except:
        pass


def render_emergency_alerts():
    """Display and manage emergency alerts."""
    st.markdown("### 🚨 Emergency Alerts")

    if st.button("🔄 Refresh Alerts", key="refresh_alerts", use_container_width=True):
        st.rerun()

    try:
        response = requests.get(f"{API_URL}/api/alerts", timeout=10)
        if response.status_code == 200:
            alerts = response.json().get("alerts", [])

            # Separate active and acknowledged
            active = [a for a in alerts if a["status"] == "Active"]
            acknowledged = [a for a in alerts if a["status"] == "Acknowledged"]

            if active:
                st.markdown(f"#### 🔴 Active Alerts ({len(active)})")
                for alert in active:
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.markdown(f"""
                        <div style="background: linear-gradient(135deg, #421212, #2a0a0a); border-radius: 12px; 
                                    padding: 16px; border-left: 4px solid #F44336; margin-bottom: 12px;
                                    box-shadow: 0 4px 15px rgba(244,67,54,0.2);">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <div>
                                    <span style="color: #F44336; font-weight: 700; font-size: 16px;">
                                        🚨 {alert.get('patient_name', 'Unknown')}
                                    </span>
                                    <span style="color: #ef9a9a; font-size: 12px; margin-left: 8px;">
                                        {alert.get('created_at', '')[:19]}
                                    </span>
                                </div>
                                <span style="background: #F44336; color: white; padding: 2px 10px; border-radius: 10px;
                                            font-size: 11px; font-weight: 600;">{alert.get('severity', 'Critical')}</span>
                            </div>
                            <div style="color: #ef9a9a; margin-top: 8px; font-size: 14px;">
                                {alert.get('trigger_reason', 'N/A')}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                    with col2:
                        st.markdown("<br>", unsafe_allow_html=True)
                        if st.button("✅ Acknowledge", key=f"ack_{alert['id']}", use_container_width=True):
                            _acknowledge_alert(alert["id"])

                        if st.button("👁️ View Patient", key=f"view_alert_{alert['id']}", use_container_width=True):
                            st.session_state.selected_patient_id = alert.get("patient_id")
                            st.rerun()

            else:
                st.success("✅ No active emergency alerts.")

            if acknowledged:
                with st.expander(f"📋 Acknowledged Alerts ({len(acknowledged)})"):
                    for alert in acknowledged:
                        st.markdown(f"""
                        <div style="background: #1a1a2e; border-radius: 8px; padding: 10px; margin-bottom: 8px;
                                    border-left: 3px solid #FF9800;">
                            <div style="color: #e0e0e0; font-weight: 600;">{alert.get('patient_name', 'Unknown')}</div>
                            <div style="color: #78909c; font-size: 12px;">{alert.get('trigger_reason', 'N/A')}</div>
                            <div style="color: #78909c; font-size: 11px; margin-top: 4px;">
                                Acknowledged by {alert.get('acknowledged_by', 'N/A')} at {(alert.get('acknowledged_at', '') or '')[:19]}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

        else:
            st.error("Failed to load alerts.")

    except requests.exceptions.ConnectionError:
        st.warning("⚠️ Backend API not available.")
    except Exception as e:
        st.error(f"Error: {str(e)}")


def render_critical_patients():
    """Show high-risk and critical patients."""
    st.markdown("### 📋 High-Risk & Critical Patients")

    try:
        # Get high-risk patients
        for category in ["Critical", "High"]:
            response = requests.get(
                f"{API_URL}/api/patients",
                params={"risk_category": category, "limit": 20},
                timeout=10
            )
            if response.status_code == 200:
                patients = response.json().get("patients", [])
                active = [p for p in patients if p["status"] in ("Waiting", "In Progress")]

                if active:
                    emoji = "🔴" if category == "Critical" else "🟠"
                    st.markdown(f"#### {emoji} {category} Risk ({len(active)} active)")

                    for patient in active:
                        col1, col2 = st.columns([4, 1])
                        with col1:
                            render_patient_card(patient)
                        with col2:
                            st.markdown("<br>", unsafe_allow_html=True)
                            if patient["status"] == "Waiting":
                                if st.button("▶️ Start", key=f"sv_start_{patient['id']}", use_container_width=True):
                                    _update_status(patient["id"], "In Progress")
                            if st.button("✅ Done", key=f"sv_done_{patient['id']}", use_container_width=True):
                                _update_status(patient["id"], "Completed")

    except requests.exceptions.ConnectionError:
        st.warning("⚠️ Backend API not available.")


def render_override_panel():
    """Manual assignment override."""
    st.markdown("### 🔄 Assignment Override")
    st.info("Manually reassign any patient to any doctor.")

    col1, col2 = st.columns(2)

    # Get patients and doctors
    try:
        patients_resp = requests.get(f"{API_URL}/api/patients", params={"limit": 100}, timeout=10)
        doctors_resp = requests.get(f"{API_URL}/api/doctors", timeout=10)

        if patients_resp.status_code == 200 and doctors_resp.status_code == 200:
            patients = patients_resp.json().get("patients", [])
            doctors = doctors_resp.json().get("doctors", [])

            active_patients = [p for p in patients if p["status"] in ("Waiting", "In Progress")]

            with col1:
                patient_options = {f"{p['name']} ({p['risk_category']})": p["id"] for p in active_patients}
                selected_patient = st.selectbox("Select Patient", list(patient_options.keys()) if patient_options else ["No patients"])

            with col2:
                doctor_options = {f"{d['name']} ({d['role']}) - Load: {d['current_load']}/{d['max_capacity']}": d["id"] for d in doctors}
                selected_doctor = st.selectbox("Assign to Doctor", list(doctor_options.keys()) if doctor_options else ["No doctors"])

            reason = st.text_input("Override Reason", placeholder="Enter reason for reassignment...")

            if st.button("🔄 Execute Override", type="primary", use_container_width=True):
                if patient_options and doctor_options and reason:
                    patient_id = patient_options[selected_patient]
                    doctor_id = doctor_options[selected_doctor]

                    response = requests.post(
                        f"{API_URL}/api/patients/{patient_id}/reassign",
                        json={"new_doctor_id": doctor_id, "reason": reason, "user_role": "Supervisor"},
                        timeout=10
                    )
                    if response.status_code == 200:
                        result = response.json()
                        if result.get("success"):
                            st.success(f"✅ Patient reassigned to {result.get('new_doctor', 'N/A')}")
                            st.rerun()
                        else:
                            st.error(result.get("error", "Override failed"))
                    else:
                        st.error("Override failed.")
                else:
                    st.warning("Please fill in all fields.")
        else:
            st.error("Failed to load data.")

    except requests.exceptions.ConnectionError:
        st.warning("⚠️ Backend API not available.")


def render_hospital_overview():
    """Hospital-wide patient load overview."""
    st.markdown("### 🏥 Hospital-Wide Overview")

    try:
        # Summary stats
        summary_resp = requests.get(f"{API_URL}/api/analytics/summary", timeout=10)
        doctors_resp = requests.get(f"{API_URL}/api/doctors", timeout=10)

        if summary_resp.status_code == 200:
            summary = summary_resp.json()

            cols = st.columns(5)
            metrics = [
                ("Total Patients", summary.get("total_patients", 0), "#667eea"),
                ("Waiting", summary.get("by_status", {}).get("waiting", 0), "#2196F3"),
                ("In Progress", summary.get("by_status", {}).get("in_progress", 0), "#FF9800"),
                ("Completed", summary.get("by_status", {}).get("completed", 0), "#4CAF50"),
                ("Emergencies", summary.get("emergencies", 0), "#F44336"),
            ]

            for i, (label, value, color) in enumerate(metrics):
                with cols[i]:
                    st.markdown(f"""
                    <div style="background: #1e1e2e; border-radius: 12px; padding: 16px; text-align: center;
                                border-top: 3px solid {color};">
                        <div style="font-size: 28px; font-weight: 800; color: {color};">{value}</div>
                        <div style="font-size: 12px; color: #78909c; margin-top: 4px;">{label}</div>
                    </div>
                    """, unsafe_allow_html=True)

        # Doctor workload
        if doctors_resp.status_code == 200:
            doctors = doctors_resp.json().get("doctors", [])
            st.markdown("---")
            st.markdown("#### 👨‍⚕️ Doctor Workload")

            for doc in doctors:
                load = doc.get("current_load", 0)
                cap = doc.get("max_capacity", 1)
                util = doc.get("utilization", 0)
                color = "#4CAF50" if util < 60 else "#FF9800" if util < 85 else "#F44336"

                st.markdown(f"""
                <div style="background: #1a1a2e; border-radius: 8px; padding: 12px; margin-bottom: 8px;
                            display: flex; align-items: center; justify-content: space-between;">
                    <div>
                        <span style="color: #e0e0e0; font-weight: 600;">{doc['name']}</span>
                        <span style="color: #78909c; font-size: 12px; margin-left: 8px;">({doc['role']})</span>
                    </div>
                    <div style="display: flex; align-items: center; gap: 12px;">
                        <div style="width: 120px; height: 8px; background: #263238; border-radius: 4px; overflow: hidden;">
                            <div style="width: {util}%; height: 100%; background: {color}; border-radius: 4px;"></div>
                        </div>
                        <span style="color: {color}; font-weight: 600; font-size: 13px; min-width: 70px;">
                            {load}/{cap} ({util:.0f}%)
                        </span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

    except requests.exceptions.ConnectionError:
        st.warning("⚠️ Backend API not available.")


def _acknowledge_alert(alert_id: str):
    """Acknowledge an alert."""
    try:
        response = requests.put(
            f"{API_URL}/api/alerts/{alert_id}/acknowledge",
            params={"acknowledged_by": st.session_state.user_name},
            timeout=10
        )
        if response.status_code == 200:
            st.success("Alert acknowledged.")
            st.rerun()
    except Exception as e:
        st.error(f"Error: {str(e)}")


def _update_status(patient_id: str, new_status: str):
    """Update patient status."""
    try:
        requests.put(
            f"{API_URL}/api/patients/{patient_id}/status",
            json={"status": new_status},
            timeout=10
        )
        st.rerun()
    except:
        pass
