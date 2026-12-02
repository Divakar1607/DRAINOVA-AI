import React, { useEffect, useState } from "react";
import { CloudRain } from "lucide-react";
import { enterpriseApi } from "../services/enterpriseApi";

export default function WeatherPage() {
  const [weather, setWeather] = useState(null);
  useEffect(() => { enterpriseApi.getWeather().then(setWeather); }, []);

  if (!weather) return <div className="glass-card p-6 text-xs text-emerald-200">Loading weather telemetry...</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Weather Monitoring</h1>
          <p className="text-xs text-emerald-300/80">{weather.location_name}</p>
        </div>
        <span className="text-xs px-3 py-1 rounded-full bg-amber-950/70 border border-amber-500/30 text-amber-300">
          {weather.source}
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <div className="glass-card p-5"><div className="text-xs text-emerald-200/70">Temperature</div><div className="text-2xl font-bold text-white mt-1">{weather.temperature_c} °C</div></div>
        <div className="glass-card p-5"><div className="text-xs text-emerald-200/70">Rainfall</div><div className="text-2xl font-bold text-emerald-300 mt-1">{weather.rainfall_mm_hr} mm/hr</div></div>
        <div className="glass-card p-5"><div className="text-xs text-emerald-200/70">Humidity</div><div className="text-2xl font-bold text-white mt-1">{weather.humidity_pct}%</div></div>
        <div className="glass-card p-5"><div className="text-xs text-emerald-200/70">Condition</div><div className="text-lg font-bold text-white mt-1 flex items-center gap-2"><CloudRain className="w-5 h-5 text-emerald-400" />{weather.condition}</div></div>
      </div>

      <div className="glass-card p-5">
        <h2 className="text-sm font-semibold text-white mb-3">Short-Term Rainfall Forecast</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {(weather.forecast || []).map((f, i) => (
            <div key={i} className="p-3 rounded-xl bg-charcoal-950/60 border border-emerald-500/15 text-xs">
              <div className="font-bold text-emerald-300">{f.time}</div>
              <div className="text-white mt-1">{f.temp_c} °C • {f.rainfall_mm_hr} mm/hr</div>
              <div className="text-emerald-200/70 mt-0.5">{f.condition}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
