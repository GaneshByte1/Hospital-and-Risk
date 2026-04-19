"""
MedRisk AI — Synthetic Patient Data Generator
Generates 2,200+ realistic synthetic patients with correlated vitals and risk labels.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random
import uuid

from config import (
    SYNTHETIC_DATA_PATH, SYNTHETIC_DATA_SIZE, DATA_DIR,
    MEDICAL_HISTORY_OPTIONS, SYMPTOM_SEVERITY_LEVELS,
    EMERGENCY_THRESHOLDS
)

# Reproducibility
np.random.seed(42)
random.seed(42)

# ─── Chief Complaints Pool ────────────────────────────────────────────────────
CHIEF_COMPLAINTS = [
    "Chest pain", "Shortness of breath", "Headache", "Abdominal pain",
    "Fever and chills", "Dizziness", "Back pain", "Cough", "Nausea and vomiting",
    "Fatigue", "Joint pain", "Palpitations", "Difficulty breathing",
    "Leg swelling", "Blurred vision", "Skin rash", "Sore throat",
    "Urinary problems", "Anxiety", "Muscle weakness", "Numbness in limbs",
    "Blood in urine", "Fainting", "Seizure", "Allergic reaction",
    "Trauma / Injury", "Burn injury", "High blood sugar", "Low blood sugar",
    "Post-operative pain", "Chronic pain flare-up"
]

FIRST_NAMES_M = ["James", "Robert", "Michael", "David", "William", "John", "Richard", "Thomas", "Charles", "Daniel",
                  "Matthew", "Anthony", "Mark", "Donald", "Steven", "Andrew", "Paul", "Joshua", "Kenneth", "Kevin",
                  "Rahul", "Arun", "Vikram", "Suresh", "Rajesh", "Amit", "Sanjay", "Pradeep", "Mohan", "Ajay"]
FIRST_NAMES_F = ["Mary", "Patricia", "Jennifer", "Linda", "Barbara", "Elizabeth", "Susan", "Jessica", "Sarah", "Karen",
                  "Lisa", "Nancy", "Betty", "Margaret", "Sandra", "Ashley", "Dorothy", "Kimberly", "Emily", "Donna",
                  "Priya", "Ananya", "Deepa", "Kavitha", "Sunita", "Meera", "Lakshmi", "Radha", "Sita", "Geeta"]
LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
              "Hernandez", "Lopez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee",
              "Patel", "Shah", "Kumar", "Singh", "Sharma", "Gupta", "Reddy", "Nair", "Rao", "Verma"]

MEDICATIONS = [
    "Metformin", "Lisinopril", "Amlodipine", "Metoprolol", "Atorvastatin",
    "Omeprazole", "Aspirin", "Levothyroxine", "Albuterol", "Gabapentin",
    "Insulin", "Warfarin", "Losartan", "Furosemide", "Prednisone",
    "None", "None", "None"  # Higher weight for no medications
]


def generate_name(gender: str) -> str:
    """Generate a random name based on gender."""
    if gender == "Male":
        first = random.choice(FIRST_NAMES_M)
    else:
        first = random.choice(FIRST_NAMES_F)
    last = random.choice(LAST_NAMES)
    return f"{first} {last}"


def generate_vitals(age: int, severity_level: int) -> dict:
    """
    Generate correlated vital signs based on age and intended severity.
    severity_level: 0=normal, 1=mildly abnormal, 2=moderately abnormal, 3=severely abnormal
    """
    # Base vitals (healthy ranges)
    base_hr = 75 + age * 0.1
    base_sys = 115 + age * 0.5
    base_dia = 70 + age * 0.2
    base_spo2 = 97.5
    base_temp = 37.0
    base_rr = 15 + age * 0.03
    base_glucose = 95 + age * 0.3

    # Deviation multiplier based on severity
    deviation = severity_level * 0.7

    # Heart rate
    hr_shift = np.random.normal(0, 8 + deviation * 10)
    heart_rate = int(np.clip(base_hr + hr_shift + deviation * random.choice([-1, 1]) * 15, 35, 180))

    # Blood pressure
    sys_shift = np.random.normal(0, 10 + deviation * 12)
    bp_sys = int(np.clip(base_sys + sys_shift + deviation * random.choice([-1, 1]) * 20, 70, 210))
    bp_dia = int(np.clip(base_dia + sys_shift * 0.5 + np.random.normal(0, 5), 40, 130))

    # SpO2 — lower is worse, use beta distribution
    spo2_drop = max(0, deviation * np.random.exponential(2))
    spo2 = round(np.clip(base_spo2 - spo2_drop + np.random.normal(0, 1), 75, 100), 1)

    # Temperature
    temp_shift = np.random.normal(0, 0.3 + deviation * 0.5)
    temperature = round(np.clip(base_temp + temp_shift + deviation * random.choice([0, 0, 1]) * 1.2, 34, 42), 1)

    # Respiratory rate
    rr_shift = np.random.normal(0, 2 + deviation * 4)
    respiratory_rate = int(np.clip(base_rr + rr_shift + deviation * 3, 6, 40))

    # Blood glucose (optional — ~30% missing)
    if random.random() < 0.3:
        blood_glucose = None
    else:
        glucose_shift = np.random.normal(0, 15 + deviation * 25)
        blood_glucose = round(np.clip(base_glucose + glucose_shift, 40, 400), 1)

    return {
        "heart_rate": heart_rate,
        "blood_pressure_sys": bp_sys,
        "blood_pressure_dia": bp_dia,
        "spo2": spo2,
        "temperature": temperature,
        "respiratory_rate": respiratory_rate,
        "blood_glucose": blood_glucose,
    }


def compute_risk_label(vitals: dict, age: int, medical_history: list, severity: str) -> tuple:
    """
    Compute ground-truth risk score and label based on a rules-based scoring system.
    Returns (risk_score, risk_category).
    """
    score = 0.0

    # ── Vital sign scoring ──
    hr = vitals["heart_rate"]
    if hr > 135 or hr < 40:
        score += 0.35
    elif hr > 110 or hr < 50:
        score += 0.2
    elif hr > 100 or hr < 55:
        score += 0.1

    spo2 = vitals["spo2"]
    if spo2 < 88:
        score += 0.35
    elif spo2 < 92:
        score += 0.2
    elif spo2 < 95:
        score += 0.1

    sys_bp = vitals["blood_pressure_sys"]
    if sys_bp > 190 or sys_bp < 80:
        score += 0.3
    elif sys_bp > 160 or sys_bp < 90:
        score += 0.15
    elif sys_bp > 140 or sys_bp < 100:
        score += 0.08

    temp = vitals["temperature"]
    if temp > 40 or temp < 35:
        score += 0.25
    elif temp > 39 or temp < 35.5:
        score += 0.15
    elif temp > 38.5:
        score += 0.08

    rr = vitals["respiratory_rate"]
    if rr > 30 or rr < 8:
        score += 0.25
    elif rr > 24 or rr < 10:
        score += 0.12
    elif rr > 20 or rr < 12:
        score += 0.05

    # Blood glucose
    bg = vitals.get("blood_glucose")
    if bg is not None:
        if bg > 300 or bg < 50:
            score += 0.15
        elif bg > 200 or bg < 70:
            score += 0.08

    # ── Age scoring ──
    if age > 75:
        score += 0.12
    elif age > 65:
        score += 0.08
    elif age < 5:
        score += 0.1

    # ── Medical history scoring ──
    high_risk_conditions = {"CAD", "Heart Failure", "CKD", "Stroke", "COPD"}
    medium_risk_conditions = {"Diabetes", "Hypertension", "Asthma", "Cancer"}
    for condition in medical_history:
        if condition in high_risk_conditions:
            score += 0.06
        elif condition in medium_risk_conditions:
            score += 0.03

    # ── Severity scoring ──
    severity_map = {"Mild": 0.0, "Moderate": 0.08, "Severe": 0.18, "Critical": 0.3}
    score += severity_map.get(severity, 0)

    # Add small random noise for realism
    score += np.random.normal(0, 0.03)

    # Clip to [0, 1]
    score = float(np.clip(score, 0.0, 1.0))

    # Determine category
    if score < 0.35:
        category = "Low"
    elif score < 0.65:
        category = "Medium"
    elif score < 0.85:
        category = "High"
    else:
        category = "Critical"

    return round(score, 4), category


def generate_medical_history() -> list:
    """Generate a realistic medical history list."""
    num_conditions = np.random.choice([0, 0, 0, 1, 1, 1, 2, 2, 3], p=[0.2, 0.1, 0.05, 0.2, 0.1, 0.05, 0.15, 0.1, 0.05])
    if num_conditions == 0:
        return ["None"]
    conditions = random.sample([c for c in MEDICAL_HISTORY_OPTIONS if c != "None"], min(num_conditions, 5))
    return conditions


def generate_medications(medical_history: list) -> str:
    """Generate medications correlated with medical history."""
    if medical_history == ["None"]:
        return "None" if random.random() < 0.7 else random.choice(MEDICATIONS[:10])
    num_meds = min(len(medical_history) + random.randint(0, 1), 4)
    meds = random.sample([m for m in MEDICATIONS if m != "None"], num_meds)
    return ", ".join(meds)


def generate_dataset(n: int = SYNTHETIC_DATA_SIZE) -> pd.DataFrame:
    """Generate full synthetic patient dataset."""
    print(f"[DATA] Generating {n} synthetic patients...")

    # Target class distribution: ~45% Low, ~25% Medium, ~20% High, ~10% Critical
    severity_weights = [0.45, 0.25, 0.20, 0.10]
    severity_levels = np.random.choice([0, 1, 2, 3], size=n, p=severity_weights)

    records = []
    base_time = datetime.now() - timedelta(days=30)

    for i in range(n):
        sev_level = severity_levels[i]

        # Demographics
        gender = random.choice(["Male", "Female"])
        age = int(np.clip(np.random.normal(50, 18), 1, 100))
        name = generate_name(gender)

        # Severity label (correlated with severity_level but with noise)
        sev_options = SYMPTOM_SEVERITY_LEVELS
        sev_idx = min(sev_level + random.choice([-1, 0, 0, 0, 1]), 3)
        sev_idx = max(sev_idx, 0)
        severity = sev_options[sev_idx]

        # Medical history & medications
        med_history = generate_medical_history()
        # Higher severity patients more likely to have conditions
        if sev_level >= 2 and med_history == ["None"] and random.random() < 0.6:
            med_history = random.sample([c for c in MEDICAL_HISTORY_OPTIONS if c != "None"], random.randint(1, 3))
        medications = generate_medications(med_history)

        # Vitals
        vitals = generate_vitals(age, sev_level)

        # Compute risk
        risk_score, risk_category = compute_risk_label(vitals, age, med_history, severity)

        # Complaint (correlated with severity)
        if sev_level >= 2:
            complaint = random.choice(CHIEF_COMPLAINTS[:14])  # More serious complaints
        else:
            complaint = random.choice(CHIEF_COMPLAINTS)

        # Timestamp spread over last 30 days
        timestamp = base_time + timedelta(
            days=random.uniform(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )

        records.append({
            "patient_id": str(uuid.uuid4()),
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "name": name,
            "age": age,
            "gender": gender,
            "chief_complaint": complaint,
            "symptoms_severity": severity,
            "heart_rate": vitals["heart_rate"],
            "blood_pressure_sys": vitals["blood_pressure_sys"],
            "blood_pressure_dia": vitals["blood_pressure_dia"],
            "spo2": vitals["spo2"],
            "temperature": vitals["temperature"],
            "respiratory_rate": vitals["respiratory_rate"],
            "blood_glucose": vitals["blood_glucose"],
            "medical_history": ", ".join(med_history),
            "current_medications": medications,
            "risk_score": risk_score,
            "risk_category": risk_category,
        })

        if (i + 1) % 500 == 0:
            print(f"  Generated {i + 1}/{n} patients...")

    df = pd.DataFrame(records)

    # Print distribution
    print("\n[DATA] Risk Category Distribution:")
    dist = df["risk_category"].value_counts()
    for cat in ["Low", "Medium", "High", "Critical"]:
        count = dist.get(cat, 0)
        pct = count / len(df) * 100
        print(f"  {cat:10s}: {count:5d} ({pct:.1f}%)")

    print(f"\n[DATA] Dataset shape: {df.shape}")
    print(f"[DATA] Missing blood_glucose: {df['blood_glucose'].isna().sum()} ({df['blood_glucose'].isna().mean()*100:.1f}%)")

    return df


def main():
    """Generate and save synthetic dataset."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    df = generate_dataset()

    # Save
    df.to_csv(SYNTHETIC_DATA_PATH, index=False)
    print(f"\n[DATA] Saved to {SYNTHETIC_DATA_PATH}")

    # Quick validation
    print("\n[DATA] Sample records:")
    print(df[["name", "age", "heart_rate", "spo2", "risk_score", "risk_category"]].head(10).to_string())


if __name__ == "__main__":
    main()
