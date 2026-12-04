import React, { useState } from "react";
import { CheckCircle2, KeyRound, LogOut, Server, Shield, User } from "lucide-react";
import axios from "axios";
import Layout from "../components/Layout";
import api, { API_BASE_URL, getErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../components/Toast";
import { isNativeApp } from "../utils/mobile";

export default function SettingsPage() {
  const { user, logout } = useAuth();
  const { showToast } = useToast();

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [saving, setSaving] = useState(false);

  const [healthStatus, setHealthStatus] = useState(null);
  const [checkingHealth, setCheckingHealth] = useState(false);

  const handleChangePassword = async (e) => {
    e.preventDefault();
    if (newPassword !== confirmPassword) {
      showToast("New passwords do not match", "error");
      return;
    }
    setSaving(true);
    try {
      await api.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
      });
      showToast("Password updated successfully");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setSaving(false);
    }
  };

  const checkBackend = async () => {
    setCheckingHealth(true);
    try {
      const origin = API_BASE_URL.replace(/\/api\/v1\/?$/, "");
      const res = await axios.get(`${origin}/health`, { timeout: 10000 });
      setHealthStatus(`Connected (${res.data.timezone})`);
      showToast("Backend server reachable");
    } catch (err) {
      setHealthStatus("Unreachable");
      showToast(getErrorMessage(err, "Cannot reach backend server"), "error");
    } finally {
      setCheckingHealth(false);
    }
  };

  return (
    <Layout title="Profile & Settings" subtitle="Account details, password security, and app connectivity">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Profile Card */}
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5 sm:p-6 space-y-4">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-navy-900 text-white text-xl font-bold flex items-center justify-center shrink-0">
              {user?.full_name?.[0]?.toUpperCase() || "U"}
            </div>
            <div className="min-w-0">
              <h2 className="text-lg font-bold text-navy-900 truncate">{user?.full_name}</h2>
              <p className="text-xs text-slate-500 truncate">
                @{user?.username} • {user?.email}
              </p>
              <span className="inline-flex items-center gap-1 mt-1.5 px-2.5 py-0.5 rounded-full bg-black text-white text-[11px] font-bold">
                <Shield className="w-3 h-3" />{" "}
                {user?.role === "MAIN_ADMIN"
                  ? "CEO"
                  : user?.role === "MANAGER"
                  ? "ADMIN STAFF"
                  : user?.role}
              </span>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-[#eceef1] space-y-2 text-xs text-slate-700">
            <p className="flex items-center gap-2">
              <User className="w-4 h-4 text-slate-500" />
              <span>
                Code: <strong>{user?.staff_code || "CEO-ROOT"}</strong>
              </span>
            </p>
            <p className="flex items-center gap-2 break-all">
              <Server className="w-4 h-4 text-slate-500 shrink-0" />
              <span>
                API: <strong>{API_BASE_URL}</strong> ({isNativeApp() ? "Android Native" : "Web"})
              </span>
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={checkBackend}
              disabled={checkingHealth}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-xs font-semibold"
            >
              <CheckCircle2 className="w-4 h-4" />
              {checkingHealth ? "Checking..." : "Test Server Connection"}
            </button>
            <button
              type="button"
              onClick={logout}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-xs font-semibold"
            >
              <LogOut className="w-4 h-4" /> Sign Out
            </button>
          </div>
          {healthStatus && (
            <p className="text-xs font-semibold text-emerald-700">Status: {healthStatus}</p>
          )}
        </div>

        {/* Change Password */}
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5 sm:p-6">
          <h3 className="text-base font-bold text-navy-900 mb-1 flex items-center gap-2">
            <KeyRound className="w-4 h-4" /> Change Password
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Update your login password (minimum 8 characters)
          </p>

          <form onSubmit={handleChangePassword} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">
                Current Password *
              </label>
              <input
                type="password"
                required
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">
                New Password *
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">
                Confirm New Password *
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={saving}
              className="w-full sm:w-auto px-5 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold disabled:opacity-60"
            >
              {saving ? "Updating..." : "Update Password"}
            </button>
          </form>
        </div>
      </div>
    </Layout>
  );
}
