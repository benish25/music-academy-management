import React from "react";

export default function StatCard({ title, value, subtitle, icon: Icon, accent = "purple" }) {
  const accentMap = {
    purple: "bg-accent-50 text-accent-600 border-accent-100",
    navy: "bg-navy-900 text-white border-navy-800",
    emerald: "bg-emerald-50 text-emerald-600 border-emerald-100",
    amber: "bg-amber-50 text-amber-600 border-amber-100",
    rose: "bg-rose-50 text-rose-600 border-rose-100",
    sky: "bg-sky-50 text-sky-600 border-sky-100",
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5 flex items-start justify-between gap-4 hover:shadow-elevated transition-shadow">
      <div className="min-w-0">
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 truncate">
          {title}
        </p>
        <p className="text-2xl font-bold text-navy-900 mt-1.5">{value}</p>
        {subtitle && <p className="text-xs text-slate-500 mt-1 truncate">{subtitle}</p>}
      </div>
      {Icon && (
        <div className={`w-11 h-11 rounded-xl border flex items-center justify-center shrink-0 ${accentMap[accent] || accentMap.purple}`}>
          <Icon className="w-5 h-5" />
        </div>
      )}
    </div>
  );
}
