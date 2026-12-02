import React, { useEffect, useState } from "react";
import { CloudRain } from "lucide-react";
import { enterpriseApi } from "../services/enterpriseApi";
import { useToast } from "../context/ToastContext";

export default function FloodForecastPage() {
  const { addToast } = useToast();
  const [locations, setLocations] = useState([]);
  const [metrics, setMetrics] = useState(null);
  const [result, setResult] = useState(null);
  const [form, setForm] = useState({ location_id: 2, rainfall_mm_hr: 42, water_level_pct: 82, flow_rate_lpm: 210, blockage_pct: 65 });

  useEffect(() => {
    enterpriseApi.getLocations().then(setLocations);
    enterpriseApi.getMlMetrics().then(setMetrics);
  }, []);

  const runForecast = async (e) => {
    e.preventDefault();
    try {
      const res = await enterpriseApi.predictFlood({
        location_id: Number(form.location_id),
        rainfall_mm_hr: Number(form.rainfall_mm_hr),
        water_level_pct: Number(form.water_level_pct),
        flow_rate_lpm: Number(form.flow_rate_lpm),
        blockage_pct: Number(form.blockage_pct),
      });
      setResult(res);
      addToast(`Flood Risk: ${res.risk_category}`, "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">AI Flood Forecasting</h1>
        <p className="text-xs text-emerald-300/80">Random Forest + XGBoost Ensemble trained on synthetic demonstration data.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={runForecast} className="glass-card p-5 space-y-4">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <CloudRain className="w-4 h-4 text-emerald-400" /> Forecast Parameters
          </h2>
          <select
            value={form.location_id}
            onChange={(e) => setForm({ ...form, location_id: e.target.value })}
            className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-sm text-white"
          >
            {locations.map((l) => (
              <option key={l.id} value={l.id}>{l.code} – {l.name}</option>
            ))}
          </select>
          <div className="grid grid-cols-2 gap-3">
            {[
              ["rainfall_mm_hr", "Rainfall (mm/hr)"],
              ["water_level_pct", "Water Level (%)"],
              ["flow_rate_lpm", "Flow Rate (LPM)"],
              ["blockage_pct", "Blockage (%)"],
            ].map(([k, label]) => (
              <div key={k}>
                <label className="text-xs text-emerald-200/80 block mb-1">{label}</label>
                <input
                  type="number"
                  step="0.1"
                  value={form[k]}
                  onChange={(e) => setForm({ ...form, [k]: e.target.value })}
                  className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-sm text-white"
                />
              </div>
            ))}
          </div>
          <button type="submit" className="w-full py-2.5 rounded-xl emerald-gradient text-white font-semibold text-sm">
            Generate Flood Forecast
          </button>
        </form>

        <div className="glass-card p-5 space-y-3">
          <h2 className="text-sm font-semibold text-white">Forecast Result</h2>
          {result ? (
            <div className="space-y-3 text-sm">
              <div className="flex justify-between"><span className="text-emerald-200/70">Risk Category</span><span className="font-bold text-emerald-300">{result.risk_category}</span></div>
              <div className="flex justify-between"><span className="text-emerald-200/70">Risk Probability</span><span className="font-bold text-white">{result.risk_probability}%</span></div>
              <div className="flex justify-between"><span className="text-emerald-200/70">Confidence</span><span className="text-white">{result.confidence}%</span></div>
              <div className="p-3 rounded-xl bg-charcoal-950/70 border border-emerald-500/20 text-xs text-emerald-100">{result.explanation}</div>
            </div>
          ) : (
            <p className="text-xs text-emerald-200/60">Run forecast to view Random Forest + XGBoost risk classification and explanation.</p>
          )}
        </div>
      </div>

      {metrics?.flood_classification && (
        <div className="glass-card p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Model Evaluation Metrics ({metrics.dataset_type})</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
            <div className="p-3 rounded-xl bg-charcoal-950/60"><div className="text-emerald-300/70">Accuracy</div><div className="text-lg font-bold text-white">{(metrics.flood_classification.accuracy * 100).toFixed(1)}%</div></div>
            <div className="p-3 rounded-xl bg-charcoal-950/60"><div className="text-emerald-300/70">F1-Score</div><div className="text-lg font-bold text-white">{(metrics.flood_classification.f1_score * 100).toFixed(1)}%</div></div>
            <div className="p-3 rounded-xl bg-charcoal-950/60"><div className="text-emerald-300/70">MAE</div><div className="text-lg font-bold text-white">{metrics.flood_regression?.mae}</div></div>
            <div className="p-3 rounded-xl bg-charcoal-950/60"><div className="text-emerald-300/70">R² Score</div><div className="text-lg font-bold text-white">{metrics.flood_regression?.r2}</div></div>
          </div>
        </div>
      )}
    </div>
  );
}
