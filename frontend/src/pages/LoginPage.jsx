import React, { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Lock, ShieldCheck, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../api/client";

export default function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  if (user) {
    return (
      <Navigate
        to={
          user.role === "MAIN_ADMIN"
            ? "/admin/dashboard"
            : user.role === "MANAGER"
            ? "/manager/dashboard"
            : "/staff/dashboard"
        }
        replace
      />
    );
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const loggedUser = await login(username.trim(), password);
      navigate(
        loggedUser.role === "MAIN_ADMIN"
          ? "/admin/dashboard"
          : loggedUser.role === "MANAGER"
          ? "/manager/dashboard"
          : "/staff/dashboard"
      );
    } catch (err) {
      setError(getErrorMessage(err, "Login failed. Please check your credentials."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-navy-950">
      {/* Left Conservatory Brand Panel */}
      <div className="lg:w-1/2 relative overflow-hidden bg-gradient-to-br from-navy-950 via-navy-900 to-navy-800 text-white p-8 sm:p-12 lg:p-16 flex flex-col justify-between">
        <div className="absolute -top-24 -left-24 w-96 h-96 rounded-full bg-accent-600/20 blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 right-0 w-80 h-80 rounded-full bg-accent-500/15 blur-3xl pointer-events-none" />

        <div className="relative z-10 flex items-center gap-3.5">
          <div className="bg-white rounded-2xl px-3.5 py-2 shadow-lg shrink-0">
            <img
              src="/clam-logo.jpg"
              alt="CLAM — Crescendo Louange Academy of Music"
              className="h-11 w-auto object-contain"
            />
          </div>
          <div>
            <span className="font-display font-bold text-xl tracking-tight">CLAM</span>
            <p className="text-xs text-accent-200">Crescendo Louange Academy of Music</p>
          </div>
        </div>

        <div className="relative z-10 my-12 lg:my-0">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-xs font-medium text-accent-200 mb-5">
            <ShieldCheck className="w-3.5 h-3.5" />
            Role-Based Conservatory Operations
          </div>
          <h1 className="font-display text-3xl sm:text-4xl lg:text-5xl font-bold leading-tight">
            Harmonize every class, student, and studio session.
          </h1>
          <p className="mt-4 text-slate-300 text-sm sm:text-base max-w-lg leading-relaxed">
            Manage instructors, conflict-free class time slots, daily attendance with audit
            history, real-time IN-TIME / OUT-TIME campus presence, and academy-wide analytics.
          </p>

          {/* Subtle musical staff visualization */}
          <div className="mt-8 grid grid-cols-3 gap-3 max-w-md">
            <div className="p-3.5 rounded-xl bg-white/5 border border-white/10">
              <p className="text-xs text-slate-400">Instruments</p>
              <p className="text-lg font-bold text-white mt-0.5">8+ Disciplines</p>
            </div>
            <div className="p-3.5 rounded-xl bg-white/5 border border-white/10">
              <p className="text-xs text-slate-400">Scheduling</p>
              <p className="text-lg font-bold text-white mt-0.5">Zero Overlap</p>
            </div>
            <div className="p-3.5 rounded-xl bg-white/5 border border-white/10">
              <p className="text-xs text-slate-400">Timezone</p>
              <p className="text-lg font-bold text-accent-200 mt-0.5">Asia/Kolkata</p>
            </div>
          </div>
        </div>

        <p className="relative z-10 text-xs text-slate-400">
          Authorized access only. Staff accounts are provisioned exclusively by the Main Admin.
        </p>
      </div>

      {/* Right Login Card */}
      <div className="lg:w-1/2 flex items-center justify-center p-6 sm:p-10 bg-[#eceef1]">
        <div className="w-full max-w-md bg-white rounded-3xl shadow-elevated border border-slate-200/80 p-8 sm:p-10">
          <div className="mb-7">
            <img
              src="/clam-logo.jpg"
              alt="CLAM — Crescendo Louange Academy of Music"
              className="h-14 w-auto object-contain mb-4"
            />
            <h2 className="text-2xl font-bold text-navy-900">Sign in to CLAM</h2>
            <p className="text-sm text-slate-500 mt-1">
              Enter your Main Admin, Manager, or Staff credentials to continue.
            </p>
          </div>

          {error && (
            <div className="mb-5 px-4 py-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Username or Email
              </label>
              <div className="relative">
                <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="Enter username or email"
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-accent-500 focus:border-accent-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter password"
                  className="w-full pl-10 pr-10 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-accent-500 focus:border-accent-500"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((s) => !s)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3 rounded-xl bg-black hover:bg-neutral-800 text-white font-semibold text-sm shadow-md transition disabled:opacity-60"
            >
              {submitting ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-slate-100 text-center">
            <p className="text-xs text-slate-400">
              Public registration is disabled for security. Contact Main Admin for staff access.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
