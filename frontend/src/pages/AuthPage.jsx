import React, { useState } from "react";
import { ShieldCheck, Droplets, Lock, Mail, User as UserIcon } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function AuthPage() {
  const { login, register } = useAuth();
  const { addToast } = useToast();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ username: "", email: "", full_name: "", password: "", role: "OPERATOR" });
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      if (mode === "login") {
        await login(form.username, form.password);
        addToast("Signed in to DRAINOVA AI", "success");
      } else {
        await register(form);
        addToast("Account created successfully", "success");
      }
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const quickLogin = async (u, p) => {
    setBusy(true);
    try {
      await login(u, p);
      addToast(`Signed in as ${u}`, "success");
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-6 relative overflow-hidden">
      <div className="absolute -top-40 -left-40 w-96 h-96 bg-emerald-100/60 rounded-full blur-3xl" />
      <div className="absolute -bottom-40 -right-40 w-96 h-96 bg-emerald-50/80 rounded-full blur-3xl" />

      <div className="glass-card w-full max-w-md p-8 relative z-10 shadow-md">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-11 h-11 rounded-xl emerald-gradient flex items-center justify-center shadow-sm">
            <Droplets className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">DRAINOVA AI</h1>
            <p className="text-xs text-emerald-600 font-medium">Smarter Drainage. Safer Cities.</p>
          </div>
        </div>

        <div className="flex gap-2 mb-6 bg-slate-100 p-1 rounded-xl border border-slate-200">
          {["login", "register"].map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setMode(m)}
              className={`flex-1 py-2 text-sm font-medium rounded-lg transition ${
                mode === m ? "bg-white text-emerald-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {m === "login" ? "Sign In" : "Register"}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="text-xs text-emerald-200/80 block mb-1">Username</label>
            <div className="relative">
              <UserIcon className="w-4 h-4 text-emerald-400 absolute left-3 top-3" />
              <input
                required
                value={form.username}
                onChange={(e) => setForm({ ...form, username: e.target.value })}
                placeholder="e.g. admin"
                className="w-full bg-charcoal-950/80 border border-emerald-500/25 rounded-xl pl-9 pr-3 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-400"
              />
            </div>
          </div>

          {mode === "register" && (
            <>
              <div>
                <label className="text-xs text-emerald-200/80 block mb-1">Full Name</label>
                <input
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  placeholder="Dr. Aravind Kumar"
                  className="w-full bg-charcoal-950/80 border border-emerald-500/25 rounded-xl px-3 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-400"
                />
              </div>
              <div>
                <label className="text-xs text-emerald-200/80 block mb-1">Email</label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-emerald-400 absolute left-3 top-3" />
                  <input
                    type="email"
                    required
                    value={form.email}
                    onChange={(e) => setForm({ ...form, email: e.target.value })}
                    placeholder="name@smartcity.gov"
                    className="w-full bg-charcoal-950/80 border border-emerald-500/25 rounded-xl pl-9 pr-3 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-400"
                  />
                </div>
              </div>
            </>
          )}

          <div>
            <label className="text-xs text-emerald-200/80 block mb-1">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-emerald-400 absolute left-3 top-3" />
              <input
                type="password"
                required
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                placeholder="••••••••"
                className="w-full bg-charcoal-950/80 border border-emerald-500/25 rounded-xl pl-9 pr-3 py-2.5 text-sm text-white focus:outline-none focus:border-emerald-400"
              />
            </div>
          </div>

          <button
            disabled={busy}
            type="submit"
            className="w-full py-2.5 rounded-xl emerald-gradient text-white font-semibold text-sm shadow-lg shadow-emerald-900/40 hover:opacity-95 transition disabled:opacity-50"
          >
            {busy ? "Authenticating..." : mode === "login" ? "Access Command Center" : "Create Account"}
          </button>
        </form>

        <div className="mt-6 pt-5 border-t border-slate-200">
          <p className="text-xs text-slate-500 mb-2.5 flex items-center gap-1.5">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" /> Quick Demo Access
          </p>
          <div className="grid grid-cols-3 gap-2">
            {[
              ["Admin", "admin", "admin123"],
              ["Operator", "operator", "operator123"],
              ["Viewer", "viewer", "viewer123"],
            ].map(([label, u, p]) => (
              <button
                key={u}
                type="button"
                onClick={() => quickLogin(u, p)}
                className="py-1.5 px-2 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-700 font-medium hover:bg-emerald-100 transition"
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
