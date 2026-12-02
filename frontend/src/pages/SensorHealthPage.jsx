import React, { useEffect, useState } from "react";
import { enterpriseApi } from "../services/enterpriseApi";

export default function SensorHealthPage() {
  const [sensors, setSensors] = useState([]);
  useEffect(() => { enterpriseApi.getSensors().then(setSensors); }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">IoT Sensor Health Monitoring</h1>
        <p className="text-xs text-emerald-300/80">ESP32 ultrasonic &amp; dual flow sensor connectivity, battery, and anomaly scores.</p>
      </div>
      <div className="glass-card p-5 overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="text-emerald-300/80 border-b border-emerald-500/20">
            <tr>
              <th className="py-2">Sensor ID</th>
              <th className="py-2">Location</th>
              <th className="py-2">Status</th>
              <th className="py-2">Battery</th>
              <th className="py-2">Water (cm)</th>
              <th className="py-2">Flow (LPM)</th>
              <th className="py-2">Anomaly Score</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-emerald-500/10">
            {sensors.map((s) => (
              <tr key={s.id}>
                <td className="py-2.5 font-semibold text-emerald-300">{s.sensor_id}</td>
                <td className="py-2.5 text-white">{s.location_code} – {s.location_name}</td>
                <td className="py-2.5">
                  <span className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${s.connection_status === "ONLINE" ? "bg-emerald-950 text-emerald-300" : "bg-amber-950 text-amber-300"}`}>
                    {s.connection_status}
                  </span>
                </td>
                <td className="py-2.5">{s.battery_pct?.toFixed(0)}%</td>
                <td className="py-2.5">{s.water_level_cm}</td>
                <td className="py-2.5">{s.flow_rate_lpm}</td>
                <td className="py-2.5">{s.anomaly_score}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
