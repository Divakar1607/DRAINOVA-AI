"""Automated PDF Report Generator for HIDPA - DrainGuard AI."""
from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from .database import (
    BlockageDetection,
    DrainageLocation,
    FloodPrediction,
    MaintenanceRecord,
    Sensor,
)


def generate_pdf_report(db: Session) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DrainGuardTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#064e3b"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "DrainGuardH2",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#047857"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = styles["BodyText"]

    locations: List[DrainageLocation] = db.query(DrainageLocation).all()
    sensors: List[Sensor] = db.query(Sensor).all()
    blockages: List[BlockageDetection] = db.query(BlockageDetection).order_by(BlockageDetection.timestamp.desc()).limit(10).all()
    predictions: List[FloodPrediction] = db.query(FloodPrediction).order_by(FloodPrediction.timestamp.desc()).limit(10).all()
    maint: List[MaintenanceRecord] = db.query(MaintenanceRecord).order_by(MaintenanceRecord.created_at.desc()).limit(10).all()

    total = len(locations)
    healthy = sum(1 for l in locations if l.status == "Healthy")
    critical = sum(1 for l in locations if l.risk_level in ("High", "Critical"))
    active_sensors = sum(1 for s in sensors if s.connection_status == "ONLINE")

    story = []
    story.append(Paragraph("DRAINOVA AI – Intelligent Drainage &amp; Urban Flood Prediction System", title_style))
    story.append(Paragraph("<i>\"Smarter Drainage. Safer Cities.\"</i>", body_style))
    story.append(Paragraph(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", body_style))
    story.append(Spacer(1, 12))

    # Executive Summary
    story.append(Paragraph("1. Executive Summary", h2_style))
    story.append(
        Paragraph(
            f"This report summarizes smart-city drainage telemetry across <b>{total}</b> monitored locations. "
            f"Currently, <b>{healthy}</b> drains are operating in Healthy state, <b>{critical}</b> locations exhibit "
            f"High/Critical flood risk, and <b>{active_sensors}/{len(sensors)}</b> IoT sensors are online.",
            body_style,
        )
    )
    story.append(Spacer(1, 8))

    # Drainage Status Table
    story.append(Paragraph("2. Drainage Network Status", h2_style))
    loc_rows = [["Code", "Location", "Water %", "Flow (LPM)", "Blockage %", "Risk", "Status"]]
    for l in locations:
        loc_rows.append([l.code, l.name[:26], f"{l.water_level_pct:.1f}%", f"{l.flow_rate_lpm:.0f}", f"{l.blockage_pct:.1f}%", l.risk_level, l.status])
    t = Table(loc_rows, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#065f46")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#ecfdf5")]),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 8))

    # Blockage & Flood Risk
    story.append(Paragraph("3. AI Blockage & Flood Risk Analysis", h2_style))
    story.append(
        Paragraph(
            f"Recent ML evaluations recorded {len(blockages)} blockage assessments and {len(predictions)} flood-risk forecasts. "
            "Predictions combine Random Forest and XGBoost ensembles trained on hydraulic telemetry.",
            body_style,
        )
    )
    if predictions:
        pred_rows = [["Location ID", "Risk Category", "Probability", "Confidence", "Explanation"]]
        for p in predictions[:6]:
            pred_rows.append([str(p.location_id), p.risk_category, f"{p.risk_probability:.1f}%", f"{p.confidence:.1f}%", p.explanation[:48] + "..."])
        pt = Table(pred_rows, repeatRows=1)
        pt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#047857")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                ]
            )
        )
        story.append(pt)

    # Maintenance
    story.append(Paragraph("4. Predictive Maintenance Recommendations", h2_style))
    if maint:
        for m in maint[:5]:
            story.append(Paragraph(f"• <b>[{m.priority}]</b> {m.title} — Status: {m.status} (Assigned: {m.assigned_to}, Due: {m.scheduled_date})", body_style))
    else:
        story.append(Paragraph("No pending maintenance tasks.", body_style))

    story.append(Paragraph("5. Conclusion", h2_style))
    story.append(
        Paragraph(
            "Continued real-time ESP32 telemetry, proactive hydro-jetting at high-risk culverts, and regular sensor calibration "
            "are recommended to minimize urban waterlogging.",
            body_style,
        )
    )

    doc.build(story)
    return buffer.getvalue()
