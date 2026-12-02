"""Optional MQTT IoT Subscriber for ESP32 Drainage Sensors."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy.orm import Session

from .database import DrainageLocation, SensorReading

_mqtt_state: Dict[str, Any] = {
    "enabled": os.getenv("MQTT_ENABLED", "false").lower() == "true",
    "connected": False,
    "broker": os.getenv("MQTT_BROKER", "localhost"),
    "topic": os.getenv("MQTT_TOPIC", "drainova/sensors/#"),
    "last_message_at": None,
    "last_error": None,
}


def get_mqtt_status() -> Dict[str, Any]:
    return dict(_mqtt_state)


def process_mqtt_payload(db: Session, raw_payload: str) -> Dict[str, Any]:
    """Validate and persist an incoming ESP32 JSON payload."""
    try:
        data = json.loads(raw_payload)
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid JSON payload") from exc

    code = str(data.get("location_code", "")).strip()
    if not code:
        raise ValueError("Missing location_code")

    loc = db.query(DrainageLocation).filter(DrainageLocation.code == code).first()
    if not loc:
        raise ValueError(f"Unknown location_code: {code}")

    wl = float(data["water_level_pct"])
    f1 = float(data["flow1_lpm"])
    f2 = float(data["flow2_lpm"])
    rain = float(data.get("rainfall_mm_hr", 0.0))

    reading = SensorReading(
        location_id=loc.id,
        sensor_id=str(data.get("sensor_id", f"MQTT-{code}")),
        water_level_pct=wl,
        flow1_lpm=f1,
        flow2_lpm=f2,
        rainfall_mm_hr=rain,
        source="REAL_IOT",
    )
    db.add(reading)
    loc.water_level_pct = wl
    loc.flow_rate_lpm = f1
    db.commit()

    _mqtt_state["last_message_at"] = datetime.now(timezone.utc).isoformat()
    return {"status": "ingested", "location_code": code, "water_level_pct": wl}
