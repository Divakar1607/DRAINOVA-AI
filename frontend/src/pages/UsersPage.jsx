import React, { useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import { enterpriseApi } from "../services/enterpriseApi";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function UsersPage() {
  const { user } = useAuth();
  const { addToast } = useToast();
  const [users, setUsers] = useState([]);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [form, setForm] = useState({ username: "", email: "", full_name: "", password: "", role: "OPERATOR" });

  const load = () => enterpriseApi.getUsers().then(setUsers).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await enterpriseApi.createUser(form);
      setForm({ username: "", email: "", full_name: "", password: "", role: "OPERATOR" });
      load();
      addToast("User created", "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const handleRoleChange = async (u, role) => {
    if (!window.confirm(`Change role for ${u.username} to ${role}?`)) return;
    try {
      await enterpriseApi.updateUser(u.id, { role });
      load();
      addToast(`Updated ${u.username} role to ${role}`, "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const toggleActive = async (u) => {
    const action = u.is_active ? "deactivate" : "activate";
    if (!window.confirm(`Are you sure you want to ${action} ${u.username}?`)) return;
    try {
      await enterpriseApi.updateUser(u.id, { is_active: !u.is_active });
      load();
      addToast(`User ${action}d`, "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const filtered = users.filter((u) =>
    `${u.username} ${u.full_name} ${u.email} ${u.role}`.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">User Management</h1>
          <p className="text-xs text-emerald-700">Role-Based Access Control (ADMIN, OPERATOR, VIEWER).</p>
        </div>
        {!error && (
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search users..."
            className="bg-white border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-900"
          />
        )}
      </div>

      {error ? (
        <div className="glass-card p-5 text-xs text-amber-700">
          {error} (Current role: <b>{user?.role}</b> — Admin role required to manage users).
        </div>
      ) : (
        <>
          <form onSubmit={handleCreate} className="glass-card p-5 grid grid-cols-1 md:grid-cols-6 gap-3 items-end">
            <input required value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} placeholder="Username" className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs" />
            <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Full Name" className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs" />
            <input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="Email" className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs" />
            <input required type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Password (6+)" className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs" />
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
              {["ADMIN", "OPERATOR", "VIEWER"].map((r) => <option key={r}>{r}</option>)}
            </select>
            <button type="submit" className="py-2 px-4 rounded-xl emerald-gradient text-white font-semibold text-xs flex items-center justify-center gap-1.5">
              <UserPlus className="w-3.5 h-3.5" /> Add User
            </button>
          </form>

          <div className="glass-card p-5 overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="text-slate-500 border-b border-slate-200">
                <tr><th className="py-2">Username</th><th className="py-2">Full Name</th><th className="py-2">Email</th><th className="py-2">Role</th><th className="py-2">Status</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2.5 font-semibold text-emerald-700">{u.username}</td>
                    <td className="py-2.5 text-slate-900">{u.full_name}</td>
                    <td className="py-2.5 text-slate-600">{u.email}</td>
                    <td className="py-2.5">
                      <select
                        value={u.role}
                        onChange={(e) => handleRoleChange(u, e.target.value)}
                        className="bg-slate-50 border border-slate-200 rounded-lg px-2 py-1 text-xs"
                      >
                        {["ADMIN", "OPERATOR", "VIEWER"].map((r) => <option key={r}>{r}</option>)}
                      </select>
                    </td>
                    <td className="py-2.5">
                      <button
                        onClick={() => toggleActive(u)}
                        className={`px-2.5 py-1 rounded-full text-[11px] font-semibold ${
                          u.is_active ? "bg-emerald-50 text-emerald-700 border border-emerald-200" : "bg-red-50 text-red-700 border border-red-200"
                        }`}
                      >
                        {u.is_active ? "Active" : "Inactive"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
