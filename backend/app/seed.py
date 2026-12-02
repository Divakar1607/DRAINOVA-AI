"""Initial database seeding for HIDPA - DrainGuard AI demonstration."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from .auth import get_password_hash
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
    SystemSetting,
    User,
    WeatherRecord,
)
from .ml_engine import ml_engine


def seed_database(db: Session) -> None:
    if db.query(User).count() == 0:
        users = [
            User(
                username="admin",
                email="admin@drainguard.ai",
                full_name="Dr. Aravind Kumar (Admin)",
                hashed_password=get_password_hash("admin123"),
                role="ADMIN",
            ),
            User(
                username="operator",
                email="operator@drainguard.ai",
                full_name="Priya Sundaram (Operator)",
                hashed_password=get_password_hash("operator123"),
                role="OPERATOR",
            ),
            User(
                username="viewer",
                email="viewer@drainguard.ai",
                full_name="Karthik Raj (Viewer)",
                hashed_password=get_password_hash("viewer123"),
                role="VIEWER",
            ),
        ]
        db.add_all(users)
        db.commit()

    if db.query(DrainageLocation).count() > 0:
        return

    now = datetime.now(timezone.utc)
    locations_data = [
        ("D-101", "T. Nagar Usman Road Junction", "Zone A - Central", 13.0418, 80.2341, 600.0, 180.0, "Healthy", "Safe", 24.0, 145.0, 6.0),
        ("D-102", "Velachery Main Culvert", "Zone B - South", 12.9815, 80.2180, 520.0, 160.0, "Critical", "Critical", 86.0, 72.0, 78.0),
        ("D-103", "Adyar Canal Outfall", "Zone B - South", 13.0012, 80.2565, 750.0, 200.0, "Warning", "High", 71.0, 210.0, 48.0),
        ("D-104", "Anna Nagar 2nd Avenue", "Zone C - West", 13.0850, 80.2101, 550.0, 150.0, "Healthy", "Low", 32.0, 160.0, 12.0),
        ("D-105", "Guindy Industrial Drain", "Zone D - Industrial", 13.0067, 80.2206, 620.0, 170.0, "Warning", "Moderate", 58.0, 185.0, 36.0),
        ("D-106", "Mylapore Tank North", "Zone A - Central", 13.0368, 80.2676, 480.0, 140.0, "Healthy", "Safe", 21.0, 110.0, 4.0),
        ("D-107", "Tambaram East Underpass", "Zone E - Suburban", 12.9249, 80.1275, 500.0, 155.0, "Critical", "High", 79.0, 95.0, 64.0),
        ("D-108", "Perambur Flyover Basin", "Zone C - North", 13.1185, 80.2337, 540.0, 160.0, "Maintenance", "Moderate", 49.0, 130.0, 31.0),
    ]

    locations = []
    for code, name, zone, lat, lon, cap, depth, status, risk, wl, flow, blk in locations_data:
        loc = DrainageLocation(
            code=code,
            name=name,
            zone=zone,
            latitude=lat,
            longitude=lon,
            capacity_lpm=cap,
            depth_cm=depth,
            status=status,
            risk_level=risk,
            water_level_pct=wl,
            flow_rate_lpm=flow,
            blockage_pct=blk,
            last_cleaned_at=now - timedelta(days=14 if status == "Healthy" else 42),
        )
        locations.append(loc)
    db.add_all(locations)
    db.commit()

    for idx, loc in enumerate(locations):
        db.refresh(loc)
        is_stale = loc.code == "D-108"
        sensor = Sensor(
            sensor_id=f"ESP32-{loc.code}",
            location_id=loc.id,
            sensor_type="Ultrasonic + Dual YF-S201 Flow",
            connection_status="STALE" if is_stale else "ONLINE",
            battery_pct=94.0 - idx * 4.5,
            last_seen_at=now - timedelta(minutes=18 if is_stale else 1),
            water_level_cm=round(loc.depth_cm * loc.water_level_pct / 100.0, 1),
            flow_rate_lpm=loc.flow_rate_lpm,
            anomaly_score=0.72 if loc.blockage_pct > 60 else 0.08,
            is_faulty=is_stale,
        )
        db.add(sensor)

        # Seed 8 historical readings per location
        for h in range(8, 0, -1):
            ts = now - timedelta(hours=h * 2)
            wl_h = max(8.0, min(98.0, loc.water_level_pct - h * 1.4 + (idx % 3)))
            f1_h = max(20.0, loc.flow_rate_lpm + h * 3.0)
            f2_h = max(10.0, f1_h * (1.0 - loc.blockage_pct / 115.0))
            db.add(
                SensorReading(
                    location_id=loc.id,
                    sensor_id=f"ESP32-{loc.code}",
                    timestamp=ts,
                    water_level_pct=round(wl_h, 1),
                    flow1_lpm=round(f1_h, 1),
                    flow2_lpm=round(f2_h, 1),
                    rainfall_mm_hr=round(18.5 if loc.risk_level in ("High", "Critical") else 4.2, 1),
                    source="SIMULATED",
                    is_anomaly=loc.blockage_pct > 70 and h == 1,
                    anomaly_reason="High blockage flow divergence" if (loc.blockage_pct > 70 and h == 1) else None,
                )
            )

        # Seed ML blockage, flood prediction, and root cause
        f2 = loc.flow_rate_lpm * max(0.1, 1.0 - loc.blockage_pct / 110.0)
        b_res = ml_engine.predict_blockage(loc.water_level_pct, loc.flow_rate_lpm, f2, 22.0 if loc.risk_level in ("High", "Critical") else 5.0, loc.capacity_lpm)
        db.add(
            BlockageDetection(
                location_id=loc.id,
                severity=b_res["severity"],
                confidence=b_res["confidence"],
                flow_ratio=b_res["flow_ratio"],
                water_level_pct=loc.water_level_pct,
                rainfall_mm_hr=22.0 if loc.risk_level in ("High", "Critical") else 5.0,
                recommendation=b_res["recommendation"],
                source="ML_MODEL",
            )
        )

        f_res = ml_engine.predict_flood(22.0 if loc.risk_level in ("High", "Critical") else 5.0, loc.water_level_pct, loc.flow_rate_lpm, loc.capacity_lpm, loc.blockage_pct)
        db.add(
            FloodPrediction(
                location_id=loc.id,
                risk_category=f_res["risk_category"],
                risk_probability=f_res["risk_probability"],
                confidence=f_res["confidence"],
                model_used=f_res["model_used"],
                explanation=f_res["explanation"],
                rainfall_mm_hr=22.0 if loc.risk_level in ("High", "Critical") else 5.0,
                water_level_pct=loc.water_level_pct,
                flow_rate_lpm=loc.flow_rate_lpm,
                blockage_pct=loc.blockage_pct,
            )
        )

        r_res = ml_engine.analyze_root_cause(loc.water_level_pct, loc.flow_rate_lpm, f2, 22.0 if loc.risk_level in ("High", "Critical") else 5.0, loc.capacity_lpm, is_stale)
        db.add(
            RootCauseAnalysis(
                location_id=loc.id,
                primary_cause=r_res["primary_cause"],
                alternative_causes_json=json.dumps(r_res["alternative_causes"]),
                evidence_json=json.dumps(r_res["supporting_evidence"]),
                confidence=r_res["confidence"],
                recommended_action=r_res["recommended_action"],
            )
        )

    # Maintenance records
    db.add_all(
        [
            MaintenanceRecord(
                location_id=locations[1].id,
                title="Emergency Hydro-Jetting at Velachery Culvert",
                description="Clear 78% probable plastic/silt blockage before evening peak.",
                priority="Critical",
                status="In Progress",
                assigned_to="Team Alpha (Ramesh)",
                scheduled_date=(now + timedelta(days=0)).strftime("%Y-%m-%d"),
            ),
            MaintenanceRecord(
                location_id=locations[6].id,
                title="Tambaram Underpass Grate & Silt Clearing",
                description="High water level and 64% blockage detected.",
                priority="High",
                status="Scheduled",
                assigned_to="Team Beta (Suresh)",
                scheduled_date=(now + timedelta(days=1)).strftime("%Y-%m-%d"),
            ),
            MaintenanceRecord(
                location_id=locations[7].id,
                title="ESP32-D108 Sensor Recalibration",
                description="Investigate stale telemetry and ultrasonic probe.",
                priority="Medium",
                status="Scheduled",
                assigned_to="IoT Field Tech",
                scheduled_date=(now + timedelta(days=2)).strftime("%Y-%m-%d"),
            ),
        ]
    )

    # Incidents
    db.add_all(
        [
            Incident(
                location_id=locations[1].id,
                title="Critical Blockage & Flood Risk at D-102 (Velachery Main Culvert)",
                severity="Critical",
                status="In Progress",
                probable_causes_json=json.dumps(["Plastic waste", "Mud and sand"]),
                response_instructions="1. Dispatch hydro-jetting truck immediately. 2. Set up traffic diversion near culvert. 3. Monitor downstream water level.",
                assigned_to="Emergency Crew Alpha",
            ),
            Incident(
                location_id=locations[6].id,
                title="High Water Level Alert at D-107 (Tambaram East Underpass)",
                severity="High",
                status="Open",
                probable_causes_json=json.dumps(["Heavy rainfall", "Leaves"]),
                response_instructions="1. Inspect inlet grates for leaf accumulation. 2. Activate auxiliary sump pump if level exceeds 85%.",
                assigned_to="Emergency Crew Beta",
            ),
        ]
    )

    # Notifications
    db.add_all(
        [
            Notification(
                title="Critical Blockage Detected — D-102",
                message="Velachery Main Culvert reached 86% water level with 78% blockage.",
                severity="Critical",
                channel="IN_APP",
                is_read=False,
                location_id=locations[1].id,
            ),
            Notification(
                title="Sensor Stale Warning — ESP32-D108",
                message="No telemetry received from Perambur Flyover Basin for 18 minutes.",
                severity="Warning",
                channel="IN_APP",
                is_read=False,
                location_id=locations[7].id,
            ),
            Notification(
                title="Maintenance Scheduled — D-107",
                message="Tambaram East Underpass grate clearing scheduled for tomorrow.",
                severity="Info",
                channel="EMAIL",
                is_read=True,
                location_id=locations[6].id,
            ),
        ]
    )

    # Weather record (Demo Mode)
    db.add(
        WeatherRecord(
            location_name="Chennai Smart City (Demo)",
            temperature_c=29.4,
            humidity_pct=78.0,
            rainfall_mm_hr=18.5,
            condition="Moderate Monsoon Showers",
            forecast_json=json.dumps(
                [
                    {"time": "+3h", "temp_c": 28.8, "rainfall_mm_hr": 24.0, "condition": "Heavy Rain"},
                    {"time": "+6h", "temp_c": 27.5, "rainfall_mm_hr": 15.2, "condition": "Moderate Rain"},
                    {"time": "+12h", "temp_c": 28.1, "rainfall_mm_hr": 6.4, "condition": "Light Showers"},
                    {"time": "+24h", "temp_c": 30.2, "rainfall_mm_hr": 1.0, "condition": "Partly Cloudy"},
                ]
            ),
            source="DEMO_MODE",
        )
    )

    # System settings
    db.add_all(
        [
            SystemSetting(key="data_source", value="SIMULATED"),
            SystemSetting(key="voice_alerts_enabled", value="true"),
            SystemSetting(key="voice_language", value="en-US"),
            SystemSetting(key="weather_mode", value="DEMO_MODE"),
        ]
    )
    db.commit()
