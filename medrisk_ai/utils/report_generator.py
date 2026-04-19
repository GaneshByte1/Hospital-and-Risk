"""
MedRisk AI — Report Generator
Exports analytics reports as CSV and PDF.
"""
import io
import csv
from datetime import datetime
from typing import Optional

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


def generate_patient_csv(patients: list) -> str:
    """Generate a CSV string from patient records."""
    if not patients:
        return ""

    output = io.StringIO()
    fields = [
        "id", "name", "age", "gender", "chief_complaint", "symptoms_severity",
        "heart_rate", "blood_pressure_sys", "blood_pressure_dia", "spo2",
        "temperature", "respiratory_rate", "blood_glucose", "medical_history",
        "risk_score", "risk_category", "assigned_doctor", "status", "created_at"
    ]

    writer = csv.DictWriter(output, fieldnames=fields, extrasaction='ignore')
    writer.writeheader()
    for p in patients:
        row = p if isinstance(p, dict) else p.to_dict()
        writer.writerow(row)

    return output.getvalue()


def generate_analytics_csv(analytics_data: dict) -> str:
    """Generate a CSV report of hospital analytics."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["MedRisk AI — Hospital Analytics Report"])
    writer.writerow([f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"])
    writer.writerow([])

    # Risk distribution
    if "risk_distribution" in analytics_data:
        writer.writerow(["Risk Distribution"])
        writer.writerow(["Category", "Count", "Percentage"])
        for item in analytics_data["risk_distribution"]:
            writer.writerow([item["category"], item["count"], f"{item['percentage']:.1f}%"])
        writer.writerow([])

    # Doctor workload
    if "doctor_workload" in analytics_data:
        writer.writerow(["Doctor Workload"])
        writer.writerow(["Doctor", "Role", "Current Load", "Max Capacity", "Utilization"])
        for doc in analytics_data["doctor_workload"]:
            writer.writerow([doc["name"], doc["role"], doc["current_load"],
                           doc["max_capacity"], f"{doc['utilization']:.1f}%"])
        writer.writerow([])

    # Model metrics
    if "model_metrics" in analytics_data:
        writer.writerow(["Model Performance"])
        metrics = analytics_data["model_metrics"]
        writer.writerow(["Model", "Accuracy", "F1 Score", "ROC-AUC"])
        for model_name in ["logistic", "random_forest", "xgboost"]:
            if model_name in metrics and isinstance(metrics[model_name], dict):
                m = metrics[model_name]
                writer.writerow([m.get("model_name", model_name),
                               m.get("accuracy", "N/A"),
                               m.get("f1_macro", "N/A"),
                               m.get("roc_auc_macro", "N/A")])

    return output.getvalue()


def generate_pdf_report(analytics_data: dict, filename: str = "medrisk_report.pdf") -> Optional[bytes]:
    """Generate a PDF analytics report. Returns bytes or None if reportlab unavailable."""
    if not HAS_REPORTLAB:
        return None

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5*inch, bottomMargin=0.5*inch)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    title_style = ParagraphStyle(
        'CustomTitle', parent=styles['Heading1'],
        fontSize=20, spaceAfter=20, textColor=colors.HexColor('#1a237e')
    )
    elements.append(Paragraph("MedRisk AI — Hospital Analytics Report", title_style))
    elements.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
    elements.append(Spacer(1, 20))

    # Risk Distribution Table
    if "risk_distribution" in analytics_data:
        elements.append(Paragraph("Risk Distribution", styles['Heading2']))
        data = [["Category", "Count", "Percentage"]]
        for item in analytics_data["risk_distribution"]:
            data.append([item["category"], str(item["count"]), f"{item['percentage']:.1f}%"])

        table = Table(data, colWidths=[150, 100, 100])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f5f5f5')),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#bdbdbd')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 20))

    # Doctor Workload Table
    if "doctor_workload" in analytics_data:
        elements.append(Paragraph("Doctor Workload", styles['Heading2']))
        data = [["Doctor", "Role", "Load", "Capacity", "Utilization"]]
        for doc in analytics_data["doctor_workload"]:
            data.append([doc["name"], doc["role"], str(doc["current_load"]),
                        str(doc["max_capacity"]), f"{doc['utilization']:.1f}%"])

        table = Table(data, colWidths=[120, 80, 60, 70, 80])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d47a1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#bdbdbd')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#e3f2fd')]),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 20))

    doc.build(elements)
    return buffer.getvalue()
