import React from "react";

const STYLES = {
  ACTIVE: "bg-emerald-50 text-emerald-700 border-emerald-200",
  INACTIVE: "bg-slate-100 text-slate-600 border-slate-200",
  PRESENT: "bg-emerald-50 text-emerald-700 border-emerald-200",
  ABSENT: "bg-rose-50 text-rose-700 border-rose-200",
  LATE: "bg-amber-50 text-amber-700 border-amber-200",
  LEAVE: "bg-indigo-50 text-indigo-700 border-indigo-200",
  SCHEDULED: "bg-accent-50 text-accent-700 border-accent-200",
  RESCHEDULED: "bg-amber-50 text-amber-700 border-amber-200",
  COMPLETED: "bg-emerald-50 text-emerald-700 border-emerald-200",
  CANCELLED: "bg-rose-50 text-rose-700 border-rose-200",
  CHECKED_IN: "bg-emerald-50 text-emerald-700 border-emerald-200",
  CHECKED_OUT: "bg-slate-100 text-slate-700 border-slate-200",
  OVERSTAY: "bg-rose-100 text-rose-800 border-rose-300",
  Online: "bg-sky-50 text-sky-700 border-sky-200",
  Offline: "bg-slate-100 text-slate-700 border-slate-300",
};

export default function StatusBadge({ status, label }) {
  const cls = STYLES[status] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}
    >
      {label || status?.replace(/_/g, " ")}
    </span>
  );
}
