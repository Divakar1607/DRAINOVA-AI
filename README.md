# DRAINOVA AI – Intelligent Drainage & Urban Flood Prediction System

> **Smarter Drainage. Safer Cities.**

DRAINOVA AI is an AI-powered smart-city drainage monitoring, blockage detection, flood forecasting, GIS mapping, Digital Twin, and emergency response platform built on top of the original **HIDPA** IoT drainage repository.

---

## System Architecture

- **Frontend**: React 18, Vite, Tailwind CSS (White & Emerald theme), Recharts, Leaflet (`react-leaflet`), Three.js, Lucide React.
- **Backend**: Python 3.11, FastAPI, SQLAlchemy ORM, SQLite (PostgreSQL-ready), WebSockets (`/api/ws/telemetry`), ReportLab PDF generation.
- **AI / ML**: Scikit-learn (`RandomForestClassifier`, `IsolationForest`), XGBoost (`XGBClassifier`, `XGBRegressor`), Pandas, NumPy, Joblib.
- **IoT & Integrations**: ESP32 (Ultrasonic + Dual Flow Sensors), Blynk HTTP polling, optional MQTT (`paho-mqtt`), OpenWeatherMap API, Gemini API, SMTP Email, Twilio SMS.

---

## Implemented Features

1. **Overview Dashboard**: Live KPIs, Recharts hydraulic graphs, `Live WS` WebSocket status, `Today`/`7D`/`30D`/`90D` + custom date-range filtering.
2. **Drainage Monitoring & Comparison**: Multi-node hydraulic comparison and highest-risk identification.
3. **AI Blockage Detection**: 5-class severity (`Normal`–`Critical`) with confidence scores and history.
4. **AI Flood Forecasting**: Random Forest + XGBoost ensemble with risk probability, explanation, and model metrics.
5. **Root Cause Analysis**: Rule-based hydraulic inference with supporting evidence and recommended actions.
6. **Predictive Maintenance**: Full CRUD task scheduling, priority ranking, and status tracking.
7. **GIS Flood-Risk Heatmap**: Interactive Leaflet map with risk-level filtering.
8. **Interactive 3D Digital Twin**: Three.js 3D drainage network with 2D fallback.
9. **What-If Flood Simulator**: Interactive sliders and 7 preset scenarios.
10. **Emergency Response Planner**: Incident creation, crew assignment, and resolution tracking.
11. **IoT Sensor Health**: Connectivity, battery, and Isolation Forest anomaly scores.
12. **Weather Monitoring**: Configurable OpenWeatherMap `LIVE_API` with `DEMO_MODE` fallback.
13. **DRAINOVA AI Assistant**: Configurable Gemini `LLM_API` with `DATABASE_RULE_ENGINE` fallback.
14. **Bilingual Voice Alerts**: English (`en-US`) and Tamil (`ta-IN`) browser TTS with volume control, cooldown, and text fallback.
15. **Analytics, CSV & PDF Reports**: CSV dataset upload/export, global backend search (`/api/search`), and `DRAINOVA_AI_Report.pdf` export.
16. **RBAC & User Management**: JWT authentication (`ADMIN`, `OPERATOR`, `VIEWER`) and Admin user CRUD.

---

## Disclaimers & Limitations

- **AI/ML Limitations**: Current ML models (`drainguard_ml_bundle.joblib`) are trained on **synthetic demonstration data** (`SYNTHETIC_DEMO`) and are not validated against real-world municipal flood datasets.
- **Rule-Based Root Cause Analysis**: Root cause inference (`RULE_BASED_HYDRAULIC`) uses deterministic hydraulic thresholds, not a trained ML classifier; physical/camera inspection is required for confirmation.
- **Simulation Data**: What-If Simulator outputs are explicitly labelled `SIMULATION` and are never mixed with live sensor readings.

---

## Local Setup & Startup

### 1. Backend
```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` (or Swagger API Docs at `http://127.0.0.1:8000/docs`).

### Default Demo Accounts
- **Admin**: `admin` / `admin123`
- **Operator**: `operator` / `operator123`
- **Viewer**: `viewer` / `viewer123`

---

## Testing
```powershell
cd backend
pytest
```
```powershell
cd frontend
npm run build
```

---

## Deployment
See [DEPLOYMENT.md](DEPLOYMENT.md) for Render (backend), PostgreSQL, Vercel (frontend), CORS, and `wss://` WebSocket configuration.

---

## Attribution
Built by extending and upgrading the original **HIDPA** IoT drainage monitoring repository. All original hardware/Blynk telemetry compatibility is preserved.
