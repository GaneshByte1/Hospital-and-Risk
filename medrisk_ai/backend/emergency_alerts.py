"""
MedRisk AI — Emergency Alert Detection System
Monitors patient vitals against critical thresholds and generates alerts.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from datetime import datetime
from sqlalchemy.orm import Session

from database.db_models import Alert, Patient, AuditLog
from config import EMERGENCY_THRESHOLDS


class EmergencyDetector:
    """Detects emergency conditions based on vital sign thresholds."""

    def check_vitals(self, patient_data: dict) -> tuple:
        """
        Check patient vitals against emergency thresholds.
        Returns (is_emergency: bool, triggers: list[dict])
        """
        triggers = []
        t = EMERGENCY_THRESHOLDS

        checks = [
            ("spo2", lambda v: v < t["spo2_low"],
             f"SpO2 < {t['spo2_low']}%", "SpO2"),
            ("heart_rate", lambda v: v > t["heart_rate_high"],
             f"HR > {t['heart_rate_high']} bpm", "Heart Rate (High)"),
            ("heart_rate", lambda v: v < t["heart_rate_low"],
             f"HR < {t['heart_rate_low']} bpm", "Heart Rate (Low)"),
            ("blood_pressure_sys", lambda v: v > t["systolic_bp_high"],
             f"SBP > {t['systolic_bp_high']} mmHg", "Systolic BP (High)"),
            ("blood_pressure_sys", lambda v: v < t["systolic_bp_low"],
             f"SBP < {t['systolic_bp_low']} mmHg", "Systolic BP (Low)"),
            ("temperature", lambda v: v > t["temperature_high"],
             f"Temp > {t['temperature_high']}°C", "Temperature (High)"),
            ("temperature", lambda v: v < t["temperature_low"],
             f"Temp < {t['temperature_low']}°C", "Temperature (Low)"),
            ("respiratory_rate", lambda v: v > t["respiratory_rate_high"],
             f"RR > {t['respiratory_rate_high']}/min", "Resp Rate (High)"),
            ("respiratory_rate", lambda v: v < t["respiratory_rate_low"],
             f"RR < {t['respiratory_rate_low']}/min", "Resp Rate (Low)"),
        ]

        for vital_key, check_fn, threshold_desc, vital_name in checks:
            value = patient_data.get(vital_key)
            if value is not None:
                try:
                    if check_fn(float(value)):
                        triggers.append({
                            "vital": vital_name,
                            "value": value,
                            "threshold": threshold_desc,
                            "severity": "Critical",
                        })
                except (ValueError, TypeError):
                    pass

        return len(triggers) > 0, triggers

    def create_alert(self, db: Session, patient: Patient, triggers: list) -> Alert:
        """Create an emergency alert record in the database."""
        trigger_descriptions = [
            f"{t['vital']}: {t['value']} ({t['threshold']})" for t in triggers
        ]
        trigger_reason = "EMERGENCY — " + "; ".join(trigger_descriptions)

        alert = Alert(
            patient_id=patient.id,
            severity="Critical",
            trigger_reason=trigger_reason,
            trigger_vitals=triggers,
            status="Active",
        )
        db.add(alert)

        # Mark patient as emergency
        patient.is_emergency = True
        patient.emergency_triggers = triggers

        # Audit log
        audit = AuditLog(
            action="emergency_alert_created",
            entity_type="alert",
            entity_id=patient.id,
            details={
                "patient_name": patient.name,
                "triggers": trigger_descriptions,
                "severity": "Critical",
            },
            user_role="system",
        )
        db.add(audit)

        db.commit()
        return alert

    def acknowledge_alert(self, db: Session, alert_id: str, acknowledged_by: str) -> dict:
        """Mark an alert as acknowledged."""
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        if not alert:
            return {"success": False, "error": "Alert not found"}

        alert.status = "Acknowledged"
        alert.acknowledged_by = acknowledged_by
        alert.acknowledged_at = datetime.utcnow()

        # Audit log
        audit = AuditLog(
            action="alert_acknowledged",
            entity_type="alert",
            entity_id=alert_id,
            details={
                "acknowledged_by": acknowledged_by,
                "patient_id": alert.patient_id,
            },
            user_role="Supervisor",
        )
        db.add(audit)

        db.commit()
        return {"success": True, "alert_id": alert_id, "status": "Acknowledged"}

    def resolve_alert(self, db: Session, alert_id: str) -> dict:
        """Mark an alert as resolved."""
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        if not alert:
            return {"success": False, "error": "Alert not found"}

        alert.status = "Resolved"
        db.commit()
        return {"success": True, "alert_id": alert_id, "status": "Resolved"}

    def get_active_alerts(self, db: Session) -> list:
        """Get all active (unacknowledged) alerts."""
        alerts = db.query(Alert).filter(
            Alert.status == "Active"
        ).order_by(Alert.created_at.desc()).all()
        return [a.to_dict() for a in alerts]

    def get_all_alerts(self, db: Session, limit: int = 50) -> list:
        """Get all alerts with optional limit."""
        alerts = db.query(Alert).order_by(
            Alert.created_at.desc()
        ).limit(limit).all()
        return [a.to_dict() for a in alerts]


# Singleton
_detector = None

def get_emergency_detector() -> EmergencyDetector:
    global _detector
    if _detector is None:
        _detector = EmergencyDetector()
    return _detector
