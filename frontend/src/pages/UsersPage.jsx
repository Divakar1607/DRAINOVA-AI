import React, { useEffect, useState } from "react";
import { enterpriseApi } from "../services/enterpriseApi";
import { useAuth } from "../context/AuthContext";

export default function UsersPage() {
  const { user } = useAuth();
  const [users, setUsers] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    enterpriseApi.getUsers().then(setUsers).catch((e) => setError(e.message));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">User Management</h1>
        <p className="text-xs text-emerald-300/80">Role-Based Access Control (ADMIN, OPERATOR, VIEWER).</p>
      </div>

      {error ? (
        <div className="glass-card p-5 text-xs text-amber-300">
          {error} (Current role: <b>{user?.role}</b> — Admin role required to list all users).
        </div>
      ) : (
        <div className="glass-card p-5 overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="text-emerald-300/80 border-b border-emerald-500/20">
              <tr><th className="py-2">Username</th><th className="py-2">Full Name</th><th className="py-2">Email</th><th className="py-2">Role</th></tr>
            </thead>
            <tbody className="divide-y divide-emerald-500/10">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 font-semibold text-emerald-300">{u.username}</td>
                  <td className="py-2.5 text-white">{u.full_name}</td>
                  <td className="py-2.5">{u.email}</td>
                  <td className="py-2.5 font-semibold text-emerald-200">{u.role}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
