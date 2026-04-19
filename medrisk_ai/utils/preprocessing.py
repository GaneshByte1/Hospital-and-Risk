"""
MedRisk AI — Preprocessing Pipeline
Feature engineering, imputation, scaling, encoding for ML risk prediction.
"""
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler, LabelEncoder
import joblib
from pathlib import Path


class PreprocessingPipeline:
    """
    Full preprocessing pipeline for patient vitals → ML features.
    Supports fit/transform pattern for training vs. inference.
    """

    # Numeric features used by the model
    NUMERIC_FEATURES = [
        "age", "heart_rate", "blood_pressure_sys", "blood_pressure_dia",
        "spo2", "temperature", "respiratory_rate", "blood_glucose"
    ]

    # Categorical features
    CATEGORICAL_FEATURES = ["gender", "symptoms_severity"]

    # Medical history options for multi-hot encoding
    HISTORY_OPTIONS = [
        "Diabetes", "Hypertension", "CAD", "COPD",
        "Asthma", "CKD", "Stroke", "Cancer", "Heart Failure"
    ]

    def __init__(self):
        self.scaler = StandardScaler()
        self.numeric_medians = {}
        self.categorical_modes = {}
        self.iqr_bounds = {}
        self.is_fitted = False

    def fit(self, df: pd.DataFrame):
        """Fit the pipeline on training data."""
        df = df.copy()

        # 1. Compute medians for imputation
        for col in self.NUMERIC_FEATURES:
            if col in df.columns:
                self.numeric_medians[col] = df[col].median()

        # 2. Compute modes for categorical imputation
        for col in self.CATEGORICAL_FEATURES:
            if col in df.columns:
                self.categorical_modes[col] = df[col].mode().iloc[0] if not df[col].mode().empty else "Unknown"

        # 3. Compute IQR bounds for outlier capping
        for col in self.NUMERIC_FEATURES:
            if col in df.columns and col != "blood_glucose":
                q1 = df[col].quantile(0.01)
                q3 = df[col].quantile(0.99)
                iqr = q3 - q1
                self.iqr_bounds[col] = {
                    "lower": q1 - 1.5 * iqr,
                    "upper": q3 + 1.5 * iqr
                }

        # 4. Fit scaler on transformed features
        transformed = self._transform_internal(df)
        feature_cols = [c for c in transformed.columns if c not in ["risk_score", "risk_category", "patient_id", "timestamp", "name", "chief_complaint", "current_medications", "medical_history"]]
        numeric_cols = [c for c in feature_cols if transformed[c].dtype in ['float64', 'int64', 'float32', 'int32']]
        self.scaler.fit(transformed[numeric_cols])
        self.feature_names = feature_cols
        self.numeric_cols = numeric_cols

        self.is_fitted = True
        return self

    def transform(self, df: pd.DataFrame, include_target: bool = False) -> pd.DataFrame:
        """Transform data using fitted pipeline."""
        if not self.is_fitted:
            raise ValueError("Pipeline must be fitted before transform.")

        transformed = self._transform_internal(df)

        # Scale numeric features
        numeric_cols = [c for c in self.numeric_cols if c in transformed.columns]
        transformed[numeric_cols] = self.scaler.transform(transformed[numeric_cols])

        # Select feature columns
        feature_cols = [c for c in self.feature_names if c in transformed.columns]
        result = transformed[feature_cols].copy()

        if include_target and "risk_category" in df.columns:
            result["risk_category"] = df["risk_category"].values

        return result

    def _transform_internal(self, df: pd.DataFrame) -> pd.DataFrame:
        """Internal transformation logic (before scaling)."""
        df = df.copy()

        # ── Step 1: Impute missing values ──
        for col in self.NUMERIC_FEATURES:
            if col in df.columns:
                median_val = self.numeric_medians.get(col, df[col].median())
                df[col] = df[col].fillna(median_val)

        for col in self.CATEGORICAL_FEATURES:
            if col in df.columns:
                mode_val = self.categorical_modes.get(col, "Unknown")
                df[col] = df[col].fillna(mode_val)

        # ── Step 2: Outlier capping (IQR method) ──
        for col, bounds in self.iqr_bounds.items():
            if col in df.columns:
                df[col] = df[col].clip(lower=bounds["lower"], upper=bounds["upper"])

        # ── Step 3: Feature engineering ──
        # Shock Index
        df["shock_index"] = df["heart_rate"] / df["blood_pressure_sys"].replace(0, 1)

        # Hypoxia flag
        df["hypoxia_flag"] = (df["spo2"] < 92).astype(int)

        # Fever flag
        df["fever_flag"] = (df["temperature"] > 38.5).astype(int)

        # Age-risk tier
        df["age_tier"] = pd.cut(
            df["age"],
            bins=[0, 5, 18, 45, 65, 120],
            labels=[4, 1, 0, 2, 3]  # pediatric=4(high), young=1, middle=2, elderly=3
        ).astype(int)

        # Vital abnormality count
        df["vital_abnormality_count"] = (
            (df["heart_rate"] > 100).astype(int) +
            (df["heart_rate"] < 55).astype(int) +
            (df["spo2"] < 95).astype(int) +
            (df["blood_pressure_sys"] > 140).astype(int) +
            (df["blood_pressure_sys"] < 90).astype(int) +
            (df["temperature"] > 38.5).astype(int) +
            (df["temperature"] < 35.5).astype(int) +
            (df["respiratory_rate"] > 22).astype(int) +
            (df["respiratory_rate"] < 10).astype(int)
        )

        # Pulse pressure
        df["pulse_pressure"] = df["blood_pressure_sys"] - df["blood_pressure_dia"]

        # Mean arterial pressure
        df["mean_arterial_pressure"] = df["blood_pressure_dia"] + (df["pulse_pressure"] / 3)

        # ── Step 4: One-hot encode categoricals ──
        # Gender
        df["gender_male"] = (df["gender"] == "Male").astype(int)
        df["gender_female"] = (df["gender"] == "Female").astype(int)

        # Symptom severity
        for sev in ["Mild", "Moderate", "Severe", "Critical"]:
            df[f"severity_{sev.lower()}"] = (df["symptoms_severity"] == sev).astype(int)

        # ── Step 5: Multi-hot encode medical history ──
        if "medical_history" in df.columns:
            for condition in self.HISTORY_OPTIONS:
                col_name = f"history_{condition.lower().replace(' ', '_')}"
                df[col_name] = df["medical_history"].fillna("").str.contains(condition, case=False).astype(int)

        # ── Drop non-feature columns ──
        drop_cols = ["name", "patient_id", "timestamp", "chief_complaint",
                     "current_medications", "medical_history", "gender", "symptoms_severity",
                     "risk_score", "risk_category"]
        df = df.drop(columns=[c for c in drop_cols if c in df.columns], errors='ignore')

        return df

    def transform_single(self, patient_data: dict) -> pd.DataFrame:
        """Transform a single patient record (dict) into model-ready features."""
        df = pd.DataFrame([patient_data])
        return self.transform(df)

    def get_feature_names(self) -> list:
        """Return list of feature names after transformation."""
        return self.feature_names if self.is_fitted else []

    def save(self, path: Path):
        """Save the fitted pipeline to disk."""
        joblib.dump(self, path)
        print(f"[PREPROCESSOR] Saved to {path}")

    @staticmethod
    def load(path: Path) -> 'PreprocessingPipeline':
        """Load a fitted pipeline from disk."""
        pipeline = joblib.load(path)
        print(f"[PREPROCESSOR] Loaded from {path}")
        return pipeline
