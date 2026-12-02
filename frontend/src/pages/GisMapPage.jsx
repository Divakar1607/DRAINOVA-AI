import React, { useEffect, useState } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { enterpriseApi } from "../services/enterpriseApi";

const RISK_COLOR = {
  Safe: "#10b981",
  Low: "#34d399",
  Moderate: "#f59e0b",
  High: "#f97316",
  Critical: "#ef4444",
};

export default function GisMapPage() {
  const [locations, setLocations] = useState([]);
  const [riskFilter, setRiskFilter] = useState("ALL");

  useEffect(() => {
    enterpriseApi.getLocations().then(setLocations);
  }, []);

  const filtered = riskFilter === "ALL" ? locations : locations.filter((l) => l.risk_level === riskFilter);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">GIS Flood Risk Heatmap</h1>
          <p className="text-xs text-emerald-300/80">Configurable demonstration coordinates with live risk &amp; blockage overlays.</p>
        </div>
        <select
          value={riskFilter}
          onChange={(e) => setRiskFilter(e.target.value)}
          className="bg-charcoal-900 border border-emerald-500/30 rounded-xl px-3 py-2 text-xs text-white"
        >
          <option value="ALL">All Risk Levels</option>
          {["Safe", "Low", "Moderate", "High", "Critical"].map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
      </div>

      <div className="glass-card p-2 h-[520px] overflow-hidden">
        <MapContainer center={[13.02, 80.22]} zoom={11} style={{ height: "100%", width: "100%", borderRadius: "0.75rem" }}>
          <TileLayer url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png" />
          {filtered.map((l) => (
            <CircleMarker
              key={l.id}
              center={[l.latitude, l.longitude]}
              radius={l.risk_level === "Critical" ? 16 : l.risk_level === "High" ? 13 : 10}
              pathOptions={{
                color: RISK_COLOR[l.risk_level] || "#10b981",
                fillColor: RISK_COLOR[l.risk_level] || "#10b981",
                fillOpacity: 0.55,
              }}
            >
              <Popup>
                <div className="text-xs text-gray-900 space-y-1">
                  <div className="font-bold">{l.code} – {l.name}</div>
                  <div>Water Level: {l.water_level_pct}%</div>
                  <div>Blockage: {l.blockage_pct}%</div>
                  <div>Risk: <b>{l.risk_level}</b></div>
                </div>
              </Popup>
            </CircleMarker>
          ))}
        </MapContainer>
      </div>
    </div>
  );
}
