"""
MedRisk AI — Central Configuration
All thresholds, paths, constants, and environment config.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ─── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
DATABASE_DIR = BASE_DIR / "database"

# ─── Database ──────────────────────────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATABASE_DIR / 'hospital.db'}")

# ─── AI Copilot (Grok xAI) ────────────────────────────────────────────────────
XAI_API_KEY = os.getenv("XAI_API_KEY", "")
XAI_BASE_URL = "https://api.x.ai/v1"
XAI_MODEL = os.getenv("XAI_MODEL", "grok-3-mini-fast")

COPILOT_SYSTEM_PROMPT = """You are MedRisk Copilot, a clinical AI assistant embedded in a hospital management system. 
You have access to patient records, ML risk predictions, SHAP explanations, and doctor 
assignment data. When a patient context is provided, use it to give specific, grounded 
answers. When no patient context is provided, answer using general medical knowledge. 
Always be concise, clinically accurate, and avoid alarming language. Never diagnose — 
only summarize, explain, and support decision-making."""

# ─── Risk Category Thresholds ─────────────────────────────────────────────────
RISK_THRESHOLDS = {
    "low": (0.00, 0.35),
    "medium": (0.35, 0.65),
    "high": (0.65, 0.85),
    "critical": (0.85, 1.00),
}

def get_risk_category(score: float) -> str:
    """Map a risk score (0.0–1.0) to a risk category string."""
    if score < 0.35:
        return "Low"
    elif score < 0.65:
        return "Medium"
    elif score < 0.85:
        return "High"
    else:
        return "Critical"

# ─── Emergency Detection Thresholds ───────────────────────────────────────────
EMERGENCY_THRESHOLDS = {
    "spo2_low": 88.0,
    "heart_rate_high": 135,
    "heart_rate_low": 40,
    "systolic_bp_high": 190,
    "systolic_bp_low": 80,
    "temperature_high": 40.0,
    "temperature_low": 35.0,
    "respiratory_rate_high": 30,
    "respiratory_rate_low": 8,
}

# ─── Doctor Assignment ────────────────────────────────────────────────────────
RISK_TO_DOCTOR_TIER = {
    "Low": "General",
    "Medium": "Specialist",
    "High": "Supervisor",
    "Critical": "Supervisor",
}

# Max patients per doctor before escalation
DOCTOR_MAX_CAPACITY = {
    "General": 8,
    "Specialist": 6,
    "Supervisor": 4,
}

# ─── Default Doctor Roster (seeded on first run) ──────────────────────────────
DEFAULT_DOCTORS = [
    {"name": "Dr. Sarah Chen", "role": "General", "specialty": "General Medicine", "max_capacity": 8},
    {"name": "Dr. James Patel", "role": "General", "specialty": "General Medicine", "max_capacity": 8},
    {"name": "Dr. Emily Rodriguez", "role": "General", "specialty": "General Medicine", "max_capacity": 8},
    {"name": "Dr. Michael Okafor", "role": "Specialist", "specialty": "Internal Medicine", "max_capacity": 6},
    {"name": "Dr. Aisha Khan", "role": "Specialist", "specialty": "Cardiology", "max_capacity": 6},
    {"name": "Dr. Robert Yamamoto", "role": "Supervisor", "specialty": "Critical Care", "max_capacity": 4},
]

# ─── ML Model Config ──────────────────────────────────────────────────────────
ACTIVE_MODEL = os.getenv("ACTIVE_MODEL", "random_forest")  # logistic, random_forest, xgboost
MODEL_PATHS = {
    "logistic": MODELS_DIR / "logistic_model.pkl",
    "random_forest": MODELS_DIR / "random_forest_model.pkl",
    "xgboost": MODELS_DIR / "xgboost_model.pkl",
}
SCALER_PATH = MODELS_DIR / "scaler.pkl"
PREPROCESSOR_PATH = MODELS_DIR / "preprocessor.pkl"
TRAINING_METRICS_PATH = MODELS_DIR / "training_metrics.json"
SHAP_EXPLAINER_PATHS = {
    "logistic": MODELS_DIR / "shap_explainer_lr.pkl",
    "random_forest": MODELS_DIR / "shap_explainer_rf.pkl",
    "xgboost": MODELS_DIR / "shap_explainer_xgb.pkl",
}

# ─── Synthetic Data Config ─────────────────────────────────────────────────────
SYNTHETIC_DATA_PATH = DATA_DIR / "synthetic_patients.csv"
SYNTHETIC_DATA_SIZE = 2200

# ─── Medical History Options ──────────────────────────────────────────────────
MEDICAL_HISTORY_OPTIONS = [
    "None", "Diabetes", "Hypertension", "CAD", "COPD",
    "Asthma", "CKD", "Stroke", "Cancer", "Heart Failure"
]

SYMPTOM_SEVERITY_LEVELS = ["Mild", "Moderate", "Severe", "Critical"]

# ─── FastAPI Config ───────────────────────────────────────────────────────────
API_HOST = os.getenv("API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("API_PORT", "8000"))

# ─── Streamlit Config ─────────────────────────────────────────────────────────
STREAMLIT_PORT = int(os.getenv("STREAMLIT_PORT", "8501"))
