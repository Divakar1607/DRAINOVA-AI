"""Enterprise API Router for HIDPA - DrainGuard AI."""
from __future__ import annotations

import csv
import io
import json
import os
from datetime import datetime, timedelta, timezone
from typing import List, Optional

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import Response, StreamingResponse
from jose import JWTError, jwt
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .auth import (
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
    get_password_hash,
    require_roles,
    require_user,
    verify_password,
)
from .database import (
    BlockageDetection,
    DrainageLocation,
    FloodPrediction,
    Incident,
    MaintenanceRecord,
    Notification,
    RootCauseAnalysis,
    Sensor,
    SensorReading,
    SimulationHistory,
    SystemSetting,
    User,
    WeatherRecord,
    get_db,
)
from .ml_engine import ml_engine
from .mqtt_client import get_mqtt_status
from .reports import generate_pdf_report

router = APIRouter(prefix="/api", tags=["DrainGuard Enterprise"])


class TelemetryConnectionManager:
    def __init__(self) -> None:
        self.active: List[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        if ws not in self.active:
            self.active.append(ws)

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, payload: dict) -> None:
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


ws_manager = TelemetryConnectionManager()


@router.websocket("/ws/telemetry")
async def websocket_telemetry(ws: WebSocket, token: Optional[str] = Query(None), db: Session = Depends(get_db)):
    if not token:
        await ws.close(code=1008)
        return
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if not payload.get("sub"):
            await ws.close(code=1008)
            return
    except JWTError:
        await ws.close(code=1008)
        return

    await ws_manager.connect(ws)
    try:
        locs = db.query(DrainageLocation).all()
        await ws.send_json(
            {
                "type": "snapshot",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "locations": [
                    {
                        "id": l.id,
                        "code": l.code,
                        "name": l.name,
                        "water_level_pct": l.water_level_pct,
                        "flow_rate_lpm": l.flow_rate_lpm,
                        "blockage_pct": l.blockage_pct,
                        "risk_level": l.risk_level,
                        "status": l.status,
                    }
                    for l in locs
                ],
            }
        )
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)
    except Exception:
        ws_manager.disconnect(ws)


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------
class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: str
    full_name: str
    password: str = Field(..., min_length=6)
    role: str = "VIEWER"


class BlockagePredictRequest(BaseModel):
    location_id: int
    water_level_pct: float = Field(..., ge=0, le=100)
    flow1_lpm: float = Field(..., ge=0)
    flow2_lpm: float = Field(..., ge=0)
    rainfall_mm_hr: float = Field(0.0, ge=0)


class FloodForecastRequest(BaseModel):
    location_id: int
    rainfall_mm_hr: float = Field(..., ge=0)
    water_level_pct: float = Field(..., ge=0, le=100)
    flow_rate_lpm: float = Field(..., ge=0)
    blockage_pct: float = Field(..., ge=0, le=100)


class RootCauseRequest(BaseModel):
    location_id: int
    water_level_pct: float = Field(..., ge=0, le=100)
    flow1_lpm: float = Field(..., ge=0)
    flow2_lpm: float = Field(..., ge=0)
    rainfall_mm_hr: float = Field(0.0, ge=0)
    is_sensor_faulty: bool = False


class MaintenanceCreate(BaseModel):
    location_id: int
    title: str
    description: str = ""
    priority: str = "Medium"
    assigned_to: str = "Unassigned"
    scheduled_date: str


class MaintenanceUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_to: Optional[str] = None


class SimulationRequest(BaseModel):
    name: str = "Custom Simulation"
    scenario_type: str = "Custom"
    rainfall_mm_hr: float = Field(..., ge=0, le=200)
    water_level_pct: float = Field(..., ge=0, le=100)
    flow_rate_lpm: float = Field(..., ge=0, le=1500)
    blockage_pct: float = Field(..., ge=0, le=100)
    capacity_lpm: float = Field(500.0, ge=50, le=2000)


class IncidentCreate(BaseModel):
    location_id: int
    title: str
    severity: str = "High"
    probable_causes: List[str] = []
    response_instructions: str
    assigned_to: str = "Emergency Crew"


class IncidentUpdate(BaseModel):
    status: Optional[str] = None
    assigned_to: Optional[str] = None


class AssistantQuery(BaseModel):
    question: str


class SettingUpdate(BaseModel):
    key: str
    value: str


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


# ---------------------------------------------------------------------------
# Auth & User Management
# ---------------------------------------------------------------------------
@router.post("/auth/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == req.username).first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_access_token({"sub": user.username, "role": user.role})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    }


@router.post("/auth/register")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter((User.username == req.username) | (User.email == req.email)).first():
        raise HTTPException(status_code=400, detail="Username or email already exists")
    role = req.role.upper() if req.role.upper() in ("ADMIN", "OPERATOR", "VIEWER") else "VIEWER"
    user = User(
        username=req.username,
        email=req.email,
        full_name=req.full_name,
        hashed_password=get_password_hash(req.password),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": user.username, "role": user.role})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    }


@router.get("/auth/me")
def get_me(user: User = Depends(require_user)):
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
    }


@router.get("/users")
def list_users(db: Session = Depends(get_db), _: User = Depends(require_roles("ADMIN"))):
    users = db.query(User).all()
    return [
        {"id": u.id, "username": u.username, "email": u.email, "full_name": u.full_name, "role": u.role, "is_active": u.is_active}
        for u in users
    ]


@router.post("/users")
def create_user(req: RegisterRequest, db: Session = Depends(get_db), _: User = Depends(require_roles("ADMIN"))):
    if db.query(User).filter((User.username == req.username) | (User.email == req.email)).first():
        raise HTTPException(status_code=400, detail="Username or email already exists")
    role = req.role.upper() if req.role.upper() in ("ADMIN", "OPERATOR", "VIEWER") else "VIEWER"
    u = User(
        username=req.username,
        email=req.email,
        full_name=req.full_name,
        hashed_password=get_password_hash(req.password),
        role=role,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return {"id": u.id, "username": u.username, "email": u.email, "full_name": u.full_name, "role": u.role, "is_active": u.is_active}


@router.patch("/users/{user_id}")
def update_user(
    user_id: int,
    req: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_roles("ADMIN")),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    if u.id == current_admin.id:
        if req.is_active is False:
            raise HTTPException(status_code=400, detail="Administrators cannot deactivate their own account")
        if req.role and req.role.upper() != "ADMIN":
            raise HTTPException(status_code=400, detail="Administrators cannot demote their own role")
    if req.full_name is not None:
        u.full_name = req.full_name
    if req.email is not None:
        u.email = req.email
    if req.role is not None and req.role.upper() in ("ADMIN", "OPERATOR", "VIEWER"):
        u.role = req.role.upper()
    if req.is_active is not None:
        u.is_active = req.is_active
    db.commit()
    db.refresh(u)
    return {"id": u.id, "username": u.username, "email": u.email, "full_name": u.full_name, "role": u.role, "is_active": u.is_active}


@router.get("/mqtt/status")
def mqtt_status(_: User = Depends(require_user)):
    return get_mqtt_status()


# ---------------------------------------------------------------------------
# Dashboard Overview
# ---------------------------------------------------------------------------
@router.get("/dashboard/overview")
def dashboard_overview(
    range_days: int = Query(7, ge=1, le=365),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(require_user),
):
    now = datetime.now(timezone.utc)
    if start_date and end_date:
        try:
            cutoff = datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc)
            end_dt = datetime.fromisoformat(end_date).replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
            period_label = f"{start_date} to {end_date}"
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date or end_date format (YYYY-MM-DD)")
    else:
        cutoff = now - timedelta(days=range_days)
        end_dt = now
        period_label = f"Last {range_days} Days"

    locations = db.query(DrainageLocation).all()
    sensors = db.query(Sensor).all()
    incidents = db.query(Incident).order_by(Incident.created_at.desc()).limit(5).all()
    notifications = db.query(Notification).order_by(Notification.created_at.desc()).limit(6).all()
    maintenance = db.query(MaintenanceRecord).order_by(MaintenanceRecord.created_at.desc()).limit(5).all()
    readings = (
        db.query(SensorReading)
        .filter(SensorReading.timestamp >= cutoff, SensorReading.timestamp <= end_dt)
        .order_by(SensorReading.timestamp.desc())
        .limit(40)
        .all()
    )

    kpis = {
        "total_locations": len(locations),
        "healthy_drains": sum(1 for l in locations if l.status == "Healthy"),
        "blockages_detected": sum(1 for l in locations if l.blockage_pct >= 35),
        "critical_flood_risk": sum(1 for l in locations if l.risk_level in ("High", "Critical")),
        "active_sensors": sum(1 for s in sensors if s.connection_status == "ONLINE"),
        "maintenance_required": sum(1 for m in maintenance if m.status != "Completed"),
    }

    risk_dist = {}
    for l in locations:
        risk_dist[l.risk_level] = risk_dist.get(l.risk_level, 0) + 1

    return {
        "kpis": kpis,
        "risk_distribution": [{"name": k, "value": v} for k, v in risk_dist.items()],
        "locations": [
            {
                "id": l.id,
                "code": l.code,
                "name": l.name,
                "zone": l.zone,
                "water_level_pct": l.water_level_pct,
                "flow_rate_lpm": l.flow_rate_lpm,
                "blockage_pct": l.blockage_pct,
                "risk_level": l.risk_level,
                "status": l.status,
            }
            for l in locations
        ],
        "recent_readings": [
            {
                "timestamp": r.timestamp.isoformat() if r.timestamp else "",
                "water_level_pct": r.water_level_pct,
                "flow1_lpm": r.flow1_lpm,
                "flow2_lpm": r.flow2_lpm,
                "rainfall_mm_hr": r.rainfall_mm_hr,
                "source": r.source,
            }
            for r in reversed(readings[:16])
        ],
        "recent_incidents": [
            {"id": i.id, "title": i.title, "severity": i.severity, "status": i.status, "created_at": i.created_at.isoformat()}
            for i in incidents
        ],
        "latest_notifications": [
            {"id": n.id, "title": n.title, "severity": n.severity, "is_read": n.is_read, "created_at": n.created_at.isoformat()}
            for n in notifications
        ],
        "maintenance_activities": [
            {"id": m.id, "title": m.title, "priority": m.priority, "status": m.status, "scheduled_date": m.scheduled_date}
            for m in maintenance
        ],
        "reporting_period": period_label,
        "data_source": "SIMULATED",
    }


@router.get("/search")
def global_search(
    q: str = Query(..., min_length=1, max_length=100),
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
    _: User = Depends(require_user),
):
    term = f"%{q.strip()}%"
    locs = db.query(DrainageLocation).filter((DrainageLocation.code.ilike(term)) | (DrainageLocation.name.ilike(term))).limit(limit).all()
    sensors = db.query(Sensor).filter(Sensor.sensor_id.ilike(term)).limit(limit).all()
    incidents = db.query(Incident).filter(Incident.title.ilike(term)).limit(limit).all()
    maint = db.query(MaintenanceRecord).filter(MaintenanceRecord.title.ilike(term)).limit(limit).all()
    notifs = db.query(Notification).filter((Notification.title.ilike(term)) | (Notification.message.ilike(term))).limit(limit).all()
    return {
        "query": q,
        "locations": [{"id": l.id, "label": f"{l.code} – {l.name}", "route": "/monitoring"} for l in locs],
        "sensors": [{"id": s.id, "label": f"{s.sensor_id} ({s.connection_status})", "route": "/sensors"} for s in sensors],
        "incidents": [{"id": i.id, "label": i.title, "route": "/emergency"} for i in incidents],
        "maintenance": [{"id": m.id, "label": m.title, "route": "/maintenance"} for m in maint],
        "notifications": [{"id": n.id, "label": n.title, "route": "/"} for n in notifs],
    }


# ---------------------------------------------------------------------------
# Drainage Locations & Comparison
# ---------------------------------------------------------------------------
@router.get("/locations")
def get_locations(db: Session = Depends(get_db), _: User = Depends(require_user)):
    locs = db.query(DrainageLocation).all()
    return [
        {
            "id": l.id,
            "code": l.code,
            "name": l.name,
            "zone": l.zone,
            "latitude": l.latitude,
            "longitude": l.longitude,
            "capacity_lpm": l.capacity_lpm,
            "depth_cm": l.depth_cm,
            "status": l.status,
            "risk_level": l.risk_level,
            "water_level_pct": l.water_level_pct,
            "flow_rate_lpm": l.flow_rate_lpm,
            "blockage_pct": l.blockage_pct,
            "last_cleaned_at": l.last_cleaned_at.isoformat() if l.last_cleaned_at else None,
        }
        for l in locs
    ]


@router.get("/locations/compare")
def compare_locations(ids: str = Query("1,2,3"), db: Session = Depends(get_db), _: User = Depends(require_user)):
    id_list = [int(x.strip()) for x in ids.split(",") if x.strip().isdigit()]
    locs = db.query(DrainageLocation).filter(DrainageLocation.id.in_(id_list)).all()
    if not locs:
        locs = db.query(DrainageLocation).limit(3).all()
    highest = max(locs, key=lambda x: x.water_level_pct + x.blockage_pct)
    return {
        "locations": [
            {
                "id": l.id,
                "code": l.code,
                "name": l.name,
                "water_level_pct": l.water_level_pct,
                "flow_rate_lpm": l.flow_rate_lpm,
                "blockage_pct": l.blockage_pct,
                "risk_level": l.risk_level,
                "capacity_lpm": l.capacity_lpm,
            }
            for l in locs
        ],
        "highest_risk_code": highest.code,
        "highest_risk_name": highest.name,
    }


# ---------------------------------------------------------------------------
# AI Blockage Detection, Flood Forecasting & Root Cause Analysis
# ---------------------------------------------------------------------------
@router.post("/ai/blockage")
def run_blockage_detection(
    req: BlockagePredictRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    loc = db.query(DrainageLocation).filter(DrainageLocation.id == req.location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    res = ml_engine.predict_blockage(req.water_level_pct, req.flow1_lpm, req.flow2_lpm, req.rainfall_mm_hr, loc.capacity_lpm)
    record = BlockageDetection(
        location_id=loc.id,
        severity=res["severity"],
        confidence=res["confidence"],
        flow_ratio=res["flow_ratio"],
        water_level_pct=req.water_level_pct,
        rainfall_mm_hr=req.rainfall_mm_hr,
        recommendation=res["recommendation"],
        source="ML_MODEL",
    )
    db.add(record)
    db.commit()
    return {**res, "location_code": loc.code, "location_name": loc.name}


@router.get("/ai/blockage/history")
def blockage_history(db: Session = Depends(get_db), _: User = Depends(require_user)):
    rows = db.query(BlockageDetection).order_by(BlockageDetection.timestamp.desc()).limit(25).all()
    locs = {l.id: l.code for l in db.query(DrainageLocation).all()}
    return [
        {
            "id": r.id,
            "location_code": locs.get(r.location_id, str(r.location_id)),
            "timestamp": r.timestamp.isoformat(),
            "severity": r.severity,
            "confidence": r.confidence,
            "flow_ratio": r.flow_ratio,
            "water_level_pct": r.water_level_pct,
            "recommendation": r.recommendation,
        }
        for r in rows
    ]


@router.post("/ai/flood-forecast")
def run_flood_forecast(
    req: FloodForecastRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    loc = db.query(DrainageLocation).filter(DrainageLocation.id == req.location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    res = ml_engine.predict_flood(req.rainfall_mm_hr, req.water_level_pct, req.flow_rate_lpm, loc.capacity_lpm, req.blockage_pct)
    record = FloodPrediction(
        location_id=loc.id,
        risk_category=res["risk_category"],
        risk_probability=res["risk_probability"],
        confidence=res["confidence"],
        model_used=res["model_used"],
        explanation=res["explanation"],
        rainfall_mm_hr=req.rainfall_mm_hr,
        water_level_pct=req.water_level_pct,
        flow_rate_lpm=req.flow_rate_lpm,
        blockage_pct=req.blockage_pct,
    )
    db.add(record)
    db.commit()
    return {**res, "location_code": loc.code, "location_name": loc.name}


@router.get("/ai/flood-forecast/history")
def flood_forecast_history(db: Session = Depends(get_db), _: User = Depends(require_user)):
    rows = db.query(FloodPrediction).order_by(FloodPrediction.timestamp.desc()).limit(25).all()
    locs = {l.id: l.code for l in db.query(DrainageLocation).all()}
    return [
        {
            "id": r.id,
            "location_code": locs.get(r.location_id, str(r.location_id)),
            "timestamp": r.timestamp.isoformat(),
            "risk_category": r.risk_category,
            "risk_probability": r.risk_probability,
            "confidence": r.confidence,
            "model_used": r.model_used,
            "explanation": r.explanation,
        }
        for r in rows
    ]


@router.get("/ai/metrics")
def get_ml_metrics(_: User = Depends(require_user)):
    return ml_engine.get_metrics()


@router.post("/ai/root-cause")
def run_root_cause(
    req: RootCauseRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    loc = db.query(DrainageLocation).filter(DrainageLocation.id == req.location_id).first()
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found")
    res = ml_engine.analyze_root_cause(req.water_level_pct, req.flow1_lpm, req.flow2_lpm, req.rainfall_mm_hr, loc.capacity_lpm, req.is_sensor_faulty)
    record = RootCauseAnalysis(
        location_id=loc.id,
        primary_cause=res["primary_cause"],
        alternative_causes_json=json.dumps(res["alternative_causes"]),
        evidence_json=json.dumps(res["supporting_evidence"]),
        confidence=res["confidence"],
        recommended_action=res["recommended_action"],
    )
    db.add(record)
    db.commit()
    return {**res, "location_code": loc.code, "location_name": loc.name}


@router.get("/ai/root-cause/history")
def root_cause_history(db: Session = Depends(get_db), _: User = Depends(require_user)):
    rows = db.query(RootCauseAnalysis).order_by(RootCauseAnalysis.timestamp.desc()).limit(20).all()
    locs = {l.id: l.code for l in db.query(DrainageLocation).all()}
    return [
        {
            "id": r.id,
            "location_code": locs.get(r.location_id, str(r.location_id)),
            "timestamp": r.timestamp.isoformat(),
            "primary_cause": r.primary_cause,
            "alternative_causes": json.loads(r.alternative_causes_json),
            "supporting_evidence": json.loads(r.evidence_json),
            "confidence": r.confidence,
            "recommended_action": r.recommended_action,
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Predictive Maintenance
# ---------------------------------------------------------------------------
@router.get("/maintenance")
def list_maintenance(db: Session = Depends(get_db), _: User = Depends(require_user)):
    rows = db.query(MaintenanceRecord).order_by(MaintenanceRecord.created_at.desc()).all()
    locs = {l.id: l for l in db.query(DrainageLocation).all()}
    return [
        {
            "id": r.id,
            "location_id": r.location_id,
            "location_code": locs[r.location_id].code if r.location_id in locs else "",
            "location_name": locs[r.location_id].name if r.location_id in locs else "",
            "title": r.title,
            "description": r.description,
            "priority": r.priority,
            "status": r.status,
            "assigned_to": r.assigned_to,
            "scheduled_date": r.scheduled_date,
            "completed_date": r.completed_date,
        }
        for r in rows
    ]


@router.post("/maintenance")
def create_maintenance(
    req: MaintenanceCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    rec = MaintenanceRecord(**req.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "status": "created"}


@router.patch("/maintenance/{record_id}")
def update_maintenance(
    record_id: int,
    req: MaintenanceUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    rec = db.query(MaintenanceRecord).filter(MaintenanceRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    if req.status:
        rec.status = req.status
        if req.status == "Completed":
            rec.completed_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if req.priority:
        rec.priority = req.priority
    if req.assigned_to:
        rec.assigned_to = req.assigned_to
    db.commit()
    return {"id": rec.id, "status": rec.status}


# ---------------------------------------------------------------------------
# What-If Flood Simulator
# ---------------------------------------------------------------------------
@router.post("/simulator/run")
def run_simulation(
    req: SimulationRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    res = ml_engine.predict_flood(req.rainfall_mm_hr, req.water_level_pct, req.flow_rate_lpm, req.capacity_lpm, req.blockage_pct)
    sim_wl = min(100.0, round(req.water_level_pct + req.rainfall_mm_hr * 0.35 + req.blockage_pct * 0.25 - (req.capacity_lpm / 200.0), 1))
    hist = SimulationHistory(
        name=req.name,
        scenario_type=req.scenario_type,
        rainfall_mm_hr=req.rainfall_mm_hr,
        water_level_pct=req.water_level_pct,
        flow_rate_lpm=req.flow_rate_lpm,
        blockage_pct=req.blockage_pct,
        capacity_lpm=req.capacity_lpm,
        estimated_risk=res["risk_category"],
        risk_probability=res["risk_probability"],
        simulated_water_level_pct=max(0.0, sim_wl),
    )
    db.add(hist)
    db.commit()
    return {
        **res,
        "simulated_water_level_pct": max(0.0, sim_wl),
        "is_simulation": True,
        "label": "SIMULATED_SCENARIO",
    }


@router.get("/simulator/history")
def simulation_history(db: Session = Depends(get_db), _: User = Depends(require_user)):
    rows = db.query(SimulationHistory).order_by(SimulationHistory.created_at.desc()).limit(15).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "scenario_type": r.scenario_type,
            "rainfall_mm_hr": r.rainfall_mm_hr,
            "blockage_pct": r.blockage_pct,
            "estimated_risk": r.estimated_risk,
            "risk_probability": r.risk_probability,
            "simulated_water_level_pct": r.simulated_water_level_pct,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Emergency Response Planner (Incidents)
# ---------------------------------------------------------------------------
@router.get("/incidents")
def list_incidents(db: Session = Depends(get_db), _: User = Depends(require_user)):
    rows = db.query(Incident).order_by(Incident.created_at.desc()).all()
    locs = {l.id: l for l in db.query(DrainageLocation).all()}
    return [
        {
            "id": r.id,
            "location_id": r.location_id,
            "location_code": locs[r.location_id].code if r.location_id in locs else "",
            "title": r.title,
            "severity": r.severity,
            "status": r.status,
            "probable_causes": json.loads(r.probable_causes_json),
            "response_instructions": r.response_instructions,
            "assigned_to": r.assigned_to,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/incidents")
def create_incident(
    req: IncidentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    inc = Incident(
        location_id=req.location_id,
        title=req.title,
        severity=req.severity,
        probable_causes_json=json.dumps(req.probable_causes),
        response_instructions=req.response_instructions,
        assigned_to=req.assigned_to,
    )
    db.add(inc)
    db.commit()
    db.refresh(inc)
    return {"id": inc.id, "status": inc.status}


@router.patch("/incidents/{incident_id}")
def update_incident(
    incident_id: int,
    req: IncidentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    if req.status:
        inc.status = req.status
        if req.status == "Resolved":
            inc.resolved_at = datetime.now(timezone.utc)
    if req.assigned_to:
        inc.assigned_to = req.assigned_to
    db.commit()
    return {"id": inc.id, "status": inc.status}


# ---------------------------------------------------------------------------
# Sensor Health, Weather, Notifications, Assistant, Data & Reports
# ---------------------------------------------------------------------------
@router.get("/sensors")
def list_sensors(db: Session = Depends(get_db), _: User = Depends(require_user)):
    rows = db.query(Sensor).all()
    locs = {l.id: l for l in db.query(DrainageLocation).all()}
    return [
        {
            "id": s.id,
            "sensor_id": s.sensor_id,
            "location_code": locs[s.location_id].code if s.location_id in locs else "",
            "location_name": locs[s.location_id].name if s.location_id in locs else "",
            "sensor_type": s.sensor_type,
            "connection_status": s.connection_status,
            "battery_pct": s.battery_pct,
            "last_seen_at": s.last_seen_at.isoformat() if s.last_seen_at else None,
            "water_level_cm": s.water_level_cm,
            "flow_rate_lpm": s.flow_rate_lpm,
            "anomaly_score": s.anomaly_score,
            "is_faulty": s.is_faulty,
        }
        for s in rows
    ]


@router.get("/weather")
def get_weather(db: Session = Depends(get_db), _: User = Depends(require_user)):
    api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    city = os.getenv("OPENWEATHER_CITY", "Chennai,IN").strip()
    mode_row = db.query(SystemSetting).filter(SystemSetting.key == "weather_mode").first()
    use_live = bool(api_key) and (not mode_row or mode_row.value != "DEMO_MODE")

    if use_live:
        try:
            resp = httpx.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": city, "appid": api_key, "units": "metric"},
                timeout=5.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                rain_1h = float(data.get("rain", {}).get("1h", 0.0))
                return {
                    "location_name": data.get("name", city),
                    "temperature_c": float(data["main"]["temp"]),
                    "humidity_pct": float(data["main"]["humidity"]),
                    "rainfall_mm_hr": rain_1h,
                    "condition": data["weather"][0]["description"].title() if data.get("weather") else "Clear",
                    "forecast": [],
                    "source": "LIVE_API",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
        except Exception:
            pass

    w = db.query(WeatherRecord).order_by(WeatherRecord.timestamp.desc()).first()
    if not w:
        return {"source": "DEMO_MODE", "temperature_c": 29.0, "humidity_pct": 75.0, "rainfall_mm_hr": 12.0, "condition": "Demo Showers", "forecast": []}
    return {
        "location_name": w.location_name,
        "temperature_c": w.temperature_c,
        "humidity_pct": w.humidity_pct,
        "rainfall_mm_hr": w.rainfall_mm_hr,
        "condition": w.condition,
        "forecast": json.loads(w.forecast_json),
        "source": "DEMO_MODE",
        "timestamp": w.timestamp.isoformat(),
    }


@router.get("/notifications")
def list_notifications(db: Session = Depends(get_db), _: User = Depends(require_user)):
    rows = db.query(Notification).order_by(Notification.created_at.desc()).limit(30).all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "channel": n.channel,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]


@router.patch("/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    n = db.query(Notification).filter(Notification.id == notif_id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.post("/assistant/query")
def query_assistant(
    req: AssistantQuery,
    db: Session = Depends(get_db),
    _: User = Depends(require_user),
):
    q = req.question.lower()
    locs = db.query(DrainageLocation).all()
    incidents = db.query(Incident).filter(Incident.status != "Resolved").all()
    maint = db.query(MaintenanceRecord).filter(MaintenanceRecord.status != "Completed").all()

    highest = max(locs, key=lambda l: l.water_level_pct + l.blockage_pct) if locs else None
    critical_locs = [l for l in locs if l.risk_level in ("High", "Critical")]
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        context = (
            f"Verified DB Snapshot ({now_str}): {len(locs)} locations, {len(critical_locs)} High/Critical "
            f"({', '.join(l.code for l in critical_locs)}), {len(incidents)} active incidents, "
            f"{len(maint)} pending maintenance tasks. Highest risk: "
            f"{f'{highest.code} ({highest.water_level_pct}% water, {highest.blockage_pct}% blockage)' if highest else 'N/A'}."
        )
        try:
            resp = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}",
                json={
                    "contents": [
                        {
                            "parts": [
                                {
                                    "text": f"You are DRAINOVA AI Assistant. Answer using ONLY this verified data (never invent readings): {context}\n\nQuestion: {req.question}"
                                }
                            ]
                        }
                    ]
                },
                timeout=8.0,
            )
            if resp.status_code == 200:
                text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                return {"answer": text, "source": "LLM_API", "timestamp": now_str}
        except Exception:
            pass

    if "highest" in q or "risk" in q:
        ans = (
            f"[{now_str}] The highest-risk location is {highest.code} ({highest.name}) with "
            f"{highest.water_level_pct:.1f}% water level, {highest.blockage_pct:.1f}% blockage, "
            f"and {highest.risk_level} flood risk."
            if highest
            else "No drainage locations found."
        )
    elif "how many" in q or "critical" in q:
        codes = ", ".join(l.code for l in critical_locs) or "None"
        ans = f"[{now_str}] There are {len(critical_locs)} High/Critical risk drains: {codes}."
    elif "maintenance" in q:
        ans = f"[{now_str}] There are {len(maint)} pending maintenance tasks. Top priority: {maint[0].title}." if maint else "All maintenance tasks are completed."
    elif "incident" in q or "emergency" in q:
        ans = f"[{now_str}] There are {len(incidents)} active incidents. Latest: {incidents[0].title} ({incidents[0].status})." if incidents else "No active incidents."
    else:
        ans = (
            f"[{now_str}] DRAINOVA AI Summary: Monitoring {len(locs)} locations. "
            f"{len(critical_locs)} are High/Critical risk, {len(incidents)} active incidents, "
            f"and {len(maint)} pending maintenance tasks. Highest risk: {highest.code if highest else 'N/A'}."
        )

    return {"answer": ans, "source": "DATABASE_RULE_ENGINE", "timestamp": now_str}


@router.get("/data/sample-csv")
def download_sample_csv(_: User = Depends(require_user)):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["location_code", "water_level_pct", "flow1_lpm", "flow2_lpm", "rainfall_mm_hr"])
    writer.writerow(["D-101", 28.5, 150.0, 142.0, 4.5])
    writer.writerow(["D-102", 84.0, 180.0, 52.0, 32.0])
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=drainguard_sample.csv"},
    )


@router.post("/data/upload-csv")
async def upload_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    content = (await file.read()).decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(content))
    locs = {l.code: l for l in db.query(DrainageLocation).all()}
    inserted = 0
    for row in reader:
        code = (row.get("location_code") or "").strip()
        loc = locs.get(code)
        if not loc:
            continue
        db.add(
            SensorReading(
                location_id=loc.id,
                sensor_id=f"CSV-{code}",
                water_level_pct=float(row.get("water_level_pct", 0)),
                flow1_lpm=float(row.get("flow1_lpm", 0)),
                flow2_lpm=float(row.get("flow2_lpm", 0)),
                rainfall_mm_hr=float(row.get("rainfall_mm_hr", 0)),
                source="CSV_UPLOAD",
            )
        )
        inserted += 1
    db.commit()
    return {"status": "ok", "rows_inserted": inserted, "source": "CSV_UPLOAD"}


@router.get("/reports/pdf")
def download_pdf_report(db: Session = Depends(get_db), _: User = Depends(require_user)):
    pdf_bytes = generate_pdf_report(db)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=DRAINOVA_AI_Report.pdf"},
    )


@router.get("/settings")
def get_settings(db: Session = Depends(get_db), _: User = Depends(require_user)):
    rows = db.query(SystemSetting).all()
    return {r.key: r.value for r in rows}


@router.put("/settings")
def update_setting(
    req: SettingUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("ADMIN")),
):
    row = db.query(SystemSetting).filter(SystemSetting.key == req.key).first()
    if row:
        row.value = req.value
    else:
        db.add(SystemSetting(key=req.key, value=req.value))
    db.commit()
    return {"key": req.key, "value": req.value}
