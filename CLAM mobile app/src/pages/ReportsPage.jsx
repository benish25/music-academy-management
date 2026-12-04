import React, { useEffect, useState } from "react";
import { Download, FileBarChart2, FileSpreadsheet, FileText } from "lucide-react";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import EmptyState from "../components/EmptyState";
import api, { getErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../components/Toast";

const REPORT_TYPES = [
  { id: "daily_attendance", label: "Daily Attendance Report" },
  { id: "weekly_attendance", label: "Weekly Attendance Report" },
  { id: "monthly_attendance", label: "Monthly Attendance Report" },
  { id: "student_attendance_percentage", label: "Student Attendance Percentage" },
  { id: "entry_exit", label: "Student Entry / Exit Report" },
  { id: "staff_wise_students", label: "Staff-Wise Student Report" },
  { id: "instrument_wise_students", label: "Instrument-Wise Student Report" },
  { id: "late_arrivals", label: "Late Arrival Report" },
  { id: "currently_inside", label: "Currently Inside Academy Report" },
];

export default function ReportsPage() {
  const { isManager } = useAuth();
  const { showToast } = useToast();
  const [reportType, setReportType] = useState("daily_attendance");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [staffId, setStaffId] = useState("");
  const [instrumentId, setInstrumentId] = useState("");

  const [staffList, setStaffList] = useState([]);
  const [instruments, setInstruments] = useState([]);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get("/staff/directory"), api.get("/instruments")])
      .then(([sRes, iRes]) => {
        setStaffList(sRes.data);
        setInstruments(iRes.data);
      })
      .catch(() => {});
  }, []);

  const buildParams = () => {
    const p = new URLSearchParams();
    if (startDate) p.set("start_date", startDate);
    if (endDate) p.set("end_date", endDate);
    if (staffId) p.set("staff_id", staffId);
    if (instrumentId) p.set("instrument_id", instrumentId);
    return p.toString();
  };

  const fetchReport = async () => {
    setLoading(true);
    try {
      const qs = buildParams();
      const res = await api.get(`/reports/${reportType}${qs ? `?${qs}` : ""}`);
      setReport(res.data);
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReport();
  }, [reportType, startDate, endDate, staffId, instrumentId]);

  const handleExport = async (format) => {
    try {
      const qs = buildParams();
      const res = await api.get(
        `/reports/${reportType}/export?format=${format}${qs ? `&${qs}` : ""}`,
        { responseType: "blob" }
      );
      const ext = format === "excel" ? "xlsx" : format;
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement("a");
      a.href = url;
      a.download = `${reportType}.${ext}`;
      a.click();
      window.URL.revokeObjectURL(url);
      showToast(`Exported ${reportType}.${ext}`);
    } catch (err) {
      showToast(getErrorMessage(err, "Export failed"), "error");
    }
  };

  return (
    <Layout
      title={isManager ? "Admin Staff Reports & Analytics" : "Reports & Analytics"}
      subtitle={
        isManager
          ? "Admin Staff view: generate academy attendance, entry/exit, and staff performance exports"
          : "Generate academy-wide reports with date-range filters and CSV, Excel, or PDF export"
      }
    >
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5 mb-6 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div className="lg:col-span-2">
            <label className="block text-xs font-semibold text-slate-600 mb-1">Report Type</label>
            <select
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm font-semibold"
            >
              {REPORT_TYPES.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Start Date</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">End Date</label>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Staff Filter</label>
            <select
              value={staffId}
              onChange={(e) => setStaffId(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            >
              <option value="">All Staff</option>
              {staffList.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.full_name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100">
          <div className="flex items-center gap-2">
            <select
              value={instrumentId}
              onChange={(e) => setInstrumentId(e.target.value)}
              className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-medium"
            >
              <option value="">All Instruments</option>
              {instruments.map((i) => (
                <option key={i.id} value={i.id}>
                  {i.name}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => handleExport("csv")}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-xs font-semibold"
            >
              <Download className="w-3.5 h-3.5" /> CSV
            </button>
            <button
              onClick={() => handleExport("excel")}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-xs font-semibold"
            >
              <FileSpreadsheet className="w-3.5 h-3.5" /> Excel
            </button>
            <button
              onClick={() => handleExport("pdf")}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-xs font-semibold"
            >
              <FileText className="w-3.5 h-3.5" /> PDF
            </button>
          </div>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Generating report..." />
      ) : !report || report.rows.length === 0 ? (
        <EmptyState
          icon={FileBarChart2}
          title={report?.title || "No records found"}
          description="No matching records for the selected report filters."
        />
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-bold text-navy-900">{report.title}</h3>
            <div className="flex flex-wrap gap-2">
              {Object.entries(report.summary || {}).map(([k, v]) => (
                <span
                  key={k}
                  className="px-2.5 py-1 rounded-lg bg-accent-50 text-accent-800 text-xs font-semibold"
                >
                  {k.replace(/_/g, " ")}: {v}
                </span>
              ))}
            </div>
          </div>
          <div className="md:hidden divide-y divide-slate-100">
            {report.rows.map((row, idx) => (
              <div key={idx} className="p-4 space-y-1.5 text-xs">
                {report.columns.map((col) => (
                  <div key={col} className="flex justify-between gap-2">
                    <span className="font-semibold text-slate-500">{col}:</span>
                    <span className="text-navy-900 font-medium text-right">
                      {String(row[col] ?? "")}
                    </span>
                  </div>
                ))}
              </div>
            ))}
          </div>
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  {report.columns.map((col) => (
                    <th key={col} className="py-3 px-4">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {report.rows.map((row, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/70">
                    {report.columns.map((col) => (
                      <td key={col} className="py-3 px-4 text-slate-700">
                        {String(row[col] ?? "")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </Layout>
  );
}
