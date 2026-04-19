"""
MedRisk AI — Smart Triage & Doctor Assignment Engine
Assigns patients to doctors based on risk category, load balancing, and emergency rules.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from datetime import datetime
from sqlalchemy.orm import Session

from database.db_models import Doctor, Patient, Assignment, AuditLog
from config import RISK_TO_DOCTOR_TIER, DOCTOR_MAX_CAPACITY


class TriageEngine:
    """
    Smart triage engine that assigns patients to doctors based on:
    1. Risk category → doctor tier mapping
    2. Load balancing within tier (shortest queue)
    3. Capacity overflow escalation
    4. Emergency overrides
    """

    TIER_ESCALATION = {
        "General": "Specialist",
        "Specialist": "Supervisor",
        "Supervisor": "Supervisor",  # Can't escalate further
    }

    def assign_patient(self, db: Session, patient: Patient) -> dict:
        """
        Assign a patient to the most appropriate doctor.
        Returns assignment details dict.
        """
        risk_category = patient.risk_category or "Medium"
        target_tier = RISK_TO_DOCTOR_TIER.get(risk_category, "General")

        # Emergency override → always Supervisor
        if patient.is_emergency:
            target_tier = "Supervisor"
            risk_category = "Critical"

        # Find available doctor in target tier
        assignment_result = self._find_doctor_in_tier(db, target_tier, patient)

        if assignment_result is None:
            # Escalate to next tier
            escalated_tier = self.TIER_ESCALATION.get(target_tier, "Supervisor")
            if escalated_tier != target_tier:
                assignment_result = self._find_doctor_in_tier(db, escalated_tier, patient)
                if assignment_result:
                    assignment_result["reason"] = (
                        f"Escalated from {target_tier} tier (all {target_tier} doctors at capacity) → {escalated_tier}"
                    )
                    assignment_result["action"] = "escalated"

        if assignment_result is None:
            # Last resort: assign to any available doctor
            assignment_result = self._find_any_available_doctor(db, patient)

        if assignment_result is None:
            return {
                "success": False,
                "error": "No available doctors in the system",
                "patient_id": patient.id,
            }

        # Execute assignment
        doctor = assignment_result["doctor"]
        reason = assignment_result.get("reason", f"Assigned to {doctor.role} based on {risk_category} risk level")
        action = assignment_result.get("action", "assigned")

        # Update patient
        patient.assigned_doctor_id = doctor.id
        patient.assignment_reason = reason
        patient.status = "Waiting"

        # Calculate queue position
        queue_count = db.query(Patient).filter(
            Patient.assigned_doctor_id == doctor.id,
            Patient.status.in_(["Waiting", "In Progress"])
        ).count()
        patient.queue_position = queue_count

        # Create assignment record
        assignment = Assignment(
            patient_id=patient.id,
            doctor_id=doctor.id,
            risk_category=risk_category,
            risk_score=patient.risk_score,
            reason=reason,
            action=action,
        )
        db.add(assignment)

        # Audit log
        audit = AuditLog(
            action=f"patient_{action}",
            entity_type="assignment",
            entity_id=patient.id,
            details={
                "patient_name": patient.name,
                "doctor_name": doctor.name,
                "doctor_role": doctor.role,
                "risk_category": risk_category,
                "risk_score": patient.risk_score,
                "reason": reason,
                "is_emergency": patient.is_emergency,
            },
            user_role="system",
        )
        db.add(audit)

        db.commit()

        return {
            "success": True,
            "patient_id": patient.id,
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "doctor_role": doctor.role,
            "risk_category": risk_category,
            "reason": reason,
            "action": action,
            "queue_position": patient.queue_position,
            "is_emergency": patient.is_emergency,
        }

    def _find_doctor_in_tier(self, db: Session, tier: str, patient: Patient):
        """Find the doctor with shortest queue in the specified tier."""
        doctors = db.query(Doctor).filter(
            Doctor.role == tier,
            Doctor.is_available == True
        ).all()

        if not doctors:
            return None

        max_cap = DOCTOR_MAX_CAPACITY.get(tier, 8)

        # Find doctor with shortest queue (below capacity)
        best_doctor = None
        min_load = float('inf')

        for doc in doctors:
            current_load = db.query(Patient).filter(
                Patient.assigned_doctor_id == doc.id,
                Patient.status.in_(["Waiting", "In Progress"])
            ).count()

            if current_load < max_cap and current_load < min_load:
                min_load = current_load
                best_doctor = doc

        if best_doctor is None:
            return None

        return {
            "doctor": best_doctor,
            "reason": f"Assigned to {best_doctor.role} Dr. {best_doctor.name.split('.')[-1].strip()} — "
                      f"{'EMERGENCY: ' if patient.is_emergency else ''}"
                      f"{patient.risk_category} risk, lowest queue load ({min_load} patients)",
            "action": "assigned",
        }

    def _find_any_available_doctor(self, db: Session, patient: Patient):
        """Last resort: find any doctor with available capacity."""
        for tier in ["Supervisor", "Specialist", "General"]:
            result = self._find_doctor_in_tier(db, tier, patient)
            if result:
                result["reason"] = f"Emergency fallback: assigned to {tier} (all primary tiers at capacity)"
                result["action"] = "escalated"
                return result
        return None

    def reassign_patient(self, db: Session, patient: Patient, new_doctor_id: str, reason: str, user_role: str = "Supervisor") -> dict:
        """Override: Reassign a patient to a specific doctor."""
        new_doctor = db.query(Doctor).filter(Doctor.id == new_doctor_id).first()
        if not new_doctor:
            return {"success": False, "error": "Doctor not found"}

        old_doctor_id = patient.assigned_doctor_id
        old_doctor = db.query(Doctor).filter(Doctor.id == old_doctor_id).first() if old_doctor_id else None

        patient.assigned_doctor_id = new_doctor.id
        patient.assignment_reason = f"Override by {user_role}: {reason}"
        patient.status = "Waiting"

        # Recalculate queue position
        queue_count = db.query(Patient).filter(
            Patient.assigned_doctor_id == new_doctor.id,
            Patient.status.in_(["Waiting", "In Progress"])
        ).count()
        patient.queue_position = queue_count

        # Assignment record
        assignment = Assignment(
            patient_id=patient.id,
            doctor_id=new_doctor.id,
            risk_category=patient.risk_category,
            risk_score=patient.risk_score,
            reason=f"Override by {user_role}: {reason}",
            action="overridden",
        )
        db.add(assignment)

        # Audit log
        audit = AuditLog(
            action="patient_overridden",
            entity_type="assignment",
            entity_id=patient.id,
            details={
                "patient_name": patient.name,
                "old_doctor": old_doctor.name if old_doctor else "None",
                "new_doctor": new_doctor.name,
                "reason": reason,
                "override_by": user_role,
            },
            user_role=user_role,
        )
        db.add(audit)

        db.commit()

        return {
            "success": True,
            "patient_id": patient.id,
            "new_doctor": new_doctor.name,
            "old_doctor": old_doctor.name if old_doctor else "None",
            "reason": reason,
        }

    def escalate_patient(self, db: Session, patient: Patient, reason: str, user_role: str = "Doctor") -> dict:
        """Escalate a patient one tier up."""
        current_doctor = patient.assigned_doctor
        if not current_doctor:
            return {"success": False, "error": "Patient not assigned to any doctor"}

        current_tier = current_doctor.role
        next_tier = self.TIER_ESCALATION.get(current_tier, "Supervisor")

        if next_tier == current_tier:
            return {"success": False, "error": "Patient is already at the highest tier (Supervisor)"}

        patient.status = "Escalated"

        # Find doctor in next tier
        result = self._find_doctor_in_tier(db, next_tier, patient)
        if result is None:
            return {"success": False, "error": f"No available {next_tier} doctors"}

        new_doctor = result["doctor"]
        patient.assigned_doctor_id = new_doctor.id
        patient.assignment_reason = f"Escalated from {current_tier} by {user_role}: {reason}"
        patient.status = "Waiting"

        # Recalculate queue
        queue_count = db.query(Patient).filter(
            Patient.assigned_doctor_id == new_doctor.id,
            Patient.status.in_(["Waiting", "In Progress"])
        ).count()
        patient.queue_position = queue_count

        # Assignment record
        assignment = Assignment(
            patient_id=patient.id,
            doctor_id=new_doctor.id,
            risk_category=patient.risk_category,
            risk_score=patient.risk_score,
            reason=f"Escalated from {current_doctor.name} ({current_tier}): {reason}",
            action="escalated",
        )
        db.add(assignment)

        # Audit log
        audit = AuditLog(
            action="patient_escalated",
            entity_type="assignment",
            entity_id=patient.id,
            details={
                "patient_name": patient.name,
                "from_doctor": current_doctor.name,
                "from_tier": current_tier,
                "to_doctor": new_doctor.name,
                "to_tier": next_tier,
                "reason": reason,
            },
            user_role=user_role,
        )
        db.add(audit)

        db.commit()

        return {
            "success": True,
            "patient_id": patient.id,
            "from_doctor": current_doctor.name,
            "to_doctor": new_doctor.name,
            "from_tier": current_tier,
            "to_tier": next_tier,
            "reason": reason,
        }


# Singleton
_triage_engine = None

def get_triage_engine() -> TriageEngine:
    global _triage_engine
    if _triage_engine is None:
        _triage_engine = TriageEngine()
    return _triage_engine
