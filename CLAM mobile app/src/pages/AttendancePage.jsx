import React, { useEffect, useState } from "react";
import { CheckSquare, ClipboardCheck, Edit3, History } from "lucide-react";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import EmptyState from "../components/EmptyState";
import Modal from "../components/Modal";
import StatusBadge from "../components/StatusBadge";
import api, { getErrorMessage } from "../api/client";
import { useToast } from "../components/Toast";

const STATUSES = ["PRESENT", "ABSENT", "LATE", "LEAVE"];

export default function AttendancePage() {
  const { showToast } = useToast();
  const todayStr = new Date().toISOString().slice(0, 10);

  const [tab, setTab] = useState("daily");
  const [targetDate, setTargetDate] = useState(todayStr);
  const [sheet, setSheet] = useState([]);
  const [history, setHistory] = useState([]);
  const [drafts, setDrafts] = useState({});
  const [loading, setLoading] = useState(true);
  const [submittingBulk, setSubmittingBulk] = useState(false);

  const [editTarget, setEditTarget] = useState(null);
  const [editStatus, setEditStatus] = useState("PRESENT");
  const [editRemarks, setEditRemarks] = useState("");
  const [editReason, setEditReason] = useState("");

  const [auditItems, setAuditItems] = useState([]);
  const [auditModalOpen, setAuditModalOpen] = useState(false);

  const loadDaily = async () => {
    setLoading(true);
    try {
      const [sheetRes, histRes] = await Promise.all([
        api.get(`/attendance/daily-sheet?target_date=${targetDate}`),
        api.get(`/attendance?attendance_date=${targetDate}`),
      ]);
      setSheet(sheetRes.data);
      setHistory(histRes.data);
      const nextDrafts = {};
      for (const row of sheetRes.data) {
        if (!row.attendance_id) {
          const key = `${row.student_id}-${row.class_schedule_id || "none"}`;
          nextDrafts[key] = { status: "PRESENT", remarks: "" };
        }
      }
      setDrafts(nextDrafts);
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDaily();
  }, [targetDate]);

  const markSingle = async (row, statusValue) => {
    const key = `${row.student_id}-${row.class_schedule_id || "none"}`;
    const remarks = drafts[key]?.remarks || "";
    try {
      await api.post("/attendance", {
        student_id: row.student_id,
        class_schedule_id: row.class_schedule_id,
        attendance_date: targetDate,
        status: statusValue,
        remarks,
      });
      showToast(`Marked ${row.student_name} as ${statusValue}`);
      loadDaily();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const handleBulkSubmit = async () => {
    const unmarked = sheet.filter((r) => !r.attendance_id);
    if (unmarked.length === 0) {
      showToast("All students for this date are already marked", "warning");
      return;
    }
    setSubmittingBulk(true);
    try {
      const records = unmarked.map((r) => {
        const key = `${r.student_id}-${r.class_schedule_id || "none"}`;
        return {
          student_id: r.student_id,
          class_schedule_id: r.class_schedule_id,
          status: drafts[key]?.status || "PRESENT",
          remarks: drafts[key]?.remarks || "",
        };
      });
      await api.post("/attendance/bulk", { attendance_date: targetDate, records });
      showToast(`Bulk attendance marked for ${records.length} student(s)`);
      loadDaily();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setSubmittingBulk(false);
    }
  };

  const handleUpdateSubmit = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/attendance/${editTarget.id}`, {
        status: editStatus,
        remarks: editRemarks,
        reason: editReason,
      });
      showToast("Attendance updated with audit log");
      setEditTarget(null);
      loadDaily();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const openAudit = async (attendanceId) => {
    try {
      const res = await api.get(`/attendance/${attendanceId}/audit`);
      setAuditItems(res.data);
      setAuditModalOpen(true);
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const unmarkedCount = sheet.filter((r) => !r.attendance_id).length;

  return (
    <Layout
      title="Attendance Management"
      subtitle="Mark class attendance individually or in bulk with full edit audit history"
    >
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex rounded-xl bg-white border border-slate-200 p-1">
            <button
              onClick={() => setTab("daily")}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold ${
                tab === "daily" ? "bg-black text-white" : "text-slate-600"
              }`}
            >
              Daily Marking Sheet
            </button>
            <button
              onClick={() => setTab("records")}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold ${
                tab === "records" ? "bg-black text-white" : "text-slate-600"
              }`}
            >
              Marked Records ({history.length})
            </button>
          </div>
          <input
            type="date"
            value={targetDate}
            onChange={(e) => setTargetDate(e.target.value)}
            className="px-3 py-2 rounded-xl bg-white border border-slate-200 text-sm"
          />
        </div>

        {tab === "daily" && unmarkedCount > 0 && (
          <button
            onClick={handleBulkSubmit}
            disabled={submittingBulk}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold disabled:opacity-60"
          >
            <CheckSquare className="w-4 h-4" />
            {submittingBulk ? "Saving..." : `Mark All Unmarked (${unmarkedCount})`}
          </button>
        )}
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : tab === "daily" ? (
        sheet.length === 0 ? (
          <EmptyState
            icon={ClipboardCheck}
            title="No students or classes for this date"
            description="Assign students or allocate schedules for this date to mark attendance."
          />
        ) : (
          <>
            <div className="md:hidden space-y-3">
              {sheet.map((row) => {
                const key = `${row.student_id}-${row.class_schedule_id || "none"}`;
                const draft = drafts[key] || { status: "PRESENT", remarks: "" };
                const isMarked = !!row.attendance_id;
                return (
                  <div
                    key={key}
                    className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-4 space-y-3"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-bold text-navy-900 text-sm">{row.student_name}</p>
                        <p className="text-xs text-slate-500">
                          {row.slot_label} • {row.staff_name}
                        </p>
                      </div>
                      {isMarked && <StatusBadge status={row.status} />}
                    </div>
                    {!isMarked && (
                      <div className="space-y-2">
                        <select
                          value={draft.status}
                          onChange={(e) =>
                            setDrafts((prev) => ({
                              ...prev,
                              [key]: { ...draft, status: e.target.value },
                            }))
                          }
                          className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs font-semibold"
                        >
                          {STATUSES.map((s) => (
                            <option key={s} value={s}>
                              {s}
                            </option>
                          ))}
                        </select>
                        <input
                          type="text"
                          placeholder="Optional note..."
                          value={draft.remarks}
                          onChange={(e) =>
                            setDrafts((prev) => ({
                              ...prev,
                              [key]: { ...draft, remarks: e.target.value },
                            }))
                          }
                          className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs"
                        />
                        <button
                          onClick={() => markSingle(row, draft.status)}
                          className="w-full py-2.5 rounded-xl bg-black text-white text-xs font-semibold"
                        >
                          Save Attendance
                        </button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            <div className="hidden md:block bg-white rounded-2xl border border-slate-200/80 shadow-card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    <th className="py-3.5 px-4">Student</th>
                    <th className="py-3.5 px-4">Class Slot & Staff</th>
                    <th className="py-3.5 px-4">Status</th>
                    <th className="py-3.5 px-4">Remarks</th>
                    <th className="py-3.5 px-4 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-sm">
                  {sheet.map((row) => {
                    const key = `${row.student_id}-${row.class_schedule_id || "none"}`;
                    const draft = drafts[key] || { status: "PRESENT", remarks: "" };
                    const isMarked = !!row.attendance_id;
                    return (
                      <tr key={key} className="hover:bg-slate-50/70">
                        <td className="py-3.5 px-4">
                          <p className="font-semibold text-navy-900">{row.student_name}</p>
                          <p className="text-xs text-slate-500">
                            {row.student_code} • {row.instrument_name}
                          </p>
                        </td>
                        <td className="py-3.5 px-4">
                          <p className="text-xs font-bold text-accent-700">{row.slot_label}</p>
                          <p className="text-xs text-slate-500">{row.staff_name}</p>
                        </td>
                        <td className="py-3.5 px-4">
                          {isMarked ? (
                            <StatusBadge status={row.status} />
                          ) : (
                            <select
                              value={draft.status}
                              onChange={(e) =>
                                setDrafts((prev) => ({
                                  ...prev,
                                  [key]: { ...draft, status: e.target.value },
                                }))
                              }
                              className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold"
                            >
                              {STATUSES.map((s) => (
                                <option key={s} value={s}>
                                  {s}
                                </option>
                              ))}
                            </select>
                          )}
                        </td>
                        <td className="py-3.5 px-4">
                          {isMarked ? (
                            <span className="text-xs text-slate-600">{row.remarks || "—"}</span>
                          ) : (
                            <input
                              type="text"
                              placeholder="Optional note..."
                              value={draft.remarks}
                              onChange={(e) =>
                                setDrafts((prev) => ({
                                  ...prev,
                                  [key]: { ...draft, remarks: e.target.value },
                                }))
                              }
                              className="px-2.5 py-1.5 rounded-lg border border-slate-200 text-xs w-44"
                            />
                          )}
                        </td>
                        <td className="py-3.5 px-4 text-right">
                          {isMarked ? (
                            <span className="text-xs font-semibold text-emerald-700">Recorded</span>
                          ) : (
                            <button
                              onClick={() => markSingle(row, draft.status)}
                              className="px-3 py-1.5 rounded-lg bg-black hover:bg-neutral-800 text-white text-xs font-semibold"
                            >
                              Save
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            </div>
          </>
        )
      ) : history.length === 0 ? (
        <EmptyState
          icon={ClipboardCheck}
          title="No attendance records for this date"
          description="Switch to the Daily Marking Sheet tab to mark attendance."
        />
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  <th className="py-3.5 px-4">Student</th>
                  <th className="py-3.5 px-4">Slot & Staff</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4">Marked By</th>
                  <th className="py-3.5 px-4 text-right">Audit / Edit</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {history.map((att) => (
                  <tr key={att.id}>
                    <td className="py-3.5 px-4">
                      <p className="font-semibold text-navy-900">{att.student_name}</p>
                      <p className="text-xs text-slate-500">
                        {att.student_code} • {att.instrument_name}
                      </p>
                    </td>
                    <td className="py-3.5 px-4">
                      <p className="text-xs font-semibold text-accent-700">
                        {att.schedule_slot_label || "Ad-hoc"}
                      </p>
                      <p className="text-xs text-slate-500">{att.staff_name}</p>
                    </td>
                    <td className="py-3.5 px-4">
                      <StatusBadge status={att.status} />
                      {att.remarks && <p className="text-xs text-slate-500 mt-1">{att.remarks}</p>}
                    </td>
                    <td className="py-3.5 px-4 text-xs text-slate-600">{att.marked_by_name}</td>
                    <td className="py-3.5 px-4 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => {
                            setEditTarget(att);
                            setEditStatus(att.status);
                            setEditRemarks(att.remarks || "");
                            setEditReason("");
                          }}
                          title="Edit Attendance"
                          className="p-2 rounded-lg text-slate-600 hover:bg-slate-100"
                        >
                          <Edit3 className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => openAudit(att.id)}
                          title="View Audit History"
                          className="p-2 rounded-lg text-slate-600 hover:bg-accent-50 hover:text-accent-700"
                        >
                          <History className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Edit Attendance Modal */}
      <Modal
        isOpen={!!editTarget}
        onClose={() => setEditTarget(null)}
        title={`Edit Attendance — ${editTarget?.student_name || ""}`}
        subtitle="All edits require a reason and are permanently recorded in the audit log"
        size="sm"
      >
        <form onSubmit={handleUpdateSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Status</label>
            <select
              value={editStatus}
              onChange={(e) => setEditStatus(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            >
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Remarks</label>
            <input
              value={editRemarks}
              onChange={(e) => setEditRemarks(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">
              Reason for Change *
            </label>
            <textarea
              required
              minLength={3}
              rows={2}
              value={editReason}
              onChange={(e) => setEditReason(e.target.value)}
              placeholder="Explain why this attendance record is being modified..."
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setEditTarget(null)}
              className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-semibold text-slate-600"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold"
            >
              Save Update
            </button>
          </div>
        </form>
      </Modal>

      {/* Audit Modal */}
      <Modal
        isOpen={auditModalOpen}
        onClose={() => setAuditModalOpen(false)}
        title="Attendance Audit History"
        size="md"
      >
        <div className="space-y-3">
          {auditItems.map((item) => (
            <div key={item.id} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs">
              <div className="flex items-center justify-between font-bold text-navy-900">
                <span>{item.action}</span>
                <span className="text-slate-400">
                  {new Date(item.created_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })}
                </span>
              </div>
              <p className="text-slate-600 mt-1">Actor: {item.actor_name}</p>
              {item.reason && <p className="text-accent-700 mt-1">Reason: {item.reason}</p>}
              {item.old_values && (
                <p className="text-slate-500 mt-1">
                  Before: {JSON.stringify(item.old_values)} → After: {JSON.stringify(item.new_values)}
                </p>
              )}
            </div>
          ))}
        </div>
      </Modal>
    </Layout>
  );
}
