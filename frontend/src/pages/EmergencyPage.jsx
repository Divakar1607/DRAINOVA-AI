import React, { useEffect, useState } from "react";
import { enterpriseApi } from "../services/enterpriseApi";
import { useToast } from "../context/ToastContext";

export default function EmergencyPage() {
  const { addToast } = useToast();
  const [incidents, setIncidents] = useState([]);

  const load = () => enterpriseApi.getIncidents().then(setIncidents);
  useEffect(() => { load(); }, []);

  const updateStatus = async (id, status) => {
    await enterpriseApi.updateIncident(id, { status });
    load();
    addToast(`Incident marked ${status}`, "success");
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Emergency Response Planner</h1>
        <p className="text-xs text-emerald-300/80">Coordinate critical drainage incidents, crew dispatch, and resolution tracking.</p>
      </div>

      <div className="space-y-4">
        {incidents.map((inc) => (
          <div key={inc.id} className="glass-card p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="text-xs font-bold text-red-400 mr-2">[{inc.severity}]</span>
                <span className="text-base font-bold text-white">{inc.title}</span>
              </div>
              <select
                value={inc.status}
                onChange={(e) => updateStatus(inc.id, e.target.value)}
                className="bg-charcoal-950 border border-emerald-500/30 rounded-xl px-3 py-1.5 text-xs text-emerald-200"
              >
                {["Open", "Assigned", "In Progress", "Resolved"].map((s) => <option key={s}>{s}</option>)}
              </select>
            </div>
            <div className="text-xs text-emerald-200/80">Assigned Crew: <span className="text-white font-medium">{inc.assigned_to}</span></div>
            <div className="p-3 rounded-xl bg-charcoal-950/60 border border-emerald-500/15 text-xs text-emerald-100">
              {inc.response_instructions}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
