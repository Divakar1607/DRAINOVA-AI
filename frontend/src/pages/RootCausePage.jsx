import React, { useEffect, useState } from "react";
import { enterpriseApi } from "../services/enterpriseApi";
import { useToast } from "../context/ToastContext";

export default function RootCausePage() {
  const { addToast } = useToast();
  const [locations, setLocations] = useState([]);
  const [history, setHistory] = useState([]);
  const [result, setResult] = useState(null);
  const [form, setForm] = useState({ location_id: 2, water_level_pct: 76, flow1_lpm: 195, flow2_lpm: 70, rainfall_mm_hr: 18, is_sensor_faulty: false });

  useEffect(() => {
    enterpriseApi.getLocations().then(setLocations);
    enterpriseApi.getRootCauseHistory().then(setHistory);
  }, []);

  const analyze = async (e) => {
    e.preventDefault();
    try {
      const res = await enterpriseApi.analyzeRootCause({
        ...form,
        location_id: Number(form.location_id),
        water_level_pct: Number(form.water_level_pct),
        flow1_lpm: Number(form.flow1_lpm),
        flow2_lpm: Number(form.flow2_lpm),
        rainfall_mm_hr: Number(form.rainfall_mm_hr),
      });
      setResult(res);
      enterpriseApi.getRootCauseHistory().then(setHistory);
      addToast(`Probable cause: ${res.primary_cause}`, "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">AI Root Cause Analysis</h1>
        <p className="text-xs text-emerald-300/80">Probable cause inference from hydraulic telemetry (physical inspection required for confirmation).</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={analyze} className="glass-card p-5 space-y-4">
          <select value={form.location_id} onChange={(e) => setForm({ ...form, location_id: e.target.value })} className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-sm text-white">
            {locations.map((l) => <option key={l.id} value={l.id}>{l.code} – {l.name}</option>)}
          </select>
          <div className="grid grid-cols-2 gap-3">
            {[["water_level_pct", "Water Level %"], ["flow1_lpm", "Flow 1 (LPM)"], ["flow2_lpm", "Flow 2 (LPM)"], ["rainfall_mm_hr", "Rainfall (mm/hr)"]].map(([k, lbl]) => (
              <div key={k}>
                <label className="text-xs text-emerald-200/80 block mb-1">{lbl}</label>
                <input type="number" step="0.1" value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-sm text-white" />
              </div>
            ))}
          </div>
          <label className="flex items-center gap-2 text-xs text-emerald-200">
            <input type="checkbox" checked={form.is_sensor_faulty} onChange={(e) => setForm({ ...form, is_sensor_faulty: e.target.checked })} />
            Include sensor fault flag
          </label>
          <button type="submit" className="w-full py-2.5 rounded-xl emerald-gradient text-white font-semibold text-sm">Diagnose Probable Cause</button>
        </form>

        <div className="glass-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Diagnostic Evidence</h2>
            <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-50 border border-amber-200 text-amber-800 font-semibold">
              RULE-BASED HYDRAULIC (NOT ML)
            </span>
          </div>
          {result ? (
            <div className="space-y-3 text-xs">
              <div className="text-base font-bold text-emerald-300">Most Likely: {result.primary_cause} ({result.confidence}%)</div>
              <div>
                <div className="text-emerald-200/70 mb-1">Supporting Evidence:</div>
                <ul className="list-disc pl-4 space-y-1 text-emerald-100">{result.supporting_evidence.map((e, i) => <li key={i}>{e}</li>)}</ul>
              </div>
              <div className="p-3 rounded-xl bg-charcoal-950/70 border border-emerald-500/20 text-emerald-100">{result.recommended_action}</div>
              <div className="text-[11px] text-amber-300/80">{result.disclaimer}</div>
            </div>
          ) : <p className="text-xs text-emerald-200/60">Run diagnostic to inspect probable causes.</p>}
        </div>
      </div>

      <div className="glass-card p-5 space-y-2">
        <h2 className="text-sm font-semibold text-white mb-2">Recent Root Cause Records</h2>
        {history.slice(0, 6).map((h) => (
          <div key={h.id} className="p-3 rounded-xl bg-charcoal-950/50 border border-emerald-500/15 flex flex-wrap justify-between gap-2 text-xs">
            <span className="font-semibold text-emerald-300">{h.location_code} — {h.primary_cause} ({h.confidence}%)</span>
            <span className="text-emerald-100/70">{h.recommended_action}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
