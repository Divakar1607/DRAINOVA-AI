import React, { useEffect, useState } from "react";
import { enterpriseApi } from "../services/enterpriseApi";
import { useToast } from "../context/ToastContext";

export default function MaintenancePage() {
  const { addToast } = useToast();
  const [records, setRecords] = useState([]);
  const [locations, setLocations] = useState([]);
  const [form, setForm] = useState({ location_id: 2, title: "", description: "", priority: "High", assigned_to: "Team Alpha", scheduled_date: "2026-12-05" });

  const load = () => enterpriseApi.getMaintenance().then(setRecords);
  useEffect(() => {
    load();
    enterpriseApi.getLocations().then(setLocations);
  }, []);

  const createTask = async (e) => {
    e.preventDefault();
    try {
      await enterpriseApi.createMaintenance({ ...form, location_id: Number(form.location_id) });
      setForm({ ...form, title: "", description: "" });
      load();
      addToast("Maintenance task scheduled", "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const updateStatus = async (id, status) => {
    await enterpriseApi.updateMaintenance(id, { status });
    load();
    addToast(`Task marked ${status}`, "success");
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Predictive Maintenance</h1>
        <p className="text-xs text-emerald-300/80">Schedule, assign, and track drainage cleaning and sensor repair tasks.</p>
      </div>

      <form onSubmit={createTask} className="glass-card p-5 grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
        <div>
          <label className="text-xs text-emerald-200/80 block mb-1">Location</label>
          <select value={form.location_id} onChange={(e) => setForm({ ...form, location_id: e.target.value })} className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-xs text-white">
            {locations.map((l) => <option key={l.id} value={l.id}>{l.code}</option>)}
          </select>
        </div>
        <div className="md:col-span-2">
          <label className="text-xs text-emerald-200/80 block mb-1">Task Title</label>
          <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Hydro-jetting & silt removal" className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-xs text-white" />
        </div>
        <div>
          <label className="text-xs text-emerald-200/80 block mb-1">Priority</label>
          <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })} className="w-full bg-charcoal-950 border border-emerald-500/25 rounded-xl px-3 py-2 text-xs text-white">
            {["Critical", "High", "Medium", "Low"].map((p) => <option key={p}>{p}</option>)}
          </select>
        </div>
        <button type="submit" className="py-2 px-4 rounded-xl emerald-gradient text-white font-semibold text-xs">Add Schedule</button>
      </form>

      <div className="glass-card p-5 overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="text-emerald-300/80 border-b border-emerald-500/20">
            <tr>
              <th className="py-2">Location</th>
              <th className="py-2">Task</th>
              <th className="py-2">Priority</th>
              <th className="py-2">Assigned</th>
              <th className="py-2">Due</th>
              <th className="py-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-emerald-500/10">
            {records.map((r) => (
              <tr key={r.id}>
                <td className="py-2.5 font-semibold text-emerald-300">{r.location_code}</td>
                <td className="py-2.5 text-white">{r.title}</td>
                <td className="py-2.5">{r.priority}</td>
                <td className="py-2.5">{r.assigned_to}</td>
                <td className="py-2.5">{r.scheduled_date}</td>
                <td className="py-2.5">
                  <select
                    value={r.status}
                    onChange={(e) => updateStatus(r.id, e.target.value)}
                    className="bg-charcoal-950 border border-emerald-500/25 rounded-lg px-2 py-1 text-xs text-emerald-200"
                  >
                    {["Scheduled", "In Progress", "Completed"].map((s) => <option key={s}>{s}</option>)}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
