"""
MedRisk AI — SQLAlchemy ORM Models
Defines all database tables: Patient, Doctor, Assignment, AuditLog, Alert
"""
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Text, DateTime, Boolean,
    ForeignKey, Enum as SQLEnum, JSON
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


def generate_uuid():
    return str(uuid.uuid4())


class Patient(Base):
    __tablename__ = "patients"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    timestamp = Column(DateTime, default=datetime.utcnow)
    name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String(20), nullable=False)
    chief_complaint = Column(Text, nullable=True)
    symptoms_severity = Column(String(20), nullable=False, default="Mild")

    # Vitals
    heart_rate = Column(Integer, nullable=False)
    blood_pressure_sys = Column(Integer, nullable=False)
    blood_pressure_dia = Column(Integer, nullable=False)
    spo2 = Column(Float, nullable=False)
    temperature = Column(Float, nullable=False)
    respiratory_rate = Column(Integer, nullable=False)
    blood_glucose = Column(Float, nullable=True)

    # History
    medical_history = Column(Text, nullable=True)  # Comma-separated
    current_medications = Column(Text, nullable=True)

    # ML Prediction Results
    risk_score = Column(Float, nullable=True)
    risk_category = Column(String(20), nullable=True)
    prediction_confidence = Column(Float, nullable=True)
    shap_explanation = Column(JSON, nullable=True)  # Top features + values
    model_used = Column(String(30), nullable=True)

    # Assignment
    assigned_doctor_id = Column(String(36), ForeignKey("doctors.id"), nullable=True)
    assignment_reason = Column(Text, nullable=True)
    status = Column(String(20), default="Waiting")  # Waiting, In Progress, Completed, Escalated
    queue_position = Column(Integer, nullable=True)

    # Emergency flags
    is_emergency = Column(Boolean, default=False)
    emergency_triggers = Column(JSON, nullable=True)  # List of triggered thresholds

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    assigned_doctor = relationship("Doctor", back_populates="patients")
    assignments = relationship("Assignment", back_populates="patient")
    alerts = relationship("Alert", back_populates="patient")

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "name": self.name,
            "age": self.age,
            "gender": self.gender,
            "chief_complaint": self.chief_complaint,
            "symptoms_severity": self.symptoms_severity,
            "heart_rate": self.heart_rate,
            "blood_pressure_sys": self.blood_pressure_sys,
            "blood_pressure_dia": self.blood_pressure_dia,
            "spo2": self.spo2,
            "temperature": self.temperature,
            "respiratory_rate": self.respiratory_rate,
            "blood_glucose": self.blood_glucose,
            "medical_history": self.medical_history,
            "current_medications": self.current_medications,
            "risk_score": self.risk_score,
            "risk_category": self.risk_category,
            "prediction_confidence": self.prediction_confidence,
            "shap_explanation": self.shap_explanation,
            "model_used": self.model_used,
            "assigned_doctor_id": self.assigned_doctor_id,
            "assigned_doctor": self.assigned_doctor.name if self.assigned_doctor else None,
            "assignment_reason": self.assignment_reason,
            "status": self.status,
            "queue_position": self.queue_position,
            "is_emergency": self.is_emergency,
            "emergency_triggers": self.emergency_triggers,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False)  # General, Specialist, Supervisor
    specialty = Column(String(100), nullable=True)
    max_capacity = Column(Integer, default=8)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    patients = relationship("Patient", back_populates="assigned_doctor")
    assignments = relationship("Assignment", back_populates="doctor")

    @property
    def current_load(self):
        return len([p for p in self.patients if p.status in ("Waiting", "In Progress")])

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "specialty": self.specialty,
            "max_capacity": self.max_capacity,
            "current_load": self.current_load,
            "is_available": self.is_available,
            "utilization": round(self.current_load / self.max_capacity * 100, 1) if self.max_capacity > 0 else 0,
        }


class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    patient_id = Column(String(36), ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(String(36), ForeignKey("doctors.id"), nullable=False)
    risk_category = Column(String(20), nullable=False)
    risk_score = Column(Float, nullable=True)
    reason = Column(Text, nullable=True)
    action = Column(String(30), nullable=False)  # assigned, escalated, reassigned, overridden
    timestamp = Column(DateTime, default=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="assignments")
    doctor = relationship("Doctor", back_populates="assignments")

    def to_dict(self):
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "patient_name": self.patient.name if self.patient else None,
            "doctor_id": self.doctor_id,
            "doctor_name": self.doctor.name if self.doctor else None,
            "risk_category": self.risk_category,
            "risk_score": self.risk_score,
            "reason": self.reason,
            "action": self.action,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    action = Column(String(50), nullable=False)  # patient_registered, assigned, escalated, status_changed, etc.
    entity_type = Column(String(30), nullable=False)  # patient, doctor, assignment, alert
    entity_id = Column(String(36), nullable=True)
    details = Column(JSON, nullable=True)
    user_role = Column(String(30), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "details": self.details,
            "user_role": self.user_role,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    patient_id = Column(String(36), ForeignKey("patients.id"), nullable=False)
    severity = Column(String(20), nullable=False, default="Critical")  # Critical, Warning
    trigger_reason = Column(Text, nullable=False)
    trigger_vitals = Column(JSON, nullable=True)  # Which vitals triggered
    status = Column(String(20), default="Active")  # Active, Acknowledged, Resolved
    acknowledged_by = Column(String(100), nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="alerts")

    def to_dict(self):
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "patient_name": self.patient.name if self.patient else None,
            "severity": self.severity,
            "trigger_reason": self.trigger_reason,
            "trigger_vitals": self.trigger_vitals,
            "status": self.status,
            "acknowledged_by": self.acknowledged_by,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
