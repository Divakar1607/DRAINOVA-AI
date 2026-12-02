import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Droplets,
  MapPin,
  ShieldAlert,
  Wrench,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { enterpriseApi } from "../services/enterpriseApi";

const RISK_COLORS = {
  Safe: "#10b981",
  Low: "#34d399",
  Moderate: "#f59e0b",
  High: "#f97316",
  Critical: "#ef4444",
};

export default function OverviewDashboard() {
  const [data, setData] = useState(null);
  const [rangeDays, setRangeDays] = useState(7);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [loading, setLoading] = useState(true);
  const [wsStatus, setWsStatus] = useState("Connecting");

  useEffect(() => {
    setLoading(true);
    enterpriseApi
      .getDashboardOverview(rangeDays, startDate, endDate)
      .then(setData)
      .finally(() => setLoading(false));
  }, [rangeDays, startDate, endDate]);

  useEffect(() => {
    const token = localStorage.getItem("dg_token");
    if (!token) return;
    const wsUrl = enterpriseApi.API_BASE.replace(/^http/, "ws") + `/api/ws/telemetry?token=${encodeURIComponent(token)}`;
    let ws;
    let timer;
    let closed = false;

    const connect = () => {
      ws = new WebSocket(wsUrl);
      ws.onopen = () => setWsStatus("Live WS");
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.locations) {
            setData((prev) => (prev ? { ...prev, locations: msg.locations } : prev));
          }
        } catch {}
      };
      ws.onclose = () => {
        if (!closed) {
          setWsStatus("Reconnecting");
          timer = setTimeout(connect, 4000);
        }
      };
    };
    connect();
    return () => {
      closed = true;
      clearTimeout(timer);
      ws?.close();
    };
  }, []);

  if (loading || !data) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 animate-pulse">
        {[...Array(6)].map((_, i) => (
          <div key={i} className="glass-card h-28 bg-emerald-950/20" />
        ))}
      </div>
    );
  }

  const kpis = [
    { label: "Total Drainage Locations", value: data.kpis.total_locations, icon: MapPin, accent: "text-emerald-400" },
    { label: "Healthy Drains", value: data.kpis.healthy_drains, icon: CheckCircle2, accent: "text-emerald-300" },
    { label: "Blockages Detected", value: data.kpis.blockages_detected, icon: ShieldAlert, accent: "text-amber-400" },
    { label: "Critical Flood Risk", value: data.kpis.critical_flood_risk, icon: AlertTriangle, accent: "text-red-400" },
    { label: "Active Sensors", value: data.kpis.active_sensors, icon: Cpu, accent: "text-emerald-400" },
    { label: "Maintenance Required", value: data.kpis.maintenance_required, icon: Wrench, accent: "text-amber-300" },
  ];

  const chartData = data.recent_readings.map((r, i) => ({
    time: r.timestamp ? new Date(r.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : `T-${i}`,
    water: r.water_level_pct,
    flow1: r.flow1_lpm,
    flow2: r.flow2_lpm,
    rain: r.rainfall_mm_hr,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Smart City Drainage Overview</h1>
          <p className="text-xs text-emerald-300/80 mt-0.5">
            Real-time hydraulic telemetry, AI risk intelligence &amp; predictive maintenance
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className={`text-[11px] px-2.5 py-1 rounded-full border font-medium ${wsStatus === "Live WS" ? "bg-emerald-50 border-emerald-200 text-emerald-700" : "bg-amber-50 border-amber-200 text-amber-700"}`}>
            ● {wsStatus}
          </span>
          <div className="flex items-center gap-2 bg-charcoal-900/80 border border-emerald-500/20 p-1 rounded-xl">
          {[
            [1, "Today"],
            [7, "7D"],
            [30, "30D"],
            [90, "90D"],
          ].map(([days, label]) => (
            <button
              key={days}
              onClick={() => { setStartDate(""); setEndDate(""); setRangeDays(days); }}
              className={`px-2.5 py-1.5 rounded-lg text-xs font-medium transition ${
                !startDate && rangeDays === days ? "bg-emerald-600 text-white" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {label}
            </button>
          ))}
          <input type="date" aria-label="Start date" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="bg-white border border-slate-200 rounded-lg px-2 py-1 text-xs text-slate-700" />
          <input type="date" aria-label="End date" value={endDate} onChange={(e) => setEndDate(e.target.value)} className="bg-white border border-slate-200 rounded-lg px-2 py-1 text-xs text-slate-700" />
          </div>
        </div>
      </div>

      {/* 6 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        {kpis.map((k) => {
          const Icon = k.icon;
          return (
            <div key={k.label} className="glass-card p-4 hover:border-emerald-400/40 transition">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-emerald-200/70">{k.label}</span>
                <Icon className={`w-4 h-4 ${k.accent}`} />
              </div>
              <div className="text-2xl font-bold text-white">{k.value}</div>
            </div>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-card p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <Droplets className="w-4 h-4 text-emerald-400" /> Water Level (%) &amp; Rainfall (mm/hr)
            </h2>
            <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-950 border border-emerald-500/30 text-emerald-300">
              Source: {data.data_source}
            </span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="emeraldFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.5} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2d28" />
                <XAxis dataKey="time" stroke="#6ee7b7" fontSize={11} />
                <YAxis stroke="#6ee7b7" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#111715", borderColor: "#059669", borderRadius: 12 }} />
                <Area type="monotone" dataKey="water" name="Water Level %" stroke="#10b981" fill="url(#emeraldFill)" />
                <Area type="monotone" dataKey="rain" name="Rainfall mm/hr" stroke="#34d399" fill="transparent" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Flood-Risk Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data.risk_distribution} dataKey="value" nameKey="name" innerRadius={50} outerRadius={80} paddingAngle={4}>
                  {data.risk_distribution.map((entry) => (
                    <Cell key={entry.name} fill={RISK_COLORS[entry.name] || "#10b981"} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: "#111715", borderColor: "#059669", borderRadius: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Flow Rate + Location Risk Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card p-5">
          <h2 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
            <Activity className="w-4 h-4 text-emerald-400" /> Upstream vs Downstream Flow (LPM)
          </h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2d28" />
                <XAxis dataKey="time" stroke="#6ee7b7" fontSize={11} />
                <YAxis stroke="#6ee7b7" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#111715", borderColor: "#059669", borderRadius: 12 }} />
                <Bar dataKey="flow1" name="Upstream Flow" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="flow2" name="Downstream Flow" fill="#047857" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card p-5 overflow-x-auto">
          <h2 className="text-sm font-semibold text-white mb-3">Location-wise Risk Summary</h2>
          <table className="w-full text-xs text-left">
            <thead className="text-emerald-300/80 border-b border-emerald-500/20">
              <tr>
                <th className="py-2">Code</th>
                <th className="py-2">Location</th>
                <th className="py-2">Water %</th>
                <th className="py-2">Blockage %</th>
                <th className="py-2">Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-emerald-500/10">
              {data.locations.map((l) => (
                <tr key={l.id} className="hover:bg-emerald-950/30">
                  <td className="py-2 font-semibold text-emerald-300">{l.code}</td>
                  <td className="py-2 text-white">{l.name}</td>
                  <td className="py-2">{l.water_level_pct}%</td>
                  <td className="py-2">{l.blockage_pct}%</td>
                  <td className="py-2">
                    <span
                      className="px-2 py-0.5 rounded-full text-[11px] font-semibold"
                      style={{ backgroundColor: `${RISK_COLORS[l.risk_level] || "#10b981"}25`, color: RISK_COLORS[l.risk_level] || "#10b981" }}
                    >
                      {l.risk_level}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
