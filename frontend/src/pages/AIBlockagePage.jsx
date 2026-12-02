import React, { useEffect, useState } from "react";
import { ShieldAlert } from "lucide-react";
import { enterpriseApi } from "../services/enterpriseApi";
import { useToast } from "../context/ToastContext";

export default function AIBlockagePage() {
  const { addToast } = useToast();
  const [locations, setLocations] = useState([]);
  const [history, setHistory] = useState([]);
  const [result, setResult] = useState(null);
  const [form, setForm] = useState({ location_id: 2, water_level_pct: 78, flow1_lpm: 190, flow2_lpm: 65, rainfall_mm_hr: 28 });

  useEffect(() => {
    enterpriseApi.getLocations().then(setLocations);
    enterpriseApi.getBlockageHistory().then(setHistory);
  }, []);

  const runDetection = async (e) => {
    e.preventDefault();
    try {
      const res = await enterpriseApi.predictBlockage({
        ...form,
        location_id: Number(form.location_id),
        water_level_pct: Number(form.water_level_pct),
        flow1_lpm: Number(form.flow1_lpm),
        flow2_lpm: Number(form.flow2_lpm),
        rainfall_mm_hr: Number(form.rainfall_mm_hr),
      });
      setResult(res);
      enterpriseApi.getBlockageHistory().then(setHistory);
      addToast(`Blockage classified as ${res.severity}`, "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">AI-Powered Blockage Detection</h1>
        <p className="text-xs text-emerald-300/80">Random Forest classification using water level, upstream/downstream flow ratio, and rainfall.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={runDetection} className="glass-card p-5 space-y-4">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-emerald-400" /> Run Blockage Inference
          </h2>
          <div>
            <label className="text-xs text-emerald-200/80 block mb-1">Drainage Location</label>
            <select
              value={form.location_id}
              onChange={(e) => setForm({ ...form, location_id: e.target.value })}
              className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-sm text-white"
            >
              {locations.map((l) => (
                <option key={l.id} value={l.id}>{l.code} – {l.name}</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {[
              ["water_level_pct", "Water Level (%)"],
              ["flow1_lpm", "Upstream Flow (LPM)"],
              ["flow2_lpm", "Downstream Flow (LPM)"],
              ["rainfall_mm_hr", "Rainfall (mm/hr)"],
            ].map(([key, label]) => (
              <div key={key}>
                <label className="text-xs text-emerald-200/80 block mb-1">{label}</label>
                <input
                  type="number"
                  step="0.1"
                  value={form[key]}
                  onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                  className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-sm text-white"
                />
              </div>
            ))}
          </div>
          <button type="submit" className="w-full py-2.5 rounded-xl emerald-gradient text-white font-semibold text-sm">
            Analyze Blockage Severity
          </button>
        </form>

        <div className="glass-card p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Inference Output</h2>
          {result ? (
            <div className="space-y-3 text-sm">
              <div className="flex items-center justify-between">
                <span className="text-emerald-200/70">Severity</span>
                <span className="px-3 py-1 rounded-full bg-emerald-900/70 text-emerald-200 font-bold">{result.severity}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-emerald-200/70">Model Confidence</span>
                <span className="text-white font-semibold">{result.confidence}%</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-emerald-200/70">Flow Ratio (F2/F1)</span>
                <span className="text-white font-semibold">{result.flow_ratio}</span>
              </div>
              <div className="p-3 rounded-xl bg-charcoal-950/70 border border-emerald-500/20 text-xs text-emerald-100">
                {result.recommendation}
              </div>
              <div className="text-[11px] text-emerald-300/60">{result.note}</div>
            </div>
          ) : (
            <p className="text-xs text-emerald-200/60">Submit sensor parameters to run Random Forest blockage classification.</p>
          )}
        </div>
      </div>

      <div className="glass-card p-5 overflow-x-auto">
        <h2 className="text-sm font-semibold text-white mb-3">Detection History</h2>
        <table className="w-full text-xs text-left">
          <thead className="text-emerald-300/80 border-b border-emerald-500/20">
            <tr>
              <th className="py-2">Location</th>
              <th className="py-2">Severity</th>
              <th className="py-2">Confidence</th>
              <th className="py-2">Flow Ratio</th>
              <th className="py-2">Recommendation</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-emerald-500/10">
            {history.map((h) => (
              <tr key={h.id}>
                <td className="py-2 font-semibold text-emerald-300">{h.location_code}</td>
                <td className="py-2 text-white">{h.severity}</td>
                <td className="py-2">{h.confidence}%</td>
                <td className="py-2">{h.flow_ratio}</td>
                <td className="py-2 text-emerald-100/80">{h.recommendation}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
