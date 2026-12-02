import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { enterpriseApi } from "../services/enterpriseApi";

export default function DrainageMonitoring() {
  const [locations, setLocations] = useState([]);
  const [selectedIds, setSelectedIds] = useState([1, 2, 3]);
  const [comparison, setComparison] = useState(null);

  useEffect(() => {
    enterpriseApi.getLocations().then(setLocations);
  }, []);

  useEffect(() => {
    if (selectedIds.length > 0) {
      enterpriseApi.compareLocations(selectedIds).then(setComparison).catch(() => {});
    }
  }, [selectedIds]);

  const toggleId = (id) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Drainage Monitoring &amp; Comparison</h1>
        <p className="text-xs text-emerald-300/80">Select drainage nodes to compare water level, flow rate, and blockage severity.</p>
      </div>

      {comparison && (
        <div className="glass-card p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h2 className="text-sm font-semibold text-white">Multi-Location Hydraulic Comparison</h2>
            <span className="text-xs px-3 py-1 rounded-full bg-red-950/70 border border-red-500/40 text-red-200">
              Highest Risk: {comparison.highest_risk_code} ({comparison.highest_risk_name})
            </span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={comparison.locations}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2d28" />
                <XAxis dataKey="code" stroke="#6ee7b7" fontSize={12} />
                <YAxis stroke="#6ee7b7" fontSize={12} />
                <Tooltip contentStyle={{ backgroundColor: "#111715", borderColor: "#059669", borderRadius: 12 }} />
                <Bar dataKey="water_level_pct" name="Water Level %" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="blockage_pct" name="Blockage %" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {locations.map((l) => {
          const active = selectedIds.includes(l.id);
          return (
            <div
              key={l.id}
              onClick={() => toggleId(l.id)}
              className={`glass-card p-4 cursor-pointer transition ${
                active ? "border-emerald-400 bg-emerald-950/30" : "hover:border-emerald-500/40"
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span className="font-bold text-emerald-300 text-sm">{l.code}</span>
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-900/60 text-emerald-200">{l.status}</span>
              </div>
              <div className="text-sm font-semibold text-white mb-2">{l.name}</div>
              <div className="text-xs text-emerald-200/70 space-y-1">
                <div>Water Level: <span className="text-white font-medium">{l.water_level_pct}%</span></div>
                <div>Flow Rate: <span className="text-white font-medium">{l.flow_rate_lpm} LPM</span></div>
                <div>Blockage: <span className="text-white font-medium">{l.blockage_pct}%</span></div>
                <div>Risk: <span className="text-emerald-300 font-semibold">{l.risk_level}</span></div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
