import React, { useEffect, useState } from "react";
import { Download, Upload } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { enterpriseApi } from "../services/enterpriseApi";
import { useToast } from "../context/ToastContext";

export default function AnalyticsPage() {
  const { addToast } = useToast();
  const [overview, setOverview] = useState(null);

  useEffect(() => {
    enterpriseApi.getDashboardOverview(30).then(setOverview);
  }, []);

  const handleCsvUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const res = await enterpriseApi.uploadCsv(file);
      addToast(`Uploaded ${res.rows_inserted} CSV rows`, "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const downloadSample = async () => {
    const blob = await enterpriseApi.downloadSampleCsv();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "drainova_sample.csv";
    a.click();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">Advanced Analytics &amp; Data Management</h1>
          <p className="text-xs text-emerald-300/80">Performance trends, CSV dataset ingestion, and sample export.</p>
        </div>
        <div className="flex gap-2">
          <button onClick={downloadSample} className="px-3 py-2 rounded-xl bg-charcoal-900 border border-emerald-500/30 text-xs text-emerald-200 flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" /> Sample CSV
          </button>
          <label className="px-3 py-2 rounded-xl emerald-gradient text-xs text-white font-semibold flex items-center gap-1.5 cursor-pointer">
            <Upload className="w-3.5 h-3.5" /> Upload CSV
            <input type="file" accept=".csv" onChange={handleCsvUpload} className="hidden" />
          </label>
        </div>
      </div>

      {overview && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="glass-card p-5">
            <h2 className="text-sm font-semibold text-white mb-3">Location Blockage Comparison (%)</h2>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={overview.locations}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1f2d28" />
                  <XAxis dataKey="code" stroke="#6ee7b7" fontSize={11} />
                  <YAxis stroke="#6ee7b7" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: "#111715", borderColor: "#059669", borderRadius: 12 }} />
                  <Bar dataKey="blockage_pct" name="Blockage %" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="glass-card p-5">
            <h2 className="text-sm font-semibold text-white mb-3">Water Level Trend (%)</h2>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={overview.recent_readings}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1f2d28" />
                  <XAxis dataKey="source" stroke="#6ee7b7" fontSize={11} />
                  <YAxis stroke="#6ee7b7" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: "#111715", borderColor: "#059669", borderRadius: 12 }} />
                  <Line type="monotone" dataKey="water_level_pct" name="Water Level %" stroke="#34d399" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
