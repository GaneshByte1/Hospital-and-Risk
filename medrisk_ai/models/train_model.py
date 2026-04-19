"""
MedRisk AI — Model Training Script
Trains Logistic Regression, Random Forest, and XGBoost models.
Generates SHAP explainers and saves all artifacts.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json
import warnings
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score
)
from sklearn.preprocessing import LabelEncoder
from imblearn.over_sampling import SMOTE

try:
    from xgboost import XGBClassifier
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False
    print("[WARN] XGBoost not installed. Skipping XGBoost model.")

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False
    print("[WARN] SHAP not installed. Skipping explainability.")

from config import (
    SYNTHETIC_DATA_PATH, MODELS_DIR, MODEL_PATHS,
    SCALER_PATH, PREPROCESSOR_PATH, TRAINING_METRICS_PATH,
    SHAP_EXPLAINER_PATHS
)
from utils.preprocessing import PreprocessingPipeline


def encode_target(y: pd.Series) -> tuple:
    """Encode risk categories to integers."""
    le = LabelEncoder()
    le.classes_ = np.array(["Low", "Medium", "High", "Critical"])
    y_encoded = le.transform(y)
    return y_encoded, le


def train_and_evaluate(model, model_name, X_train, X_test, y_train, y_test, le, feature_names):
    """Train a model and return comprehensive metrics."""
    print(f"\n{'='*60}")
    print(f"Training: {model_name}")
    print(f"{'='*60}")

    # Train
    model.fit(X_train, y_train)

    # Predict
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test) if hasattr(model, 'predict_proba') else None

    # Metrics
    acc = accuracy_score(y_test, y_pred)
    prec_macro = precision_score(y_test, y_pred, average='macro', zero_division=0)
    rec_macro = recall_score(y_test, y_pred, average='macro', zero_division=0)
    f1_macro = f1_score(y_test, y_pred, average='macro', zero_division=0)
    cm = confusion_matrix(y_test, y_pred).tolist()

    # Per-class metrics
    report = classification_report(y_test, y_pred, target_names=le.classes_, output_dict=True, zero_division=0)

    # ROC-AUC (one-vs-rest)
    roc_auc = None
    if y_pred_proba is not None:
        try:
            roc_auc = roc_auc_score(y_test, y_pred_proba, multi_class='ovr', average='macro')
        except Exception:
            roc_auc = None

    # Cross-validation (5-fold)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(model, X_train, y_train, cv=cv, scoring='f1_macro')

    metrics = {
        "model_name": model_name,
        "accuracy": round(acc, 4),
        "precision_macro": round(prec_macro, 4),
        "recall_macro": round(rec_macro, 4),
        "f1_macro": round(f1_macro, 4),
        "roc_auc_macro": round(roc_auc, 4) if roc_auc else None,
        "confusion_matrix": cm,
        "per_class": {
            cls: {
                "precision": round(report[cls]["precision"], 4),
                "recall": round(report[cls]["recall"], 4),
                "f1": round(report[cls]["f1-score"], 4),
                "support": int(report[cls]["support"]),
            }
            for cls in le.classes_
        },
        "cv_f1_mean": round(cv_scores.mean(), 4),
        "cv_f1_std": round(cv_scores.std(), 4),
    }

    # Print summary
    print(f"  Accuracy:      {acc:.4f}")
    print(f"  F1 (macro):    {f1_macro:.4f}")
    print(f"  ROC-AUC:       {roc_auc:.4f}" if roc_auc else "  ROC-AUC:       N/A")
    print(f"  CV F1:         {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")
    print(f"\n  Confusion Matrix:")
    print(f"  {cm}")

    return model, metrics


def generate_shap_explainer(model, model_name, X_train, feature_names):
    """Generate and save SHAP explainer for a model."""
    if not HAS_SHAP:
        return None

    print(f"\n[SHAP] Generating explainer for {model_name}...")

    try:
        if model_name == "logistic":
            explainer = shap.LinearExplainer(model, X_train)
        elif model_name in ("random_forest", "xgboost"):
            # Use a subsample for speed
            sample_size = min(200, len(X_train))
            X_sample = X_train[:sample_size] if isinstance(X_train, np.ndarray) else X_train.iloc[:sample_size]
            explainer = shap.TreeExplainer(model)
        else:
            explainer = shap.KernelExplainer(model.predict_proba, X_train[:100])

        # Save
        save_path = SHAP_EXPLAINER_PATHS.get(model_name)
        if save_path:
            joblib.dump(explainer, save_path)
            print(f"[SHAP] Saved explainer to {save_path}")

        return explainer

    except Exception as e:
        print(f"[SHAP] Error generating explainer for {model_name}: {e}")
        return None


def main():
    """Main training pipeline."""
    print("="*60)
    print("  MedRisk AI — Model Training Pipeline")
    print("="*60)

    # Ensure models directory exists
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    # ── Load data ──
    if not SYNTHETIC_DATA_PATH.exists():
        print(f"[ERROR] Data file not found: {SYNTHETIC_DATA_PATH}")
        print("[INFO] Run `python data/generate_data.py` first.")
        return

    df = pd.read_csv(SYNTHETIC_DATA_PATH)
    print(f"\n[DATA] Loaded {len(df)} patients from {SYNTHETIC_DATA_PATH}")
    print(f"[DATA] Columns: {list(df.columns)}")
    print(f"\n[DATA] Risk distribution:")
    print(df["risk_category"].value_counts().to_string())

    # ── Preprocess ──
    print("\n[PREPROCESS] Fitting preprocessing pipeline...")
    pipeline = PreprocessingPipeline()
    pipeline.fit(df)

    X = pipeline.transform(df)
    y = df["risk_category"]

    print(f"[PREPROCESS] Features shape: {X.shape}")
    print(f"[PREPROCESS] Feature names: {list(X.columns)}")

    # ── Encode target ──
    y_encoded, le = encode_target(y)

    # ── Train/test split ──
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    print(f"\n[SPLIT] Train: {len(X_train)}, Test: {len(X_test)}")

    # ── SMOTE for class balancing ──
    print("\n[SMOTE] Applying SMOTE for class balance...")
    smote = SMOTE(random_state=42, k_neighbors=3)
    X_train_bal, y_train_bal = smote.fit_resample(X_train, y_train)
    print(f"[SMOTE] Before: {np.bincount(y_train)}")
    print(f"[SMOTE] After:  {np.bincount(y_train_bal)}")

    # Store feature names
    feature_names = list(X.columns)

    # ── Train models ──
    all_metrics = {}
    models = {}

    # 1. Logistic Regression
    lr = LogisticRegression(
        max_iter=1000,
        class_weight='balanced',
        random_state=42,
        solver='lbfgs',
        C=1.0
    )
    lr_trained, lr_metrics = train_and_evaluate(
        lr, "Logistic Regression", X_train_bal, X_test, y_train_bal, y_test, le, feature_names
    )
    models["logistic"] = lr_trained
    all_metrics["logistic"] = lr_metrics

    # 2. Random Forest
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=15,
        min_samples_split=5,
        min_samples_leaf=2,
        class_weight='balanced',
        random_state=42,
        n_jobs=-1
    )
    rf_trained, rf_metrics = train_and_evaluate(
        rf, "Random Forest", X_train_bal, X_test, y_train_bal, y_test, le, feature_names
    )
    models["random_forest"] = rf_trained
    all_metrics["random_forest"] = rf_metrics

    # 3. XGBoost
    if HAS_XGBOOST:
        # Compute class weights for XGBoost
        class_counts = np.bincount(y_train)
        total = len(y_train)

        xgb = XGBClassifier(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            eval_metric='mlogloss',
            num_class=4
        )
        xgb_trained, xgb_metrics = train_and_evaluate(
            xgb, "XGBoost", X_train_bal, X_test, y_train_bal, y_test, le, feature_names
        )
        models["xgboost"] = xgb_trained
        all_metrics["xgboost"] = xgb_metrics

    # ── Save models ──
    print("\n" + "="*60)
    print("  Saving Models & Artifacts")
    print("="*60)

    for name, model in models.items():
        path = MODEL_PATHS[name]
        joblib.dump(model, path)
        print(f"[SAVE] {name} -> {path}")

    # Save preprocessing pipeline
    pipeline.save(PREPROCESSOR_PATH)

    # Save label encoder
    joblib.dump(le, MODELS_DIR / "label_encoder.pkl")
    print(f"[SAVE] label_encoder -> {MODELS_DIR / 'label_encoder.pkl'}")

    # Save feature names
    joblib.dump(feature_names, MODELS_DIR / "feature_names.pkl")
    print(f"[SAVE] feature_names -> {MODELS_DIR / 'feature_names.pkl'}")

    # ── Generate SHAP explainers ──
    X_train_np = X_train_bal.values if hasattr(X_train_bal, 'values') else X_train_bal
    for name, model in models.items():
        generate_shap_explainer(model, name, X_train_np, feature_names)

    # ── Save training metrics ──
    all_metrics["feature_names"] = feature_names
    all_metrics["dataset_size"] = len(df)
    all_metrics["train_size"] = len(X_train)
    all_metrics["test_size"] = len(X_test)
    all_metrics["class_labels"] = list(le.classes_)

    with open(TRAINING_METRICS_PATH, 'w') as f:
        json.dump(all_metrics, f, indent=2)
    print(f"\n[SAVE] Training metrics -> {TRAINING_METRICS_PATH}")

    # ── Final Summary ──
    print("\n" + "="*60)
    print("  Training Complete — Model Comparison")
    print("="*60)
    print(f"\n{'Model':<25} {'Accuracy':<12} {'F1 (macro)':<12} {'ROC-AUC':<12}")
    print("-" * 61)
    for name, m in all_metrics.items():
        if isinstance(m, dict) and "accuracy" in m:
            roc = m.get('roc_auc_macro', 'N/A')
            roc_str = f"{roc:.4f}" if isinstance(roc, float) else roc
            print(f"{m['model_name']:<25} {m['accuracy']:<12.4f} {m['f1_macro']:<12.4f} {roc_str:<12}")


if __name__ == "__main__":
    main()
