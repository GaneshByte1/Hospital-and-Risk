# MedRisk AI — Hospital Intelligence & Risk Prediction System

> **AI-Powered Hospital Management with ML Risk Prediction, Smart Triage, and Grok AI Copilot**

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![Streamlit](https://img.shields.io/badge/Streamlit-1.41-red)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.6-orange)

---

## Overview

MedRisk AI is a full-stack hospital management platform that simulates a real hospital workflow — from patient arrival and receptionist intake, through ML-driven risk prediction and automated triage, to doctor assignment and AI-assisted clinical decision support.

### Key Features

- **🧠 ML Risk Prediction** — 3 models (Logistic Regression, Random Forest, XGBoost) with SHAP explainability
- **🏥 Smart Triage Engine** — Load-balanced doctor assignment with emergency escalation
- **🚨 Emergency Detection** — Real-time vital threshold monitoring with audio/visual alerts
- **🤖 AI Copilot** — Grok xAI powered clinical assistant (patient-specific + medical knowledge)
- **📊 Admin Analytics** — Risk distribution, model comparison, workload heatmaps, audit logs
- **4 Role-Based Dashboards** — Receptionist, Doctor, Supervisor, Admin

---

## Architecture

```
Patient Arrives → Receptionist Dashboard → Data Validation
      ↓
ML Risk Prediction (LR / RF / XGBoost + SHAP)
      ↓
Risk Score + Category + Confidence + Explanation
      ↓
Smart Triage & Doctor Assignment (Load-Balanced)
      ↓
Doctor / Supervisor Dashboard → AI Copilot
      ↓
Admin Analytics + Emergency Alerts
```

---

## Quick Start

### 1. Install Dependencies

```bash
cd medrisk_ai
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env and add your XAI_API_KEY for Copilot (optional)
```

### 3. Generate Synthetic Data

```bash
python data/generate_data.py
```

### 4. Train ML Models

```bash
python models/train_model.py
```

### 5. Start the Backend (FastAPI)

```bash
python -m uvicorn backend.app:app --reload --port 8000
```

### 6. Start the Frontend (Streamlit)

```bash
# In a new terminal
streamlit run frontend/main.py --server.port 8501
```

### 7. Open in Browser

- **Frontend:** http://localhost:8501
- **API Docs:** http://localhost:8000/docs

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit (multi-page, dark theme) |
| Backend | FastAPI |
| ML | scikit-learn, XGBoost, SHAP |
| AI Copilot | Grok xAI (OpenAI-compatible API) |
| Database | SQLite (via SQLAlchemy) |
| Data | Pandas, NumPy |
| Visualization | Plotly |

---

## Project Structure

```
medrisk_ai/
├── config.py                  ← Central configuration
├── requirements.txt           ← Python dependencies
├── .env.example               ← Environment template
├── data/
│   ├── generate_data.py       ← Synthetic data generator (2,200+ patients)
│   └── synthetic_patients.csv
├── models/
│   ├── train_model.py         ← Train LR, RF, XGBoost + SHAP
│   └── *.pkl                  ← Saved models & artifacts
├── backend/
│   ├── app.py                 ← FastAPI routes
│   ├── risk_prediction.py     ← ML inference + SHAP
│   ├── doctor_assignment.py   ← Triage logic
│   ├── copilot_ai.py          ← Grok xAI wrapper
│   └── emergency_alerts.py    ← Threshold detection
├── frontend/
│   ├── main.py                ← Streamlit entry + auth
│   ├── pages/
│   │   ├── receptionist.py    ← Registration + CSV import
│   │   ├── doctor.py          ← Doctor queue + SHAP
│   │   ├── supervisor.py      ← Alerts + overrides
│   │   └── admin.py           ← Analytics + model metrics
│   └── components/
│       ├── copilot_widget.py  ← AI chat panel
│       ├── patient_card.py    ← Patient card UI
│       └── risk_gauge.py      ← Risk visualization
├── database/
│   ├── __init__.py            ← DB engine & seeding
│   └── db_models.py           ← SQLAlchemy ORM models
└── utils/
    ├── preprocessing.py       ← Feature engineering pipeline
    ├── alerts.py              ← Alert utilities
    └── report_generator.py    ← CSV/PDF exports
```

---

## Roles & Access

| Role | Access |
|---|---|
| **Receptionist** | Register patients, CSV import, view queue |
| **General Doctor** | Low-risk queue, SHAP view, status actions |
| **Specialist Doctor** | Medium-risk queue, deeper vitals |
| **Supervisor Doctor** | Emergency alerts, overrides, hospital overview |
| **Admin** | Analytics, model performance, audit log, exports |

---

## ML Models

| Model | Type | Purpose |
|---|---|---|
| Logistic Regression | Baseline | Interpretable reference |
| Random Forest | Primary | Balanced accuracy/speed |
| XGBoost | Performance | Best accuracy |

All models use SMOTE for class balancing and are evaluated with 5-fold stratified cross-validation.

---

## License

This project is for educational and demonstration purposes.
