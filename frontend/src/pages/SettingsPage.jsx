import React, { useEffect, useState } from "react";
import { enterpriseApi } from "../services/enterpriseApi";
import { useToast } from "../context/ToastContext";

export default function SettingsPage() {
  const { addToast } = useToast();
  const [settings, setSettings] = useState({});

  useEffect(() => {
    enterpriseApi.getSettings().then(setSettings);
  }, []);

  const save = async (key, value) => {
    await enterpriseApi.updateSetting(key, value);
    setSettings((prev) => ({ ...prev, [key]: value }));
    addToast(`Updated ${key}`, "success");
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold text-white">System Settings</h1>
        <p className="text-xs text-emerald-300/80">Configure telemetry data source, weather mode, and voice alert preferences.</p>
      </div>

      <div className="glass-card p-5 space-y-4 text-xs">
        <div>
          <label className="text-emerald-200/80 block mb-1">Active Data Source</label>
          <select
            value={settings.data_source || "SIMULATED"}
            onChange={(e) => save("data_source", e.target.value)}
            className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-white"
          >
            <option value="SIMULATED">Simulated Demonstration Data</option>
            <option value="REAL_IOT">Real IoT (ESP32 / Blynk)</option>
            <option value="CSV_UPLOAD">Uploaded CSV Dataset</option>
          </select>
        </div>
        <div>
          <label className="text-emerald-200/80 block mb-1">Weather Service Mode</label>
          <select
            value={settings.weather_mode || "DEMO_MODE"}
            onChange={(e) => save("weather_mode", e.target.value)}
            className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-white"
          >
            <option value="DEMO_MODE">Demonstration Weather Mode</option>
            <option value="LIVE_API">Live Weather API (Requires Key)</option>
          </select>
        </div>
      </div>
    </div>
  );
}
