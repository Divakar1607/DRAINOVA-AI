"""Configurable Email (SMTP) and SMS (Twilio) Alert Dispatcher for DRAINOVA AI."""
from __future__ import annotations

import os
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Dict, Tuple

import httpx
from sqlalchemy.orm import Session

from .database import Notification

# In-memory deduplication cache: (location_code, severity, channel) -> last_sent_utc
_ALERT_CACHE: Dict[Tuple[str, str, str], datetime] = {}
COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN_SECONDS", "300"))


def _is_duplicate(location_code: str, severity: str, channel: str) -> bool:
    key = (location_code, severity, channel)
    now = datetime.now(timezone.utc)
    last = _ALERT_CACHE.get(key)
    if last and (now - last) < timedelta(seconds=COOLDOWN_SECONDS):
        return True
    _ALERT_CACHE[key] = now
    return False


def send_email_alert(db: Session, location_code: str, severity: str, message: str, location_id: int | None = None) -> str:
    if _is_duplicate(location_code, severity, "EMAIL"):
        return "DEDUPLICATED"

    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    recipient = os.getenv("ALERT_EMAIL_TO", "").strip()

    status = "SKIPPED_UNCONFIGURED"
    if host and recipient:
        try:
            msg = EmailMessage()
            msg["Subject"] = f"[DRAINOVA AI] {severity} Alert at {location_code}"
            msg["From"] = user or "alerts@drainova.ai"
            msg["To"] = recipient
            msg.set_content(message)
            with smtplib.SMTP(host, port, timeout=5) as server:
                if user and password:
                    server.starttls()
                    server.login(user, password)
                server.send_message(msg)
            status = "SENT"
        except Exception:
            status = "FAILED"

    db.add(
        Notification(
            title=f"{severity} Email Alert ({status}) — {location_code}",
            message=message,
            severity=severity,
            channel="EMAIL",
            is_read=False,
            location_id=location_id,
        )
    )
    db.commit()
    return status


def send_sms_alert(db: Session, location_code: str, severity: str, message: str, location_id: int | None = None) -> str:
    if _is_duplicate(location_code, severity, "SMS"):
        return "DEDUPLICATED"

    sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    from_num = os.getenv("TWILIO_FROM_NUMBER", "").strip()
    to_num = os.getenv("ALERT_SMS_TO", "").strip()

    status = "SKIPPED_UNCONFIGURED"
    if sid and token and from_num and to_num:
        try:
            resp = httpx.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                data={"From": from_num, "To": to_num, "Body": f"[DRAINOVA AI] {severity} @ {location_code}: {message}"},
                auth=(sid, token),
                timeout=5.0,
            )
            status = "SENT" if resp.status_code in (200, 201) else "FAILED"
        except Exception:
            status = "FAILED"

    db.add(
        Notification(
            title=f"{severity} SMS Alert ({status}) — {location_code}",
            message=message,
            severity=severity,
            channel="SMS",
            is_read=False,
            location_id=location_id,
        )
    )
    db.commit()
    return status
