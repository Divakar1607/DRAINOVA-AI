# DRAINOVA AI – Complete Technical Feature Audit

**Project:** DRAINOVA AI – Intelligent Drainage & Urban Flood Prediction System  
**Audit Date:** 2026-12-02  
**Scope:** Full-stack inspection of `frontend/src/`, `backend/app/`, database schema, ML pipeline, and integrations.

---

## 1. All Existing Features

| # | Feature / Module | Frontend File | Backend Endpoint(s) |
|---|---|---|---|
| 1 | Authentication & Registration | `frontend/src/pages/AuthPage.jsx` | `POST /api/auth/login`, `POST /api/auth/register`, `GET /api/auth/me` |
| 2 | Overview Dashboard & KPIs | `frontend/src/pages/OverviewDashboard.jsx` | `GET /api/dashboard/overview` |
| 3 | Drainage Monitoring & Comparison | `frontend/src/pages/DrainageMonitoring.jsx` | `GET /api/locations`, `GET /api/locations/compare` |
| 4 | AI Blockage Detection | `frontend/src/pages/AIBlockagePage.jsx` | `POST /api/ai/blockage`, `GET /api/ai/blockage/history` |
| 5 | AI Flood Forecasting | `frontend/src/pages/FloodForecastPage.jsx` | `POST /api/ai/flood-forecast`, `GET /api/ai/flood-forecast/history`, `GET /api/ai/metrics` |
| 6 | AI Root Cause Analysis | `frontend/src/pages/RootCausePage.jsx` | `POST /api/ai/root-cause`, `GET /api/ai/root-cause/history` |
| 7 | Predictive Maintenance | `frontend/src/pages/MaintenancePage.jsx` | `GET /api/maintenance`, `POST /api/maintenance`, `PATCH /api/maintenance/{id}` |
| 8 | GIS Flood Risk Map | `frontend/src/pages/GisMapPage.jsx` | `GET /api/locations` |
| 9 | Digital Twin City (3D + 2D) | `frontend/src/pages/DigitalTwinPage.jsx` | `GET /api/locations` |
| 10 | What-If Flood Simulator | `frontend/src/pages/SimulatorPage.jsx` | `POST /api/simulator/run`, `GET /api/simulator/history` |
| 11 | Emergency Response Planner | `frontend/src/pages/EmergencyPage.jsx` | `GET /api/incidents`, `POST /api/incidents`, `PATCH /api/incidents/{id}` |
| 12 | IoT Sensor Health Monitoring | `frontend/src/pages/SensorHealthPage.jsx` | `GET /api/sensors` |
| 13 | Weather Monitoring | `frontend/src/pages/WeatherPage.jsx` | `GET /api/weather` |
| 14 | DRAINOVA AI Assistant | `frontend/src/pages/AssistantPage.jsx` | `POST /api/assistant/query` |
| 15 | Advanced Analytics & CSV Data | `frontend/src/pages/AnalyticsPage.jsx` | `GET /api/dashboard/overview`, `POST /api/data/upload-csv`, `GET /api/data/sample-csv` |
| 16 | Automated PDF Reports | `frontend/src/pages/ReportsPage.jsx` | `GET /api/reports/pdf` |
| 17 | User Management | `frontend/src/pages/UsersPage.jsx` | `GET /api/users` |
| 18 | System Settings | `frontend/src/pages/SettingsPage.jsx` | `GET /api/settings`, `PUT /api/settings` |
| 19 | Bilingual Voice Alerts (EN/TA) | `frontend/src/utils/voiceAlerts.js`, `EnterpriseShell.jsx` | Browser `window.speechSynthesis` (Client-side) |
| 20 | Notification Center | `frontend/src/components/EnterpriseShell.jsx` | `GET /api/notifications`, `PATCH /api/notifications/{id}/read` |
| 21 | Legacy Telemetry & Blynk | `backend/app/main.py`, `backend/app/blynk.py` | `/api/telemetry`, `/api/readings`, `/api/experiments`, `/api/alerts` |

---

## 2. Fully Implemented Features

- **JWT Authentication & Registration** (`backend/app/auth.py`, `backend/app/router_enterprise.py`): Password hashing via `bcrypt`, JWT token issuance, and `/api/auth/me` verification.
- **Overview Dashboard** (`OverviewDashboard.jsx` -> `GET /api/dashboard/overview`): Live DB-backed KPIs, Recharts Area/Bar/Pie charts, and location-wise risk table.
- **Drainage Monitoring & Comparison** (`DrainageMonitoring.jsx` -> `GET /api/locations/compare`): Interactive multi-node selection and hydraulic comparison chart.
- **Predictive Maintenance** (`MaintenancePage.jsx` -> `/api/maintenance`): Full CRUD (list, create, update status) persisted in SQLite.
- **Emergency Response Planner** (`EmergencyPage.jsx` -> `/api/incidents`): Incident listing and status transitions (`Open` -> `Assigned` -> `In Progress` -> `Resolved`).
- **Automated PDF Reports** (`ReportsPage.jsx` -> `GET /api/reports/pdf`, `backend/app/reports.py`): Generates `DRAINOVA_AI_Report.pdf` using `reportlab` from live SQLite records.
- **CSV Upload & Sample Download** (`AnalyticsPage.jsx` -> `/api/data/upload-csv`, `/api/data/sample-csv`): Parses CSV rows and persists them to `sensor_readings`.
- **GIS Flood Risk Map** (`GisMapPage.jsx`): Interactive Leaflet map with risk-level filtering and popups.
- **Digital Twin City** (`DigitalTwinPage.jsx`): Interactive Three.js 3D cylinder visualization with 2D fallback.

---

## 3. Partially Implemented Features

- **Date Filtering on Overview Dashboard** (`OverviewDashboard.jsx` -> `GET /api/dashboard/overview?range_days=...`): The backend accepts `range_days`, but the query currently returns the latest 40 `SensorReading` rows without filtering by `range_days` or supporting a custom date range picker.
- **Notifications** (`EnterpriseShell.jsx` -> `/api/notifications`): In-app notifications and read/unread toggling work, but **Email** and **SMS** delivery providers are not wired to an SMTP/Twilio gateway.
- **Weather Monitoring** (`WeatherPage.jsx` -> `GET /api/weather`): Reads from `weather_records` in SQLite (`DEMO_MODE`), but does not yet fetch live data from an external Weather API (e.g., OpenWeatherMap) when `LIVE_API` is selected.
- **User Management** (`UsersPage.jsx` -> `GET /api/users`): Lists users for `ADMIN`, but lacks UI controls to create, edit roles, or deactivate users.
- **System Settings** (`SettingsPage.jsx` -> `/api/settings`): Persists `data_source` and `weather_mode` in `system_settings`, but changing `data_source` does not dynamically switch the telemetry ingestion pipeline.

---

## 4. UI-Only Features Without Backend Functionality

- **Bilingual Voice Alerts** (`frontend/src/utils/voiceAlerts.js`): Runs 100% client-side via `window.speechSynthesis` (no backend TTS or alert-playback history).
- **Global Search Bar** (`EnterpriseShell.jsx`): Filters the 17 sidebar navigation items client-side; does not search drainage locations, incidents, or sensors via backend API.

---

## 5. Features Using Simulated or Demo Data

- **Initial Seeded Telemetry & Locations** (`backend/app/seed.py`): 8 Chennai demonstration drainage locations (`D-101` to `D-108`), sensors (`ESP32-D101` to `ESP32-D108`), and historical readings are seeded with `source="SIMULATED"`.
- **ML Training Dataset** (`backend/app/ml_engine.py` -> `generate_synthetic_dataset()`): Trains on 1,200 synthetic samples (`SYNTHETIC_DEMO`) rather than real-world municipal flood telemetry.
- **What-If Flood Simulator** (`SimulatorPage.jsx` -> `POST /api/simulator/run`): Explicitly labelled `SIMULATED_SCENARIO`.
- **Weather Record** (`WeatherPage.jsx` -> `GET /api/weather`): Seeded with `source="DEMO_MODE"`.

---

## 6. Features with Actual AI/ML Implementation

Implemented in `backend/app/ml_engine.py` (`DrainGuardMLEngine`, serialized to `backend/models/drainguard_ml_bundle.joblib`):
1. **AI Blockage Detection** (`POST /api/ai/blockage`): `RandomForestClassifier` (5 classes: `Normal`, `Low`, `Medium`, `High`, `Critical`) trained on 7 hydraulic features.
2. **AI Flood Forecasting** (`POST /api/ai/flood-forecast`): Ensemble of `RandomForestClassifier` + `XGBClassifier` for risk category (`Safe`..`Critical`) and `XGBRegressor` for continuous risk probability (`0–100%`), with evaluation metrics (`GET /api/ai/metrics`).
3. **Sensor Anomaly Detection** (`detect_sensor_anomaly` in `ml_engine.py`): `IsolationForest` multivariate anomaly detector.

---

## 7. Features Using Rule-Based Logic Instead of ML

- **AI Root Cause Analysis** (`analyze_root_cause` in `backend/app/ml_engine.py`, `POST /api/ai/root-cause`): Uses deterministic threshold rules (e.g., `flow_ratio < 0.55`, `rainfall_mm_hr >= 35`) to rank probable causes (`Plastic waste`, `Mud and sand`, `Leaves`, `Heavy rainfall`, `Sensor malfunction`).
- **DRAINOVA AI Assistant** (`query_assistant` in `backend/app/router_enterprise.py`, `POST /api/assistant/query`): Uses keyword matching (`"highest"`, `"critical"`, `"maintenance"`, `"incident"`) against live SQLite queries rather than an LLM API.

---

## 8. Missing Features from Master Specification

1. **WebSocket Real-Time Streaming**: Live telemetry currently uses REST polling; no FastAPI WebSocket (`/ws/telemetry`) push channel is implemented.
2. **MQTT Broker Integration**: ESP32/Blynk HTTP polling exists (`backend/app/blynk.py`), but an MQTT subscriber (`paho-mqtt`) is not yet implemented.
3. **Configurable LLM API for Assistant**: `POST /api/assistant/query` has no OpenAI/Gemini API integration fallback.
4. **Live Weather API Client**: No `httpx` call to OpenWeatherMap/WeatherAPI when `OPENWEATHER_API_KEY` is configured.
5. **Email / SMS Dispatch**: No `smtplib` or Twilio integration for critical incident alerts.
6. **Custom Date Range Picker**: Dashboard only offers `Today`, `Last 7 Days`, `Last 30 Days`.

---

## 9. Bugs, Broken API Integrations & Security Issues

1. **Unprotected Enterprise Endpoints (Security)**: In `backend/app/router_enterprise.py`, most endpoints (`/api/locations`, `/api/maintenance`, `/api/incidents`, `/api/settings`, `/api/ai/*`, `/api/reports/pdf`) do **not** enforce `Depends(require_user)` or `Depends(require_roles(...))` — only `/api/auth/me` and `/api/users` currently require authentication.
2. **Hardcoded Fallback JWT Secret (Security)**: `SECRET_KEY` in `backend/app/auth.py` defaults to `"drainguard-ai-smart-city-secret-key-2026"` if `DRAINGUARD_JWT_SECRET` is not set.
3. **CORS Wildcard (Security)**: `allow_origins=["*"]` in `backend/app/main.py` should be restricted to the frontend origin in production.
4. **Static `range_days` Filtering (Bug)**: `GET /api/dashboard/overview?range_days=7` accepts `range_days` but does not filter `SensorReading` timestamps by date.

---

## 10. Prioritized Implementation Roadmap

1. **Priority 1 (Security & Correctness)**:
   - Add `Depends(require_user)` and role-based guards (`ADMIN`, `OPERATOR`) to all mutating endpoints (`POST`/`PATCH`/`PUT`) in `router_enterprise.py`.
   - Enforce `range_days` timestamp filtering in `GET /api/dashboard/overview`.
2. **Priority 2 (Real-Time & External Integrations)**:
   - Add FastAPI WebSocket (`/ws/telemetry`) for live dashboard updates.
   - Integrate configurable OpenWeatherMap client in `GET /api/weather` with `DEMO_MODE` fallback.
   - Add configurable LLM API (Gemini/OpenAI) to `POST /api/assistant/query` with DB-rule fallback.
3. **Priority 3 (IoT & Alerting)**:
   - Add optional MQTT subscriber for ESP32 telemetry ingestion.
   - Wire SMTP email & SMS webhook notifications for `Critical` incidents.
4. **Priority 4 (UI/UX Polish)**:
   - Add Admin user creation/role-editing modal in `UsersPage.jsx`.
   - Add custom date-range picker and CSV export on `OverviewDashboard.jsx`.
