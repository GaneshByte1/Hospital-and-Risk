"""
MedRisk AI — AI Copilot Service (Grok xAI)
Wraps the Grok API (OpenAI-compatible) for clinical decision support.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from typing import Optional
from config import XAI_API_KEY, XAI_BASE_URL, XAI_MODEL, COPILOT_SYSTEM_PROMPT

try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


class CopilotService:
    """
    AI Copilot powered by Grok (xAI).
    Uses OpenAI-compatible API format.
    
    Two modes:
    - Mode 1 (Patient Data): When patient context is provided
    - Mode 2 (Medical Knowledge): General medical queries
    """

    def __init__(self):
        self.client = None
        self.is_available = False

        if not HAS_OPENAI:
            print("[COPILOT] openai package not installed. Copilot unavailable.")
            return

        if not XAI_API_KEY or XAI_API_KEY == "your_xai_api_key_here":
            print("[COPILOT] XAI_API_KEY not configured. Running in mock mode.")
            return

        try:
            self.client = OpenAI(
                api_key=XAI_API_KEY,
                base_url=XAI_BASE_URL,
            )
            self.is_available = True
            print(f"[COPILOT] Initialized with model: {XAI_MODEL}")
        except Exception as e:
            print(f"[COPILOT] Failed to initialize: {e}")

    def chat(self, query: str, patient_context: Optional[dict] = None) -> dict:
        """
        Send a query to the Copilot.
        
        Args:
            query: The user's question
            patient_context: Optional dict with patient data, prediction, SHAP explanation
            
        Returns:
            dict with 'response', 'source_tag', 'success'
        """
        if not self.is_available:
            return self._mock_response(query, patient_context)

        # Build context message
        messages = [{"role": "system", "content": COPILOT_SYSTEM_PROMPT}]

        if patient_context:
            context_str = self._format_patient_context(patient_context)
            messages.append({
                "role": "system",
                "content": f"PATIENT CONTEXT:\n{context_str}"
            })
            source_tag = "[Patient Data]"
        else:
            source_tag = "[Medical Knowledge]"

        messages.append({"role": "user", "content": query})

        try:
            response = self.client.chat.completions.create(
                model=XAI_MODEL,
                messages=messages,
                max_tokens=1024,
                temperature=0.3,
            )

            reply = response.choices[0].message.content

            return {
                "response": reply,
                "source_tag": source_tag,
                "success": True,
                "model": XAI_MODEL,
            }

        except Exception as e:
            return {
                "response": f"Copilot error: {str(e)}",
                "source_tag": source_tag,
                "success": False,
                "error": str(e),
            }

    def _format_patient_context(self, ctx: dict) -> str:
        """Format patient data into a context string for the prompt."""
        parts = []

        # Patient basics
        if "patient" in ctx:
            p = ctx["patient"]
            parts.append(f"Patient: {p.get('name', 'Unknown')}, Age: {p.get('age', 'N/A')}, Gender: {p.get('gender', 'N/A')}")
            parts.append(f"Chief Complaint: {p.get('chief_complaint', 'N/A')}")
            parts.append(f"Symptom Severity: {p.get('symptoms_severity', 'N/A')}")
            parts.append(f"Medical History: {p.get('medical_history', 'None')}")
            parts.append(f"Current Medications: {p.get('current_medications', 'None')}")

        # Vitals
        if "vitals" in ctx or "patient" in ctx:
            v = ctx.get("vitals", ctx.get("patient", {}))
            vitals_str = (
                f"Vitals — HR: {v.get('heart_rate', 'N/A')} bpm, "
                f"BP: {v.get('blood_pressure_sys', 'N/A')}/{v.get('blood_pressure_dia', 'N/A')} mmHg, "
                f"SpO2: {v.get('spo2', 'N/A')}%, "
                f"Temp: {v.get('temperature', 'N/A')}°C, "
                f"RR: {v.get('respiratory_rate', 'N/A')}/min, "
                f"Glucose: {v.get('blood_glucose', 'N/A')} mg/dL"
            )
            parts.append(vitals_str)

        # Risk prediction
        if "prediction" in ctx:
            pred = ctx["prediction"]
            parts.append(f"ML Risk Score: {pred.get('risk_score', 'N/A')} ({pred.get('risk_category', 'N/A')})")
            parts.append(f"Confidence: {pred.get('confidence', 'N/A')}")
            if pred.get("is_emergency"):
                parts.append(f"⚠ EMERGENCY: {', '.join(pred.get('emergency_triggers', []))}")

        # SHAP explanation
        if "shap_explanation" in ctx:
            shap = ctx["shap_explanation"]
            if isinstance(shap, dict):
                parts.append(f"SHAP Explanation: {shap.get('human_explanation', 'N/A')}")
                top_feats = shap.get("top_features", [])
                if top_feats:
                    feat_strs = [f"{f['feature']}: {f['importance']:.3f}" for f in top_feats[:5]]
                    parts.append(f"Top Features: {', '.join(feat_strs)}")

        # Assignment
        if "assignment" in ctx:
            a = ctx["assignment"]
            parts.append(f"Assigned to: {a.get('doctor_name', 'N/A')} ({a.get('doctor_role', 'N/A')})")
            parts.append(f"Assignment Reason: {a.get('reason', 'N/A')}")
            parts.append(f"Status: {a.get('status', 'N/A')}")

        return "\n".join(parts)

    def _mock_response(self, query: str, patient_context: Optional[dict] = None) -> dict:
        """Generate a mock response when API is unavailable."""
        query_lower = query.lower()

        if patient_context:
            source_tag = "[Patient Data]"
            patient = patient_context.get("patient", {})
            prediction = patient_context.get("prediction", {})
            name = patient.get("name", "the patient")
            risk = prediction.get("risk_category", "Unknown")
            score = prediction.get("risk_score", "N/A")

            if "why" in query_lower and ("risk" in query_lower or "high" in query_lower):
                shap_data = patient_context.get("shap_explanation", {})
                explanation = shap_data.get("human_explanation", "Based on the combination of vital signs and medical history.") if shap_data else "Based on the combination of vital signs and medical history."
                response = (
                    f"**{name}** was classified as **{risk} Risk** (score: {score}).\n\n"
                    f"{explanation}\n\n"
                    f"Key vitals: HR {patient.get('heart_rate', 'N/A')} bpm, "
                    f"SpO2 {patient.get('spo2', 'N/A')}%, "
                    f"BP {patient.get('blood_pressure_sys', 'N/A')}/{patient.get('blood_pressure_dia', 'N/A')} mmHg.\n\n"
                    f"*[Mock response — configure XAI_API_KEY for live Copilot]*"
                )
            elif "summar" in query_lower:
                response = (
                    f"**Clinical Summary for {name}:**\n\n"
                    f"- Age: {patient.get('age', 'N/A')}, Gender: {patient.get('gender', 'N/A')}\n"
                    f"- Chief Complaint: {patient.get('chief_complaint', 'N/A')}\n"
                    f"- Severity: {patient.get('symptoms_severity', 'N/A')}\n"
                    f"- Risk Level: {risk} (Score: {score})\n"
                    f"- Medical History: {patient.get('medical_history', 'None')}\n\n"
                    f"*[Mock response — configure XAI_API_KEY for live Copilot]*"
                )
            else:
                response = (
                    f"Regarding {name} ({risk} risk, score: {score}):\n\n"
                    f"Based on the available clinical data, I can provide analysis of their "
                    f"vitals and risk factors. For specific clinical decisions, please consult "
                    f"the attending physician.\n\n"
                    f"*[Mock response — configure XAI_API_KEY for live Copilot]*"
                )
        else:
            source_tag = "[Medical Knowledge]"
            if "spo2" in query_lower or "oxygen" in query_lower:
                response = (
                    "**SpO2 (Peripheral Oxygen Saturation)**\n\n"
                    "SpO2 below 90% indicates **hypoxemia**, meaning the blood has insufficient oxygen:\n"
                    "- **95–100%**: Normal range\n"
                    "- **90–94%**: Mild hypoxemia — supplemental oxygen may be needed\n"
                    "- **<90%**: Significant hypoxemia — requires immediate medical intervention\n"
                    "- **<88%**: Critical — emergency threshold in this system\n\n"
                    "Common causes include pneumonia, COPD, PE, asthma, and cardiac conditions.\n\n"
                    "*[Mock response — configure XAI_API_KEY for live Copilot]*"
                )
            elif "blood pressure" in query_lower or "bp" in query_lower:
                response = (
                    "**Blood Pressure Interpretation**\n\n"
                    "- **Normal**: <120/80 mmHg\n"
                    "- **Elevated**: 120–129/<80\n"
                    "- **Stage 1 HTN**: 130–139 / 80–89\n"
                    "- **Stage 2 HTN**: ≥140/≥90\n"
                    "- **Crisis**: >180/>120 — requires emergency care\n\n"
                    "*[Mock response — configure XAI_API_KEY for live Copilot]*"
                )
            else:
                response = (
                    f"I can answer general medical knowledge questions about vital signs, "
                    f"conditions, and clinical concepts. Please note that I provide educational "
                    f"information only — not clinical diagnoses.\n\n"
                    f"*[Mock response — configure XAI_API_KEY for live Copilot]*"
                )

        return {
            "response": response,
            "source_tag": source_tag,
            "success": True,
            "model": "mock",
        }


# Singleton
_copilot = None

def get_copilot() -> CopilotService:
    global _copilot
    if _copilot is None:
        _copilot = CopilotService()
    return _copilot
