import React from "react";
import { Menu } from "lucide-react";
import NotificationBell from "./NotificationBell";
import { useAuth } from "../context/AuthContext";

export default function Topbar({ title, subtitle, onMenuClick }) {
  const { user } = useAuth();
  const roleLabel =
    user?.role === "MAIN_ADMIN"
      ? "CEO"
      : user?.role === "MANAGER"
      ? "ADMIN STAFF"
      : "STAFF";
  const todayFormatted = new Date().toLocaleDateString("en-IN", {
    timeZone: "Asia/Kolkata",
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
  });

  return (
    <header className="sticky top-0 z-20 bg-white/95 backdrop-blur-md border-b border-slate-200/80 px-4 sm:px-6 lg:px-8 pt-[max(0.875rem,env(safe-area-inset-top))] pb-3.5 flex items-center justify-between gap-4">
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onMenuClick}
          className="lg:hidden p-2 rounded-xl bg-black text-white hover:bg-neutral-800"
          aria-label="Open menu"
        >
          <Menu className="w-5 h-5" />
        </button>
        <div className="lg:hidden bg-white rounded-lg border border-slate-200 px-1.5 py-1 shrink-0">
          <img src="/clam-logo.jpg" alt="CLAM Logo" className="h-7 w-auto object-contain" />
        </div>
        <div className="min-w-0">
          <h1 className="text-lg sm:text-xl font-bold text-navy-900 truncate">{title}</h1>
          {subtitle && <p className="text-xs text-slate-500 truncate">{subtitle}</p>}
        </div>
      </div>

      <div className="flex items-center gap-3 shrink-0">
        <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-[#eceef1] text-xs font-medium text-slate-600">
          <span>{todayFormatted}</span>
          <span className="text-slate-300">|</span>
          <span className="text-accent-700 font-semibold">IST (Asia/Kolkata)</span>
        </div>
        <span
          className={`hidden sm:inline-flex px-2.5 py-1 rounded-full text-[11px] font-bold tracking-wide ${
            user?.role === "MAIN_ADMIN" || user?.role === "MANAGER"
              ? "bg-black text-white"
              : "bg-accent-100 text-accent-700"
          }`}
        >
          {roleLabel}
        </span>
        <NotificationBell />
      </div>
    </header>
  );
}
