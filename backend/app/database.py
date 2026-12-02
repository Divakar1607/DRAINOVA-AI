"""SQLAlchemy database configuration and ORM models for HIDPA - DrainGuard AI.

Preserves existing SQLite tables (`readings`, `experiments`, `experiment_samples`, `alert_events`)
while adding the full enterprise drainage intelligence schema.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

DB_PATH = Path(os.getenv("DRAINGUARD_DB", Path(__file__).resolve().parents[1] / "drainguard.db"))
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    email = Column(String(128), unique=True, index=True, nullable=False)
    full_name = Column(String(128), nullable=False)
    hashed_password = Column(String(256), nullable=False)
    role = Column(String(24), default="VIEWER", nullable=False)  # ADMIN, OPERATOR, VIEWER
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class DrainageLocation(Base):
    __tablename__ = "drainage_locations"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(32), unique=True, index=True, nullable=False)  # e.g. D-101
    name = Column(String(128), nullable=False)
    zone = Column(String(64), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    capacity_lpm = Column(Float, default=500.0, nullable=False)
    depth_cm = Column(Float, default=150.0, nullable=False)
    status = Column(String(32), default="Healthy", nullable=False)  # Healthy, Warning, Critical, Maintenance
    risk_level = Column(String(32), default="Safe", nullable=False)  # Safe, Low, Moderate, High, Critical
    water_level_pct = Column(Float, default=25.0, nullable=False)
    flow_rate_lpm = Column(Float, default=120.0, nullable=False)
    blockage_pct = Column(Float, default=5.0, nullable=False)
    last_cleaned_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    sensors = relationship("Sensor", back_populates="location", cascade="all, delete-orphan")
    readings = relationship("SensorReading", back_populates="location", cascade="all, delete-orphan")
    blockages = relationship("BlockageDetection", back_populates="location", cascade="all, delete-orphan")
    predictions = relationship("FloodPrediction", back_populates="location", cascade="all, delete-orphan")
    root_causes = relationship("RootCauseAnalysis", back_populates="location", cascade="all, delete-orphan")
    maintenance_records = relationship("MaintenanceRecord", back_populates="location", cascade="all, delete-orphan")
    incidents = relationship("Incident", back_populates="location", cascade="all, delete-orphan")


class Sensor(Base):
    __tablename__ = "sensors"
    id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(String(64), unique=True, index=True, nullable=False)
    location_id = Column(Integer, ForeignKey("drainage_locations.id"), nullable=False)
    sensor_type = Column(String(64), default="Ultrasonic + Flow", nullable=False)
    connection_status = Column(String(32), default="ONLINE", nullable=False)  # ONLINE, STALE, OFFLINE
    battery_pct = Column(Float, default=92.0, nullable=True)
    last_seen_at = Column(DateTime(timezone=True), default=utcnow)
    water_level_cm = Column(Float, default=37.5, nullable=True)
    flow_rate_lpm = Column(Float, default=120.0, nullable=True)
    anomaly_score = Column(Float, default=0.05, nullable=False)
    is_faulty = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    location = relationship("DrainageLocation", back_populates="sensors")


class SensorReading(Base):
    __tablename__ = "sensor_readings"
    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("drainage_locations.id"), nullable=False)
    sensor_id = Column(String(64), nullable=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, index=True)
    water_level_pct = Column(Float, nullable=True)
    flow1_lpm = Column(Float, nullable=True)
    flow2_lpm = Column(Float, nullable=True)
    rainfall_mm_hr = Column(Float, default=0.0, nullable=True)
    source = Column(String(32), default="SIMULATED", nullable=False)  # REAL_IOT, CSV_UPLOAD, SIMULATED
    is_anomaly = Column(Boolean, default=False, nullable=False)
    anomaly_reason = Column(String(256), nullable=True)

    location = relationship("DrainageLocation", back_populates="readings")


class BlockageDetection(Base):
    __tablename__ = "blockage_detections"
    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("drainage_locations.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), default=utcnow, index=True)
    severity = Column(String(32), nullable=False)  # Normal, Low, Medium, High, Critical
    confidence = Column(Float, nullable=False)
    flow_ratio = Column(Float, nullable=True)
    water_level_pct = Column(Float, nullable=True)
    rainfall_mm_hr = Column(Float, nullable=True)
    recommendation = Column(Text, nullable=False)
    source = Column(String(32), default="ML_MODEL", nullable=False)

    location = relationship("DrainageLocation", back_populates="blockages")


class FloodPrediction(Base):
    __tablename__ = "flood_predictions"
    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("drainage_locations.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), default=utcnow, index=True)
    risk_category = Column(String(32), nullable=False)  # Safe, Low, Moderate, High, Critical
    risk_probability = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    model_used = Column(String(64), default="RandomForest+XGBoost", nullable=False)
    explanation = Column(Text, nullable=False)
    rainfall_mm_hr = Column(Float, nullable=False)
    water_level_pct = Column(Float, nullable=False)
    flow_rate_lpm = Column(Float, nullable=False)
    blockage_pct = Column(Float, nullable=False)

    location = relationship("DrainageLocation", back_populates="predictions")


class RootCauseAnalysis(Base):
    __tablename__ = "root_cause_analyses"
    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("drainage_locations.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), default=utcnow, index=True)
    primary_cause = Column(String(128), nullable=False)
    alternative_causes_json = Column(Text, default="[]", nullable=False)
    evidence_json = Column(Text, default="[]", nullable=False)
    confidence = Column(Float, nullable=False)
    recommended_action = Column(Text, nullable=False)

    location = relationship("DrainageLocation", back_populates="root_causes")


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"
    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("drainage_locations.id"), nullable=False)
    title = Column(String(128), nullable=False)
    description = Column(Text, default="", nullable=False)
    priority = Column(String(32), default="Medium", nullable=False)  # Critical, High, Medium, Low
    status = Column(String(32), default="Scheduled", nullable=False)  # Scheduled, In Progress, Completed
    assigned_to = Column(String(128), default="Unassigned", nullable=False)
    scheduled_date = Column(String(32), nullable=False)
    completed_date = Column(String(32), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    location = relationship("DrainageLocation", back_populates="maintenance_records")


class Incident(Base):
    __tablename__ = "incidents"
    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("drainage_locations.id"), nullable=False)
    title = Column(String(160), nullable=False)
    severity = Column(String(32), nullable=False)  # Critical, High, Medium, Low
    status = Column(String(32), default="Open", nullable=False)  # Open, Assigned, In Progress, Resolved
    probable_causes_json = Column(Text, default="[]", nullable=False)
    response_instructions = Column(Text, nullable=False)
    assigned_to = Column(String(128), default="Emergency Crew", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    location = relationship("DrainageLocation", back_populates="incidents")


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(32), default="Info", nullable=False)  # Critical, High, Warning, Info
    channel = Column(String(32), default="IN_APP", nullable=False)  # IN_APP, EMAIL, SMS
    is_read = Column(Boolean, default=False, nullable=False)
    location_id = Column(Integer, ForeignKey("drainage_locations.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class WeatherRecord(Base):
    __tablename__ = "weather_records"
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow)
    location_name = Column(String(128), default="Chennai Smart City", nullable=False)
    temperature_c = Column(Float, nullable=False)
    humidity_pct = Column(Float, nullable=False)
    rainfall_mm_hr = Column(Float, nullable=False)
    condition = Column(String(64), nullable=False)
    forecast_json = Column(Text, default="[]", nullable=False)
    source = Column(String(32), default="DEMO_MODE", nullable=False)


class SimulationHistory(Base):
    __tablename__ = "simulation_history"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    scenario_type = Column(String(64), nullable=False)
    rainfall_mm_hr = Column(Float, nullable=False)
    water_level_pct = Column(Float, nullable=False)
    flow_rate_lpm = Column(Float, nullable=False)
    blockage_pct = Column(Float, nullable=False)
    capacity_lpm = Column(Float, nullable=False)
    estimated_risk = Column(String(32), nullable=False)
    risk_probability = Column(Float, nullable=False)
    simulated_water_level_pct = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class SystemSetting(Base):
    __tablename__ = "system_settings"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(64), unique=True, index=True, nullable=False)
    value = Column(Text, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
