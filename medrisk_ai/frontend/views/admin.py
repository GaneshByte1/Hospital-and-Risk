"""
MedRisk AI — Admin Dashboard
Hospital analytics, model performance, doctor workload, audit log, exports.
"""
import streamlit as st
import requests
import plotly.graph_objects as go
import plotly.express as px
import json
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from frontend.components.copilot_widget import render_copilot_widget

API_URL = "http://127.0.0.1:8000"


def render_admin_dashboard():
    """Main admin dashboard."""
    st.markdown("""
    <div class="app-header">
        <h1>⚙️ Admin Dashboard</h1>
        <p>Hospital analytics, ML model performance, doctor workload, audit logs, and data exports</p>
    </div>
    """, unsafe_allow_html=True)

    # Summary metrics
    _render_summary_metrics()

    # Tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Hospital Analytics",
        "🧠 Model Performance",
        "👨‍⚕️ Doctor Workload",
        "📋 Audit Log",
        "📥 Export Data"
    ])

    with tab1:
        render_hospital_analytics()

    with tab2:
        render_model_performance()

    with tab3:
        render_doctor_workload()

    with tab4:
        render_audit_log()

    with tab5:
        render_export_panel()

    # Copilot
    st.markdown("---")
    render_copilot_widget()


def _render_summary_metrics():
    """Top-level summary metrics cards."""
    try:
        resp = requests.get(f"{API_URL}/api/analytics/summary", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            cols = st.columns(6)
            metrics = [
                ("Total Patients", data.get("total_patients", 0), "#667eea", "👥"),
                ("Waiting", data.get("by_status", {}).get("waiting", 0), "#2196F3", "⏳"),
                ("In Progress", data.get("by_status", {}).get("in_progress", 0), "#FF9800", "🔄"),
                ("Completed", data.get("by_status", {}).get("completed", 0), "#4CAF50", "✅"),
                ("Escalated", data.get("by_status", {}).get("escalated", 0), "#9C27B0", "⬆️"),
                ("Emergencies", data.get("emergencies", 0), "#F44336", "🚨"),
            ]
            for i, (label, value, color, emoji) in enumerate(metrics):
                with cols[i]:
                    st.markdown(f"""
                    <div style="background: linear-gradient(135deg, #1e1e2e, #2a2a3e); border-radius: 12px; 
                                padding: 16px; text-align: center; border-top: 3px solid {color};
                                box-shadow: 0 4px 15px rgba(0,0,0,0.2);">
                        <div style="font-size: 14px;">{emoji}</div>
                        <div style="font-size: 28px; font-weight: 800; color: {color};">{value}</div>
                        <div style="font-size: 11px; color: #78909c; text-transform: uppercase; 
                                    letter-spacing: 1px;">{label}</div>
                    </div>
                    """, unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)
    except:
        pass


def render_hospital_analytics():
    """Hospital analytics charts."""
    st.markdown("### 📊 Hospital Analytics")

    col1, col2 = st.columns(2)

    # Risk Distribution
    with col1:
        try:
            resp = requests.get(f"{API_URL}/api/analytics/risk-distribution", timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                dist = data.get("distribution", [])

                colors_map = {"Low": "#4CAF50", "Medium": "#FF9800", "High": "#F44336", "Critical": "#B71C1C"}
                fig = go.Figure(data=[go.Pie(
                    labels=[d["category"] for d in dist],
                    values=[d["count"] for d in dist],
                    marker_colors=[colors_map.get(d["category"], "#666") for d in dist],
                    hole=0.55,
                    textinfo="label+percent",
                    textfont={"size": 13, "color": "#e0e0e0"},
                )])
                fig.update_layout(
                    title={"text": "Risk Distribution", "font": {"color": "#e0e0e0", "size": 16}},
                    height=350,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font={"color": "#e0e0e0"},
                    legend={"font": {"color": "#b0bec5"}},
                    margin=dict(t=50, b=20),
                )
                st.plotly_chart(fig, use_container_width=True, key="risk_dist_chart")
        except:
            st.warning("Could not load risk distribution.")

    # Intake Volume
    with col2:
        try:
            resp = requests.get(f"{API_URL}/api/analytics/intake-volume", timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                volume = data.get("intake_volume", [])

                if volume:
                    fig = go.Figure(data=[go.Scatter(
                        x=[v["date"] for v in volume],
                        y=[v["count"] for v in volume],
                        mode="lines+markers",
                        line={"color": "#667eea", "width": 3},
                        marker={"size": 8, "color": "#667eea"},
                        fill="tozeroy",
                        fillcolor="rgba(102, 126, 234, 0.1)",
                    )])
                    fig.update_layout(
                        title={"text": "Patient Intake Volume", "font": {"color": "#e0e0e0", "size": 16}},
                        height=350,
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        font={"color": "#e0e0e0"},
                        xaxis={"gridcolor": "#333", "title": "Date"},
                        yaxis={"gridcolor": "#333", "title": "Patients"},
                        margin=dict(t=50, b=40),
                    )
                    st.plotly_chart(fig, use_container_width=True, key="intake_chart")
        except:
            st.warning("Could not load intake volume.")

    # Escalation rate
    try:
        resp = requests.get(f"{API_URL}/api/analytics/escalation-rate", timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Assignments", data.get("total_assignments", 0))
            with col2:
                st.metric("Escalations", data.get("escalations", 0))
            with col3:
                st.metric("Escalation Rate", f"{data.get('escalation_rate', 0):.1f}%")
    except:
        pass


def render_model_performance():
    """ML model performance metrics and comparison."""
    st.markdown("### 🧠 ML Model Performance")

    # Model switch
    col1, col2 = st.columns([2, 1])
    with col1:
        selected_model = st.selectbox(
            "Active Model",
            ["random_forest", "logistic", "xgboost"],
            format_func=lambda x: {"random_forest": "Random Forest", "logistic": "Logistic Regression", "xgboost": "XGBoost"}.get(x, x)
        )
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🔄 Switch Model", use_container_width=True):
            try:
                resp = requests.post(f"{API_URL}/api/admin/switch-model", json={"model_name": selected_model}, timeout=10)
                if resp.status_code == 200:
                    st.success(f"Switched to {selected_model}")
                else:
                    st.error("Failed to switch model.")
            except:
                st.error("Backend not available.")

    # Load metrics
    try:
        resp = requests.get(f"{API_URL}/api/analytics/model-metrics", timeout=10)
        if resp.status_code == 200:
            metrics = resp.json()

            if "error" in metrics:
                st.warning(metrics["error"])
                return

            # Model comparison table
            st.markdown("#### 📊 Model Comparison")
            model_names = ["logistic", "random_forest", "xgboost"]
            comparison_data = []

            for name in model_names:
                if name in metrics and isinstance(metrics[name], dict):
                    m = metrics[name]
                    comparison_data.append({
                        "Model": m.get("model_name", name),
                        "Accuracy": f"{m.get('accuracy', 0):.4f}",
                        "F1 (Macro)": f"{m.get('f1_macro', 0):.4f}",
                        "Precision": f"{m.get('precision_macro', 0):.4f}",
                        "Recall": f"{m.get('recall_macro', 0):.4f}",
                        "ROC-AUC": f"{m.get('roc_auc_macro', 'N/A')}",
                        "CV F1": f"{m.get('cv_f1_mean', 0):.4f} ± {m.get('cv_f1_std', 0):.4f}",
                    })

            if comparison_data:
                import pandas as pd
                df = pd.DataFrame(comparison_data)
                st.dataframe(df, use_container_width=True, hide_index=True)

            # Per-class metrics for selected model
            if selected_model in metrics and isinstance(metrics[selected_model], dict):
                model_data = metrics[selected_model]

                col1, col2 = st.columns(2)

                with col1:
                    # Confusion Matrix
                    st.markdown("#### 🧮 Confusion Matrix")
                    cm = model_data.get("confusion_matrix", [])
                    if cm:
                        labels = metrics.get("class_labels", ["Low", "Medium", "High", "Critical"])
                        fig = go.Figure(data=go.Heatmap(
                            z=cm,
                            x=labels,
                            y=labels,
                            colorscale="RdYlGn_r",
                            text=[[str(v) for v in row] for row in cm],
                            texttemplate="%{text}",
                            textfont={"size": 16, "color": "#ffffff"},
                        ))
                        fig.update_layout(
                            xaxis_title="Predicted",
                            yaxis_title="Actual",
                            height=350,
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            font={"color": "#e0e0e0"},
                            margin=dict(t=20, b=40),
                        )
                        st.plotly_chart(fig, use_container_width=True, key="confusion_matrix")

                with col2:
                    # Per-class bar chart
                    st.markdown("#### 📈 Per-Class Metrics")
                    per_class = model_data.get("per_class", {})
                    if per_class:
                        classes = list(per_class.keys())
                        f1_scores = [per_class[c]["f1"] for c in classes]
                        precisions = [per_class[c]["precision"] for c in classes]
                        recalls = [per_class[c]["recall"] for c in classes]

                        fig = go.Figure()
                        fig.add_trace(go.Bar(name="Precision", x=classes, y=precisions, marker_color="#667eea"))
                        fig.add_trace(go.Bar(name="Recall", x=classes, y=recalls, marker_color="#764ba2"))
                        fig.add_trace(go.Bar(name="F1 Score", x=classes, y=f1_scores, marker_color="#f093fb"))

                        fig.update_layout(
                            barmode="group",
                            height=350,
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            font={"color": "#e0e0e0"},
                            xaxis={"gridcolor": "#333"},
                            yaxis={"gridcolor": "#333", "range": [0, 1.05]},
                            legend={"font": {"color": "#b0bec5"}},
                            margin=dict(t=20, b=20),
                        )
                        st.plotly_chart(fig, use_container_width=True, key="per_class_chart")

            # Feature Importance
            st.markdown("#### 🎯 Feature Importance")
            feature_names = metrics.get("feature_names", [])
            if feature_names and selected_model in metrics:
                st.info("Feature importance is derived from the trained model. Top features shown below based on SHAP analysis.")

                # Show feature list
                feature_cols = st.columns(4)
                for i, feat in enumerate(feature_names[:20]):
                    with feature_cols[i % 4]:
                        st.markdown(f"- `{feat}`")

    except requests.exceptions.ConnectionError:
        st.warning("⚠️ Backend API not available.")
    except Exception as e:
        st.error(f"Error: {str(e)}")


def render_doctor_workload():
    """Doctor workload heatmap and capacity management."""
    st.markdown("### 👨‍⚕️ Doctor Workload")

    try:
        resp = requests.get(f"{API_URL}/api/analytics/doctor-workload", timeout=10)
        if resp.status_code == 200:
            doctors = resp.json().get("workload", [])

            if doctors:
                # Workload bars
                for doc in doctors:
                    load = doc.get("current_load", 0)
                    cap = doc.get("max_capacity", 1)
                    util = doc.get("utilization", 0)
                    color = "#4CAF50" if util < 60 else "#FF9800" if util < 85 else "#F44336"

                    st.markdown(f"""
                    <div style="background: #1e1e2e; border-radius: 10px; padding: 14px 18px; margin-bottom: 10px;
                                display: flex; align-items: center; justify-content: space-between;
                                border: 1px solid #333;">
                        <div style="min-width: 200px;">
                            <div style="color: #e0e0e0; font-weight: 600; font-size: 15px;">{doc['name']}</div>
                            <div style="color: #78909c; font-size: 12px;">{doc['role']} • {doc.get('specialty', 'N/A')}</div>
                        </div>
                        <div style="flex: 1; margin: 0 20px;">
                            <div style="width: 100%; height: 12px; background: #263238; border-radius: 6px; overflow: hidden;">
                                <div style="width: {min(util, 100)}%; height: 100%; background: linear-gradient(90deg, {color}, {color}aa); 
                                            border-radius: 6px; transition: width 0.5s ease;"></div>
                            </div>
                        </div>
                        <div style="text-align: right; min-width: 100px;">
                            <div style="color: {color}; font-weight: 700; font-size: 18px;">{load}/{cap}</div>
                            <div style="color: #78909c; font-size: 11px;">{util:.0f}% utilized</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                # Heatmap
                st.markdown("---")
                st.markdown("#### 🗺️ Workload Heatmap")
                import pandas as pd

                heatmap_data = []
                for doc in doctors:
                    heatmap_data.append({
                        "Doctor": doc["name"].replace("Dr. ", ""),
                        "Role": doc["role"],
                        "Load": doc.get("current_load", 0),
                        "Capacity": doc.get("max_capacity", 1),
                        "Utilization": doc.get("utilization", 0),
                    })

                df = pd.DataFrame(heatmap_data)

                fig = go.Figure(data=go.Heatmap(
                    z=[df["Utilization"].tolist()],
                    x=df["Doctor"].tolist(),
                    y=["Utilization %"],
                    colorscale=[[0, "#1B5E20"], [0.5, "#FF9800"], [1, "#B71C1C"]],
                    text=[[f"{v:.0f}%" for v in df["Utilization"].tolist()]],
                    texttemplate="%{text}",
                    textfont={"size": 14},
                    zmin=0, zmax=100,
                ))
                fig.update_layout(
                    height=120,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font={"color": "#e0e0e0"},
                    margin=dict(t=10, b=30, l=10, r=10),
                    xaxis={"side": "bottom"},
                )
                st.plotly_chart(fig, use_container_width=True, key="workload_heatmap")

            else:
                st.info("No doctor data available.")

    except requests.exceptions.ConnectionError:
        st.warning("⚠️ Backend API not available.")
    except Exception as e:
        st.error(f"Error: {str(e)}")


def render_audit_log():
    """Paginated audit log viewer."""
    st.markdown("### 📋 Audit Log")

    col1, col2 = st.columns([2, 1])
    with col1:
        action_filter = st.selectbox(
            "Filter by Action",
            ["All", "patient_registered", "patient_assigned", "patient_escalated",
             "patient_overridden", "status_changed", "emergency_alert_created",
             "bulk_import", "patient_reassessed"]
        )
    with col2:
        if st.button("🔄 Refresh", key="refresh_audit", use_container_width=True):
            st.rerun()

    try:
        params = {"limit": 50}
        if action_filter != "All":
            params["action"] = action_filter

        resp = requests.get(f"{API_URL}/api/audit-log", params=params, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            logs = data.get("logs", [])
            total = data.get("total", 0)

            st.markdown(f"**Showing {len(logs)} of {total} entries**")

            if logs:
                import pandas as pd

                log_rows = []
                for log in logs:
                    details = log.get("details", {}) or {}
                    log_rows.append({
                        "Timestamp": log.get("timestamp", "")[:19],
                        "Action": log.get("action", ""),
                        "Entity": log.get("entity_type", ""),
                        "Details": json.dumps(details)[:100] if details else "",
                        "Role": log.get("user_role", ""),
                    })

                df = pd.DataFrame(log_rows)
                st.dataframe(df, use_container_width=True, hide_index=True)
            else:
                st.info("No audit log entries found.")

    except requests.exceptions.ConnectionError:
        st.warning("⚠️ Backend API not available.")
    except Exception as e:
        st.error(f"Error: {str(e)}")


def render_export_panel():
    """Data export options."""
    st.markdown("### 📥 Export Data")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 📄 Patient Data (CSV)")
        if st.button("📥 Export All Patients", use_container_width=True):
            try:
                resp = requests.get(f"{API_URL}/api/export/patients-csv", timeout=15)
                if resp.status_code == 200:
                    data = resp.json()
                    csv_data = data.get("csv_data", "")
                    count = data.get("count", 0)
                    st.download_button(
                        f"⬇️ Download CSV ({count} patients)",
                        csv_data,
                        file_name="medrisk_patients_export.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
            except:
                st.error("Export failed.")

    with col2:
        st.markdown("#### 📊 Analytics Report (CSV)")
        if st.button("📥 Export Analytics", use_container_width=True):
            try:
                # Gather analytics data
                risk_resp = requests.get(f"{API_URL}/api/analytics/risk-distribution", timeout=10)
                doc_resp = requests.get(f"{API_URL}/api/analytics/doctor-workload", timeout=10)

                analytics = {}
                if risk_resp.status_code == 200:
                    analytics["risk_distribution"] = risk_resp.json().get("distribution", [])
                if doc_resp.status_code == 200:
                    analytics["doctor_workload"] = doc_resp.json().get("workload", [])

                from utils.report_generator import generate_analytics_csv
                csv_data = generate_analytics_csv(analytics)
                st.download_button(
                    "⬇️ Download Analytics CSV",
                    csv_data,
                    file_name="medrisk_analytics_export.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
            except Exception as e:
                st.error(f"Export failed: {str(e)}")
