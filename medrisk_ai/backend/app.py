"""
MedRisk AI — FastAPI Backend Application
All REST API endpoints for the hospital management system.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json
from datetime import datetime
from typing import Optional, List
from pathlib import Path

from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
import pandas as pd
import io

from config import (
    API_HOST, API_PORT, TRAINING_METRICS_PATH, ACTIVE_MODEL,
    get_risk_category
)
from database import init_db, get_db, get_session
from database.db_models import Patient, Doctor, Assignment, AuditLog, Alert
from backend.risk_prediction import get_predictor
from backend.doctor_assignment import get_triage_engine
from backend.emergency_alerts import get_emergency_detector
from backend.copilot_ai import get_copilot
from utils.report_generator import generate_patient_csv, generate_analytics_csv

# ─── FastAPI App ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="MedRisk AI",
    description="AI-Powered Hospital Intelligence & Risk Prediction System",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Startup Events ───────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    print("[API] Initializing database...")
    init_db()
    print("[API] Loading ML models...")
    predictor = get_predictor()
    if predictor.is_ready():
        print("[API] ML models loaded successfully.")
    else:
        print("[API] WARNING: ML models not loaded. Run train_model.py first.")
    print("[API] MedRisk AI backend ready.")


# ─── Pydantic Schemas ─────────────────────────────────────────────────────────
class PatientCreate(BaseModel):
    name: str
    age: int = Field(ge=0, le=120)
    gender: str
    chief_complaint: Optional[str] = None
    symptoms_severity: str = "Mild"
    heart_rate: int = Field(ge=20, le=250)
    blood_pressure_sys: int = Field(ge=50, le=300)
    blood_pressure_dia: int = Field(ge=20, le=200)
    spo2: float = Field(ge=50, le=100)
    temperature: float = Field(ge=30, le=45)
    respiratory_rate: int = Field(ge=4, le=60)
    blood_glucose: Optional[float] = None
    medical_history: Optional[str] = "None"
    current_medications: Optional[str] = "None"


class PatientStatusUpdate(BaseModel):
    status: str  # Waiting, In Progress, Completed, Escalated


class EscalateRequest(BaseModel):
    reason: str
    user_role: str = "Doctor"


class ReassignRequest(BaseModel):
    new_doctor_id: str
    reason: str
    user_role: str = "Supervisor"


class CopilotQuery(BaseModel):
    query: str
    patient_id: Optional[str] = None


class ModelSwitchRequest(BaseModel):
    model_name: str  # logistic, random_forest, xgboost


# ─── Health Check ──────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"status": "ok", "app": "MedRisk AI", "version": "1.0.0"}


@app.get("/api/health")
def health_check():
    predictor = get_predictor()
    return {
        "status": "healthy",
        "ml_model_loaded": predictor.is_ready(),
        "active_model": predictor.model_name,
        "timestamp": datetime.utcnow().isoformat(),
    }


# ─── Patient Endpoints ────────────────────────────────────────────────────────
@app.post("/api/patients")
def register_patient(patient_data: PatientCreate, db: Session = Depends(get_db)):
    """Register a new patient, run ML prediction, and auto-assign a doctor."""
    # Create patient record
    patient = Patient(
        name=patient_data.name,
        age=patient_data.age,
        gender=patient_data.gender,
        chief_complaint=patient_data.chief_complaint,
        symptoms_severity=patient_data.symptoms_severity,
        heart_rate=patient_data.heart_rate,
        blood_pressure_sys=patient_data.blood_pressure_sys,
        blood_pressure_dia=patient_data.blood_pressure_dia,
        spo2=patient_data.spo2,
        temperature=patient_data.temperature,
        respiratory_rate=patient_data.respiratory_rate,
        blood_glucose=patient_data.blood_glucose,
        medical_history=patient_data.medical_history,
        current_medications=patient_data.current_medications,
    )

    # Run ML prediction
    predictor = get_predictor()
    pred_data = patient_data.model_dump()
    prediction = predictor.predict(pred_data)

    patient.risk_score = prediction.get("risk_score", 0.5)
    patient.risk_category = prediction.get("risk_category", "Medium")
    patient.prediction_confidence = prediction.get("confidence", 0.0)
    patient.shap_explanation = prediction.get("shap_explanation")
    patient.model_used = prediction.get("model_used", ACTIVE_MODEL)

    # Check emergency
    if prediction.get("is_emergency"):
        patient.is_emergency = True
        patient.emergency_triggers = prediction.get("emergency_triggers", [])

        # Create emergency alert
        detector = get_emergency_detector()
        _, triggers = detector.check_vitals(pred_data)
        if triggers:
            db.add(patient)
            db.flush()
            detector.create_alert(db, patient, triggers)

    db.add(patient)
    db.flush()

    # Audit log for registration
    audit = AuditLog(
        action="patient_registered",
        entity_type="patient",
        entity_id=patient.id,
        details={"name": patient.name, "risk_category": patient.risk_category},
        user_role="Receptionist",
    )
    db.add(audit)
    db.commit()

    # Auto-assign doctor
    triage = get_triage_engine()
    assignment = triage.assign_patient(db, patient)

    db.refresh(patient)

    return {
        "patient": patient.to_dict(),
        "prediction": prediction,
        "assignment": assignment,
    }


@app.post("/api/patients/bulk")
async def bulk_import_patients(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Bulk import patients from CSV file."""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")

    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading CSV: {str(e)}")

    # Required columns
    required_cols = ["name", "age", "gender", "heart_rate", "blood_pressure_sys",
                     "blood_pressure_dia", "spo2", "temperature", "respiratory_rate"]
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {missing}")

    results = {"success": 0, "errors": [], "patients": []}
    predictor = get_predictor()
    triage = get_triage_engine()
    detector = get_emergency_detector()

    for idx, row in df.iterrows():
        try:
            patient = Patient(
                name=str(row.get("name", f"Patient {idx+1}")),
                age=int(row["age"]),
                gender=str(row["gender"]),
                chief_complaint=str(row.get("chief_complaint", "")),
                symptoms_severity=str(row.get("symptoms_severity", "Mild")),
                heart_rate=int(row["heart_rate"]),
                blood_pressure_sys=int(row["blood_pressure_sys"]),
                blood_pressure_dia=int(row["blood_pressure_dia"]),
                spo2=float(row["spo2"]),
                temperature=float(row["temperature"]),
                respiratory_rate=int(row["respiratory_rate"]),
                blood_glucose=float(row["blood_glucose"]) if pd.notna(row.get("blood_glucose")) else None,
                medical_history=str(row.get("medical_history", "None")),
                current_medications=str(row.get("current_medications", "None")),
            )

            # Predict
            pred_data = row.to_dict()
            prediction = predictor.predict(pred_data)
            patient.risk_score = prediction.get("risk_score", 0.5)
            patient.risk_category = prediction.get("risk_category", "Medium")
            patient.prediction_confidence = prediction.get("confidence", 0.0)
            patient.shap_explanation = prediction.get("shap_explanation")
            patient.model_used = prediction.get("model_used")

            if prediction.get("is_emergency"):
                patient.is_emergency = True
                patient.emergency_triggers = prediction.get("emergency_triggers", [])

            db.add(patient)
            db.flush()

            # Emergency alert
            if patient.is_emergency:
                _, triggers = detector.check_vitals(pred_data)
                if triggers:
                    detector.create_alert(db, patient, triggers)

            # Assign
            triage.assign_patient(db, patient)
            results["success"] += 1
            results["patients"].append({"name": patient.name, "id": patient.id, "risk": patient.risk_category})

        except Exception as e:
            results["errors"].append({"row": idx + 1, "error": str(e)})

    db.commit()

    # Audit
    audit = AuditLog(
        action="bulk_import",
        entity_type="patient",
        details={"total": len(df), "success": results["success"], "errors": len(results["errors"])},
        user_role="Receptionist",
    )
    db.add(audit)
    db.commit()

    return results


@app.get("/api/patients")
def list_patients(
    status: Optional[str] = None,
    risk_category: Optional[str] = None,
    doctor_id: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(default=100, le=500),
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """List patients with optional filtering."""
    query = db.query(Patient)

    if status:
        query = query.filter(Patient.status == status)
    if risk_category:
        query = query.filter(Patient.risk_category == risk_category)
    if doctor_id:
        query = query.filter(Patient.assigned_doctor_id == doctor_id)
    if search:
        query = query.filter(Patient.name.ilike(f"%{search}%"))

    total = query.count()
    patients = query.order_by(Patient.created_at.desc()).offset(offset).limit(limit).all()

    return {
        "patients": [p.to_dict() for p in patients],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@app.get("/api/patients/{patient_id}")
def get_patient(patient_id: str, db: Session = Depends(get_db)):
    """Get a single patient with full details."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    return patient.to_dict()


@app.put("/api/patients/{patient_id}")
def update_patient(patient_id: str, update_data: PatientCreate, db: Session = Depends(get_db)):
    """Update patient vitals and re-run prediction."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Update fields
    for field, value in update_data.model_dump().items():
        if hasattr(patient, field) and value is not None:
            setattr(patient, field, value)

    patient.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(patient)

    return patient.to_dict()


@app.put("/api/patients/{patient_id}/status")
def update_patient_status(patient_id: str, status_update: PatientStatusUpdate, db: Session = Depends(get_db)):
    """Change patient status."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    old_status = patient.status
    patient.status = status_update.status
    patient.updated_at = datetime.utcnow()

    # Audit
    audit = AuditLog(
        action="status_changed",
        entity_type="patient",
        entity_id=patient_id,
        details={"old_status": old_status, "new_status": status_update.status, "patient_name": patient.name},
        user_role="Doctor",
    )
    db.add(audit)
    db.commit()

    return {"success": True, "patient_id": patient_id, "old_status": old_status, "new_status": status_update.status}


@app.post("/api/patients/{patient_id}/reassess")
def reassess_patient(patient_id: str, db: Session = Depends(get_db)):
    """Re-run ML prediction with current vitals."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    predictor = get_predictor()
    patient_dict = patient.to_dict()
    prediction = predictor.predict(patient_dict)

    old_risk = patient.risk_category
    patient.risk_score = prediction.get("risk_score", patient.risk_score)
    patient.risk_category = prediction.get("risk_category", patient.risk_category)
    patient.prediction_confidence = prediction.get("confidence", patient.prediction_confidence)
    patient.shap_explanation = prediction.get("shap_explanation")
    patient.updated_at = datetime.utcnow()

    # Check if emergency
    if prediction.get("is_emergency"):
        patient.is_emergency = True
        patient.emergency_triggers = prediction.get("emergency_triggers", [])
        detector = get_emergency_detector()
        _, triggers = detector.check_vitals(patient_dict)
        if triggers:
            detector.create_alert(db, patient, triggers)

    # Audit
    audit = AuditLog(
        action="patient_reassessed",
        entity_type="patient",
        entity_id=patient_id,
        details={
            "old_risk": old_risk,
            "new_risk": patient.risk_category,
            "old_score": round(float(patient.risk_score or 0), 4),
        },
        user_role="Doctor",
    )
    db.add(audit)
    db.commit()
    db.refresh(patient)

    return {
        "patient": patient.to_dict(),
        "prediction": prediction,
        "risk_changed": old_risk != patient.risk_category,
        "old_risk": old_risk,
    }


@app.post("/api/patients/{patient_id}/escalate")
def escalate_patient(patient_id: str, req: EscalateRequest, db: Session = Depends(get_db)):
    """Escalate a patient to the next tier."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    triage = get_triage_engine()
    result = triage.escalate_patient(db, patient, req.reason, req.user_role)
    return result


@app.post("/api/patients/{patient_id}/reassign")
def reassign_patient(patient_id: str, req: ReassignRequest, db: Session = Depends(get_db)):
    """Override: Reassign patient to a specific doctor."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    triage = get_triage_engine()
    result = triage.reassign_patient(db, patient, req.new_doctor_id, req.reason, req.user_role)
    return result


# ─── Doctor Endpoints ──────────────────────────────────────────────────────────
@app.get("/api/doctors")
def list_doctors(db: Session = Depends(get_db)):
    """List all doctors with current workload."""
    doctors = db.query(Doctor).all()
    return {"doctors": [d.to_dict() for d in doctors]}


@app.get("/api/doctors/{doctor_id}/queue")
def get_doctor_queue(doctor_id: str, db: Session = Depends(get_db)):
    """Get patients assigned to a specific doctor."""
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    patients = db.query(Patient).filter(
        Patient.assigned_doctor_id == doctor_id,
        Patient.status.in_(["Waiting", "In Progress"])
    ).order_by(Patient.created_at.asc()).all()

    return {
        "doctor": doctor.to_dict(),
        "queue": [p.to_dict() for p in patients],
        "queue_length": len(patients),
    }


# ─── Analytics Endpoints ──────────────────────────────────────────────────────
@app.get("/api/analytics/risk-distribution")
def risk_distribution(db: Session = Depends(get_db)):
    """Risk category distribution."""
    patients = db.query(Patient).all()
    total = len(patients)
    dist = {}
    for p in patients:
        cat = p.risk_category or "Unknown"
        dist[cat] = dist.get(cat, 0) + 1

    result = []
    for cat in ["Low", "Medium", "High", "Critical"]:
        count = dist.get(cat, 0)
        result.append({
            "category": cat,
            "count": count,
            "percentage": (count / total * 100) if total > 0 else 0,
        })

    return {"distribution": result, "total": total}


@app.get("/api/analytics/intake-volume")
def intake_volume(db: Session = Depends(get_db)):
    """Patient intake volume by day."""
    patients = db.query(Patient).order_by(Patient.created_at).all()

    daily = {}
    for p in patients:
        day = p.created_at.strftime("%Y-%m-%d") if p.created_at else "Unknown"
        daily[day] = daily.get(day, 0) + 1

    return {"intake_volume": [{"date": k, "count": v} for k, v in sorted(daily.items())]}


@app.get("/api/analytics/doctor-workload")
def doctor_workload(db: Session = Depends(get_db)):
    """Doctor workload summary."""
    doctors = db.query(Doctor).all()
    return {"workload": [d.to_dict() for d in doctors]}


@app.get("/api/analytics/model-metrics")
def model_metrics():
    """ML model training metrics."""
    if not TRAINING_METRICS_PATH.exists():
        return {"error": "Training metrics not found. Run train_model.py first."}

    with open(TRAINING_METRICS_PATH) as f:
        metrics = json.load(f)

    return metrics


@app.get("/api/analytics/escalation-rate")
def escalation_rate(db: Session = Depends(get_db)):
    """Escalation statistics."""
    total_assignments = db.query(Assignment).count()
    escalations = db.query(Assignment).filter(Assignment.action == "escalated").count()
    overrides = db.query(Assignment).filter(Assignment.action == "overridden").count()

    return {
        "total_assignments": total_assignments,
        "escalations": escalations,
        "overrides": overrides,
        "escalation_rate": round(escalations / total_assignments * 100, 2) if total_assignments > 0 else 0,
    }


@app.get("/api/analytics/summary")
def analytics_summary(db: Session = Depends(get_db)):
    """Full analytics summary for admin dashboard."""
    total_patients = db.query(Patient).count()
    waiting = db.query(Patient).filter(Patient.status == "Waiting").count()
    in_progress = db.query(Patient).filter(Patient.status == "In Progress").count()
    completed = db.query(Patient).filter(Patient.status == "Completed").count()
    escalated = db.query(Patient).filter(Patient.status == "Escalated").count()
    emergencies = db.query(Patient).filter(Patient.is_emergency == True).count()
    active_alerts = db.query(Alert).filter(Alert.status == "Active").count()

    return {
        "total_patients": total_patients,
        "by_status": {
            "waiting": waiting,
            "in_progress": in_progress,
            "completed": completed,
            "escalated": escalated,
        },
        "emergencies": emergencies,
        "active_alerts": active_alerts,
    }


# ─── Audit Log ─────────────────────────────────────────────────────────────────
@app.get("/api/audit-log")
def audit_log(
    action: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Paginated audit log."""
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)

    total = query.count()
    logs = query.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()

    return {
        "logs": [l.to_dict() for l in logs],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


# ─── Alert Endpoints ──────────────────────────────────────────────────────────
@app.get("/api/alerts")
def get_alerts(status: Optional[str] = None, db: Session = Depends(get_db)):
    """Get emergency alerts."""
    detector = get_emergency_detector()
    if status == "active":
        return {"alerts": detector.get_active_alerts(db)}
    return {"alerts": detector.get_all_alerts(db)}


@app.put("/api/alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: str, acknowledged_by: str = "Supervisor", db: Session = Depends(get_db)):
    """Acknowledge an alert."""
    detector = get_emergency_detector()
    return detector.acknowledge_alert(db, alert_id, acknowledged_by)


# ─── Admin Endpoints ──────────────────────────────────────────────────────────
@app.post("/api/admin/switch-model")
def switch_model(req: ModelSwitchRequest):
    """Switch active ML model."""
    valid_models = ["logistic", "random_forest", "xgboost"]
    if req.model_name not in valid_models:
        raise HTTPException(status_code=400, detail=f"Invalid model. Options: {valid_models}")

    predictor = get_predictor()
    success = predictor.switch_model(req.model_name)

    return {
        "success": success,
        "active_model": predictor.model_name,
        "is_ready": predictor.is_ready(),
    }


# ─── Copilot Endpoint ─────────────────────────────────────────────────────────
@app.post("/api/copilot/chat")
def copilot_chat(req: CopilotQuery, db: Session = Depends(get_db)):
    """AI Copilot chat endpoint."""
    copilot = get_copilot()
    patient_context = None

    if req.patient_id:
        patient = db.query(Patient).filter(Patient.id == req.patient_id).first()
        if patient:
            patient_dict = patient.to_dict()
            predictor = get_predictor()
            prediction = predictor.predict(patient_dict)

            patient_context = {
                "patient": patient_dict,
                "prediction": prediction,
                "shap_explanation": prediction.get("shap_explanation"),
                "assignment": {
                    "doctor_name": patient_dict.get("assigned_doctor", "Unassigned"),
                    "doctor_role": patient.assigned_doctor.role if patient.assigned_doctor else "N/A",
                    "reason": patient_dict.get("assignment_reason", "N/A"),
                    "status": patient_dict.get("status", "N/A"),
                },
            }

    result = copilot.chat(req.query, patient_context)
    return result


# ─── Export Endpoints ──────────────────────────────────────────────────────────
@app.get("/api/export/patients-csv")
def export_patients_csv(db: Session = Depends(get_db)):
    """Export all patients as CSV."""
    patients = db.query(Patient).all()
    csv_data = generate_patient_csv([p.to_dict() for p in patients])
    return {"csv_data": csv_data, "count": len(patients)}


# ─── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app:app", host=API_HOST, port=API_PORT, reload=True)
