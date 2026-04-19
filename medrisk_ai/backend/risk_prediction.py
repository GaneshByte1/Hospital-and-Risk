"""
MedRisk AI — Risk Prediction Inference Service
Loads trained models, runs predictions, generates SHAP explanations.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from typing import Optional

from config import (
    MODEL_PATHS, PREPROCESSOR_PATH, SHAP_EXPLAINER_PATHS,
    MODELS_DIR, ACTIVE_MODEL, EMERGENCY_THRESHOLDS,
    get_risk_category
)

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False


class RiskPredictor:
    """
    ML inference service for patient risk prediction.
    Supports hot-swapping between models and SHAP explainability.
    """

    def __init__(self, model_name: str = None):
        self.model_name = model_name or ACTIVE_MODEL
        self.model = None
        self.pipeline = None
        self.label_encoder = None
        self.feature_names = None
        self.shap_explainer = None
        self._loaded = False
        self._load()

    def _load(self):
        """Load model, pipeline, and SHAP explainer."""
        try:
            # Load preprocessing pipeline
            if PREPROCESSOR_PATH.exists():
                self.pipeline = joblib.load(PREPROCESSOR_PATH)
                print(f"[PREDICTOR] Loaded preprocessor from {PREPROCESSOR_PATH}")
            else:
                raise FileNotFoundError(f"Preprocessor not found: {PREPROCESSOR_PATH}")

            # Load model
            model_path = MODEL_PATHS.get(self.model_name)
            if model_path and model_path.exists():
                self.model = joblib.load(model_path)
                print(f"[PREDICTOR] Loaded model '{self.model_name}' from {model_path}")
            else:
                raise FileNotFoundError(f"Model not found: {model_path}")

            # Load label encoder
            le_path = MODELS_DIR / "label_encoder.pkl"
            if le_path.exists():
                self.label_encoder = joblib.load(le_path)

            # Load feature names
            fn_path = MODELS_DIR / "feature_names.pkl"
            if fn_path.exists():
                self.feature_names = joblib.load(fn_path)

            # Load SHAP explainer
            if HAS_SHAP:
                shap_path = SHAP_EXPLAINER_PATHS.get(self.model_name)
                if shap_path and shap_path.exists():
                    self.shap_explainer = joblib.load(shap_path)
                    print(f"[PREDICTOR] Loaded SHAP explainer from {shap_path}")

            self._loaded = True

        except Exception as e:
            print(f"[PREDICTOR] Error loading: {e}")
            self._loaded = False

    def is_ready(self) -> bool:
        return self._loaded

    def switch_model(self, model_name: str):
        """Hot-swap to a different model."""
        if model_name == self.model_name and self._loaded:
            return True
        self.model_name = model_name
        self._load()
        return self._loaded

    def check_emergency(self, patient_data: dict) -> tuple:
        """
        Check if patient vitals trigger emergency thresholds.
        Returns (is_emergency: bool, triggers: list[str])
        """
        triggers = []
        thresholds = EMERGENCY_THRESHOLDS

        spo2 = patient_data.get("spo2")
        if spo2 is not None and spo2 < thresholds["spo2_low"]:
            triggers.append(f"SpO2 critically low: {spo2}% (< {thresholds['spo2_low']}%)")

        hr = patient_data.get("heart_rate")
        if hr is not None:
            if hr > thresholds["heart_rate_high"]:
                triggers.append(f"Heart rate dangerously high: {hr} bpm (> {thresholds['heart_rate_high']})")
            elif hr < thresholds["heart_rate_low"]:
                triggers.append(f"Heart rate critically low: {hr} bpm (< {thresholds['heart_rate_low']})")

        sys_bp = patient_data.get("blood_pressure_sys")
        if sys_bp is not None:
            if sys_bp > thresholds["systolic_bp_high"]:
                triggers.append(f"Systolic BP dangerously high: {sys_bp} mmHg (> {thresholds['systolic_bp_high']})")
            elif sys_bp < thresholds["systolic_bp_low"]:
                triggers.append(f"Systolic BP critically low: {sys_bp} mmHg (< {thresholds['systolic_bp_low']})")

        temp = patient_data.get("temperature")
        if temp is not None:
            if temp > thresholds["temperature_high"]:
                triggers.append(f"Temperature dangerously high: {temp}°C (> {thresholds['temperature_high']}°C)")
            elif temp < thresholds["temperature_low"]:
                triggers.append(f"Temperature critically low: {temp}°C (< {thresholds['temperature_low']}°C)")

        rr = patient_data.get("respiratory_rate")
        if rr is not None:
            if rr > thresholds["respiratory_rate_high"]:
                triggers.append(f"Respiratory rate critically high: {rr}/min (> {thresholds['respiratory_rate_high']})")
            elif rr < thresholds["respiratory_rate_low"]:
                triggers.append(f"Respiratory rate critically low: {rr}/min (< {thresholds['respiratory_rate_low']})")

        return len(triggers) > 0, triggers

    def predict(self, patient_data: dict) -> dict:
        """
        Run full prediction pipeline on a single patient record.
        Returns dict with risk_score, risk_category, confidence, shap explanation.
        """
        if not self._loaded:
            return {"error": "Model not loaded", "risk_score": 0.5, "risk_category": "Medium"}

        # Check emergency thresholds first
        is_emergency, emergency_triggers = self.check_emergency(patient_data)

        # Preprocess
        try:
            X = self.pipeline.transform_single(patient_data)
        except Exception as e:
            return {"error": f"Preprocessing failed: {str(e)}", "risk_score": 0.5, "risk_category": "Medium"}

        # Predict
        try:
            proba = self.model.predict_proba(X)[0]  # [Low, Medium, High, Critical]
            predicted_class = int(np.argmax(proba))

            # Risk score: weighted sum biased toward high-risk classes
            # Low=0, Medium=1, High=2, Critical=3
            risk_score = float(proba[1] * 0.35 + proba[2] * 0.75 + proba[3] * 1.0)
            risk_score = min(max(risk_score, 0.0), 1.0)

            # Confidence
            confidence = float(proba[predicted_class])

            # Category from score
            risk_category = get_risk_category(risk_score)

            # Emergency override
            if is_emergency:
                risk_category = "Critical"
                risk_score = max(risk_score, 0.90)
                confidence = max(confidence, 0.85)

        except Exception as e:
            return {"error": f"Prediction failed: {str(e)}", "risk_score": 0.5, "risk_category": "Medium"}

        # SHAP explanation
        shap_data = self._get_shap_explanation(X)

        result = {
            "risk_score": round(risk_score, 4),
            "risk_category": risk_category,
            "confidence": round(confidence, 4),
            "class_probabilities": {
                "Low": round(float(proba[0]), 4),
                "Medium": round(float(proba[1]), 4),
                "High": round(float(proba[2]), 4),
                "Critical": round(float(proba[3]), 4),
            },
            "model_used": self.model_name,
            "is_emergency": is_emergency,
            "emergency_triggers": emergency_triggers,
            "shap_explanation": shap_data,
        }

        return result

    def _get_shap_explanation(self, X: pd.DataFrame) -> Optional[dict]:
        """Generate SHAP explanation for the prediction."""
        if not HAS_SHAP or self.shap_explainer is None or self.feature_names is None:
            return None

        try:
            shap_values = self.shap_explainer.shap_values(X)

            # For multi-class, shap_values is a list of arrays (one per class)
            # We want the explanation for the predicted (most impactful) class
            if isinstance(shap_values, list):
                # Sum absolute SHAP values across all classes for feature importance
                combined = np.sum([np.abs(sv) for sv in shap_values], axis=0)
                shap_array = combined[0] if combined.ndim > 1 else combined
            else:
                shap_array = np.abs(shap_values[0]) if shap_values.ndim > 1 else np.abs(shap_values)

            # Get top 5 contributing features
            feature_names = self.feature_names[:len(shap_array)]
            top_indices = np.argsort(shap_array)[::-1][:5]

            top_features = []
            for idx in top_indices:
                if idx < len(feature_names):
                    feat_name = feature_names[idx]
                    feat_value = float(X.iloc[0, idx]) if idx < X.shape[1] else 0.0
                    shap_val = float(shap_array[idx])
                    top_features.append({
                        "feature": feat_name,
                        "value": round(feat_value, 3),
                        "importance": round(shap_val, 4),
                    })

            # Human-readable explanation
            explanation_parts = []
            for feat in top_features[:3]:
                name = feat["feature"].replace("_", " ").title()
                explanation_parts.append(f"{name} (impact: {feat['importance']:.3f})")

            human_explanation = f"Top contributing factors: {', '.join(explanation_parts)}"

            return {
                "top_features": top_features,
                "human_explanation": human_explanation,
            }

        except Exception as e:
            print(f"[SHAP] Error: {e}")
            return {"top_features": [], "human_explanation": "SHAP explanation unavailable."}

    def explain(self, patient_data: dict) -> str:
        """Get a human-readable explanation string for a prediction."""
        result = self.predict(patient_data)
        shap_data = result.get("shap_explanation", {})
        human = shap_data.get("human_explanation", "No explanation available.") if shap_data else "No explanation available."
        return (
            f"Risk Score: {result['risk_score']:.2f} ({result['risk_category']})\n"
            f"Confidence: {result['confidence']:.2f}\n"
            f"Model: {result['model_used']}\n"
            f"{human}"
        )


# Singleton instance
_predictor_instance = None

def get_predictor(model_name: str = None) -> RiskPredictor:
    """Get or create the global risk predictor instance."""
    global _predictor_instance
    if _predictor_instance is None or (model_name and model_name != _predictor_instance.model_name):
        _predictor_instance = RiskPredictor(model_name)
    return _predictor_instance
