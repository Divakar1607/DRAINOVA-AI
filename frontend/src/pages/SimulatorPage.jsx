import React, { useEffect, useState } from "react";
import { enterpriseApi } from "../services/enterpriseApi";

const PRESETS = [
  { name: "Normal Weather", rainfall_mm_hr: 5, water_level_pct: 25, flow_rate_lpm: 140, blockage_pct: 5, capacity_lpm: 550 },
  { name: "Moderate Rainfall", rainfall_mm_hr: 22, water_level_pct: 48, flow_rate_lpm: 240, blockage_pct: 15, capacity_lpm: 550 },
  { name: "Heavy Rainfall", rainfall_mm_hr: 55, water_level_pct: 68, flow_rate_lpm: 380, blockage_pct: 20, capacity_lpm: 550 },
  { name: "Extreme Rainfall", rainfall_mm_hr: 95, water_level_pct: 82, flow_rate_lpm: 490, blockage_pct: 25, capacity_lpm: 550 },
  { name: "Partial Blockage", rainfall_mm_hr: 15, water_level_pct: 58, flow_rate_lpm: 160, blockage_pct: 50, capacity_lpm: 550 },
  { name: "Complete Blockage", rainfall_mm_hr: 20, water_level_pct: 88, flow_rate_lpm: 60, blockage_pct: 92, capacity_lpm: 550 },
  { name: "Combined Heavy Rain & Blockage", rainfall_mm_hr: 75, water_level_pct: 90, flow_rate_lpm: 110, blockage_pct: 75, capacity_lpm: 550 },
];

export default function SimulatorPage() {
  const [params, setParams] = useState(PRESETS[0]);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);

  const runSim = async (p = params) => {
    const res = await enterpriseApi.runSimulation({ ...p, scenario_type: p.name });
    setResult(res);
    enterpriseApi.getSimulationHistory().then(setHistory);
  };

  useEffect(() => {
    runSim(PRESETS[0]);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">What-If Flood Simulator</h1>
        <p className="text-xs text-amber-300/90">SIMULATION MODE: Results are model-based hydraulic simulations, not live telemetry.</p>
      </div>

      <div className="flex flex-wrap gap-2">
        {PRESETS.map((p) => (
          <button
            key={p.name}
            onClick={() => { setParams(p); runSim(p); }}
            className="px-3 py-1.5 rounded-xl bg-emerald-950/70 border border-emerald-500/25 text-xs text-emerald-200 hover:bg-emerald-800/60"
          >
            {p.name}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card p-5 space-y-4">
          {[
            ["rainfall_mm_hr", "Rainfall Intensity (mm/hr)", 0, 120],
            ["water_level_pct", "Initial Water Level (%)", 0, 100],
            ["flow_rate_lpm", "Flow Rate (LPM)", 0, 800],
            ["blockage_pct", "Blockage Percentage (%)", 0, 100],
            ["capacity_lpm", "Drainage Capacity (LPM)", 200, 1000],
          ].map(([k, label, min, max]) => (
            <div key={k}>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-emerald-200/80">{label}</span>
                <span className="font-bold text-white">{params[k]}</span>
              </div>
              <input
                type="range"
                min={min}
                max={max}
                value={params[k]}
                onChange={(e) => {
                  const next = { ...params, name: "Custom", [k]: Number(e.target.value) };
                  setParams(next);
                }}
                onMouseUp={() => runSim(params)}
                onTouchEnd={() => runSim(params)}
                className="w-full accent-emerald-500"
              />
            </div>
          ))}
          <button onClick={() => runSim(params)} className="w-full py-2.5 rounded-xl emerald-gradient text-white font-semibold text-sm">
            Run Simulation
          </button>
        </div>

        <div className="glass-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Simulated Outcome</h2>
            <span className="text-[11px] px-2 py-0.5 rounded-full bg-amber-950 border border-amber-500/40 text-amber-300">SIMULATION</span>
          </div>
          {result && (
            <div className="space-y-3 text-sm">
              <div className="flex justify-between"><span className="text-emerald-200/70">Estimated Flood Risk</span><span className="font-bold text-emerald-300">{result.risk_category}</span></div>
              <div className="flex justify-between"><span className="text-emerald-200/70">Risk Probability</span><span className="font-bold text-white">{result.risk_probability}%</span></div>
              <div className="flex justify-between"><span className="text-emerald-200/70">Projected Water Level</span><span className="font-bold text-white">{result.simulated_water_level_pct}%</span></div>
              <div className="p-3 rounded-xl bg-charcoal-950/70 border border-emerald-500/20 text-xs text-emerald-100">{result.explanation}</div>
            </div>
          )}
        </div>
      </div>

      <div className="glass-card p-5">
        <h2 className="text-sm font-semibold text-white mb-2">Recent Simulation History</h2>
        <div className="space-y-2 text-xs">
          {history.slice(0, 5).map((h) => (
            <div key={h.id} className="flex justify-between p-2.5 rounded-xl bg-charcoal-950/50 border border-emerald-500/15">
              <span className="text-emerald-300 font-semibold">{h.scenario_type}</span>
              <span>Rain: {h.rainfall_mm_hr} mm/hr | Blockage: {h.blockage_pct}%</span>
              <span className="font-bold text-white">{h.estimated_risk} ({h.risk_probability}%)</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
