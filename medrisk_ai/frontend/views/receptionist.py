"""
MedRisk AI — Receptionist Dashboard
Patient registration, CSV bulk import, live risk preview, queue management.
"""
import streamlit as st
import requests
import pandas as pd
import json
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from frontend.components.patient_card import render_patient_card, render_patient_mini_card
from frontend.components.risk_gauge import create_risk_gauge, create_risk_badge_html
from frontend.components.copilot_widget import render_copilot_widget
from config import MEDICAL_HISTORY_OPTIONS, SYMPTOM_SEVERITY_LEVELS

API_URL = "http://127.0.0.1:8000"


def render_receptionist_dashboard():
    """Main receptionist dashboard."""
    st.markdown("""
    <div class="app-header">
        <h1>🧑‍💼 Receptionist Dashboard</h1>
        <p>Register patients, import CSV records, and manage the intake queue</p>
    </div>
    """, unsafe_allow_html=True)

    # Tabs
    tab1, tab2, tab3 = st.tabs(["📝 Register Patient", "📁 CSV Import", "📋 Patient Queue"])

    with tab1:
        render_registration_form()

    with tab2:
        render_csv_import()

    with tab3:
        render_patient_queue()

    # Copilot
    st.markdown("---")
    render_copilot_widget()


def render_registration_form():
    """Patient registration form with live risk preview."""
    st.markdown("### 📝 New Patient Registration")

    col_form, col_preview = st.columns([3, 2])

    with col_form:
        with st.form("patient_registration", clear_on_submit=True):
            # Demographics
            st.markdown("##### 👤 Demographics")
            c1, c2, c3 = st.columns(3)
            with c1:
                name = st.text_input("Full Name *", placeholder="John Doe")
            with c2:
                age = st.number_input("Age *", min_value=0, max_value=120, value=45)
            with c3:
                gender = st.selectbox("Gender *", ["Male", "Female"])

            chief_complaint = st.text_area("Chief Complaint", placeholder="Describe the main reason for visit...", height=80)

            c1, c2 = st.columns(2)
            with c1:
                severity = st.selectbox("Symptom Severity", SYMPTOM_SEVERITY_LEVELS)
            with c2:
                medical_history = st.multiselect("Medical History", MEDICAL_HISTORY_OPTIONS, default=["None"])

            medications = st.text_input("Current Medications", placeholder="e.g., Metformin, Lisinopril")

            # Vitals
            st.markdown("##### 🩺 Vital Signs")
            v1, v2, v3 = st.columns(3)
            with v1:
                heart_rate = st.number_input("Heart Rate (bpm) *", min_value=20, max_value=250, value=78)
                blood_pressure_sys = st.number_input("Systolic BP (mmHg) *", min_value=50, max_value=300, value=125)
            with v2:
                spo2 = st.number_input("SpO2 (%) *", min_value=50.0, max_value=100.0, value=97.0, step=0.5)
                blood_pressure_dia = st.number_input("Diastolic BP (mmHg) *", min_value=20, max_value=200, value=80)
            with v3:
                temperature = st.number_input("Temperature (°C) *", min_value=30.0, max_value=45.0, value=37.0, step=0.1)
                respiratory_rate = st.number_input("Resp Rate (/min) *", min_value=4, max_value=60, value=16)

            blood_glucose = st.number_input("Blood Glucose (mg/dL)", min_value=0.0, max_value=600.0, value=0.0, step=1.0,
                                           help="Optional — enter 0 to skip")

            submitted = st.form_submit_button("🚀 Register & Auto-Assign", type="primary")

            if submitted:
                if not name:
                    st.error("Patient name is required.")
                    return

                patient_data = {
                    "name": name,
                    "age": age,
                    "gender": gender,
                    "chief_complaint": chief_complaint,
                    "symptoms_severity": severity,
                    "heart_rate": heart_rate,
                    "blood_pressure_sys": blood_pressure_sys,
                    "blood_pressure_dia": blood_pressure_dia,
                    "spo2": spo2,
                    "temperature": temperature,
                    "respiratory_rate": respiratory_rate,
                    "blood_glucose": blood_glucose if blood_glucose > 0 else None,
                    "medical_history": ", ".join(medical_history) if medical_history else "None",
                    "current_medications": medications if medications else "None",
                }

                try:
                    with st.spinner("Running ML prediction and assigning doctor..."):
                        response = requests.post(f"{API_URL}/api/patients", json=patient_data, timeout=15)

                    if response.status_code == 200:
                        result = response.json()
                        patient = result.get("patient", {})
                        prediction = result.get("prediction", {})
                        assignment = result.get("assignment", {})

                        # Success message
                        risk_cat = prediction.get("risk_category", "Unknown")
                        risk_score = prediction.get("risk_score", 0)

                        if prediction.get("is_emergency"):
                            st.error(f"🚨 **EMERGENCY DETECTED** — Patient auto-assigned to Supervisor!")
                            for trigger in prediction.get("emergency_triggers", []):
                                st.warning(f"⚠️ {trigger}")

                        if assignment.get("success"):
                            st.success(
                                f"✅ **{name}** registered successfully!\n\n"
                                f"**Risk:** {risk_cat} ({risk_score:.0%}) | "
                                f"**Doctor:** {assignment.get('doctor_name', 'N/A')} | "
                                f"**Queue #:** {assignment.get('queue_position', 'N/A')}"
                            )
                        else:
                            st.warning(f"Patient registered but assignment failed: {assignment.get('error', 'Unknown error')}")

                    else:
                        st.error(f"Registration failed: {response.text}")

                except requests.exceptions.ConnectionError:
                    st.error("❌ Cannot connect to the backend API. Make sure the FastAPI server is running.")
                except Exception as e:
                    st.error(f"Error: {str(e)}")

    with col_preview:
        st.markdown("##### 📊 Live Risk Preview")
        st.info("Submit the form to see the ML risk prediction result.")

        # Quick Stats
        try:
            resp = requests.get(f"{API_URL}/api/analytics/summary", timeout=5)
            if resp.status_code == 200:
                summary = resp.json()
                st.markdown(f"""
                <div style="background: #1e1e2e; border-radius: 12px; padding: 16px; margin-top: 16px;">
                    <div style="font-size: 14px; color: #78909c; font-weight: 600; margin-bottom: 12px;">📊 Today's Stats</div>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                        <div style="text-align: center; padding: 10px; background: #263238; border-radius: 8px;">
                            <div style="font-size: 24px; font-weight: 700; color: #667eea;">{summary.get('total_patients', 0)}</div>
                            <div style="font-size: 11px; color: #78909c;">Total Patients</div>
                        </div>
                        <div style="text-align: center; padding: 10px; background: #263238; border-radius: 8px;">
                            <div style="font-size: 24px; font-weight: 700; color: #FF9800;">{summary.get('by_status', {}).get('waiting', 0)}</div>
                            <div style="font-size: 11px; color: #78909c;">Waiting</div>
                        </div>
                        <div style="text-align: center; padding: 10px; background: #263238; border-radius: 8px;">
                            <div style="font-size: 24px; font-weight: 700; color: #4CAF50;">{summary.get('by_status', {}).get('completed', 0)}</div>
                            <div style="font-size: 11px; color: #78909c;">Completed</div>
                        </div>
                        <div style="text-align: center; padding: 10px; background: #263238; border-radius: 8px;">
                            <div style="font-size: 24px; font-weight: 700; color: #F44336;">{summary.get('emergencies', 0)}</div>
                            <div style="font-size: 11px; color: #78909c;">Emergencies</div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        except:
            pass


def render_csv_import():
    """CSV bulk import with validation."""
    st.markdown("### 📁 Bulk CSV Import")
    st.info("Upload a CSV file with patient records. Required columns: name, age, gender, heart_rate, blood_pressure_sys, blood_pressure_dia, spo2, temperature, respiratory_rate")

    uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"], key="csv_upload")

    if uploaded_file:
        try:
            df = pd.read_csv(uploaded_file)
            st.markdown(f"**Preview:** {len(df)} records found")

            # Show column mapping
            required = {"name", "age", "gender", "heart_rate", "blood_pressure_sys",
                       "blood_pressure_dia", "spo2", "temperature", "respiratory_rate"}
            found = set(df.columns)
            missing = required - found
            matched = required & found

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**✅ Matched Columns:**")
                for col in sorted(matched):
                    st.markdown(f"- `{col}`")
            with col2:
                if missing:
                    st.markdown("**❌ Missing Columns:**")
                    for col in sorted(missing):
                        st.markdown(f"- `{col}`")

            # Preview data
            st.dataframe(df.head(10), use_container_width=True)

            # Validation
            errors = []
            for idx, row in df.iterrows():
                if pd.isna(row.get("name")):
                    errors.append(f"Row {idx+1}: Missing name")
                if pd.notna(row.get("age")) and (row["age"] < 0 or row["age"] > 120):
                    errors.append(f"Row {idx+1}: Invalid age ({row['age']})")
                if pd.notna(row.get("spo2")) and (row["spo2"] < 50 or row["spo2"] > 100):
                    errors.append(f"Row {idx+1}: Invalid SpO2 ({row['spo2']})")

            if errors:
                st.warning(f"⚠️ {len(errors)} validation warnings:")
                for err in errors[:5]:
                    st.text(f"  {err}")
                if len(errors) > 5:
                    st.text(f"  ... and {len(errors) - 5} more")

            if not missing:
                if st.button("🚀 Import All Records", type="primary", use_container_width=True):
                    uploaded_file.seek(0)
                    try:
                        with st.spinner(f"Importing {len(df)} patients..."):
                            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "text/csv")}
                            response = requests.post(f"{API_URL}/api/patients/bulk", files=files, timeout=60)

                        if response.status_code == 200:
                            result = response.json()
                            st.success(f"✅ Successfully imported **{result.get('success', 0)}** patients!")
                            if result.get("errors"):
                                st.warning(f"⚠️ {len(result['errors'])} rows had errors")
                                for err in result["errors"][:5]:
                                    st.text(f"  Row {err['row']}: {err['error']}")
                        else:
                            st.error(f"Import failed: {response.text}")
                    except requests.exceptions.ConnectionError:
                        st.error("❌ Cannot connect to backend API.")
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
            else:
                st.error("Cannot import — required columns are missing from the CSV.")

        except Exception as e:
            st.error(f"Error reading CSV: {str(e)}")


def render_patient_queue():
    """Patient queue view with search and filtering."""
    st.markdown("### 📋 Patient Queue")

    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        search = st.text_input("🔍 Search by name", placeholder="Enter patient name...")
    with col2:
        status_filter = st.selectbox("Status", ["All", "Waiting", "In Progress", "Completed", "Escalated"])
    with col3:
        risk_filter = st.selectbox("Risk Level", ["All", "Low", "Medium", "High", "Critical"])

    # Refresh button
    if st.button("🔄 Refresh Queue", use_container_width=True):
        st.rerun()

    # Fetch patients
    try:
        params = {"limit": 50}
        if search:
            params["search"] = search
        if status_filter != "All":
            params["status"] = status_filter
        if risk_filter != "All":
            params["risk_category"] = risk_filter

        response = requests.get(f"{API_URL}/api/patients", params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            patients = data.get("patients", [])
            total = data.get("total", 0)

            st.markdown(f"**Showing {len(patients)} of {total} patients**")

            if patients:
                for patient in patients:
                    render_patient_card(patient)
            else:
                st.info("No patients found matching the filters.")
        else:
            st.error(f"Failed to load patients: {response.text}")

    except requests.exceptions.ConnectionError:
        st.warning("⚠️ Backend API not available. Start the FastAPI server to see patient data.")
    except Exception as e:
        st.error(f"Error: {str(e)}")
