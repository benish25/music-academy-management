import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  Clock,
  DoorOpen,
  Edit3,
  LogIn,
  LogOut,
} from "lucide-react";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import EmptyState from "../components/EmptyState";
import Modal from "../components/Modal";
import StatusBadge from "../components/StatusBadge";
import api, { getErrorMessage } from "../api/client";
import { useToast } from "../components/Toast";

export default function EntryExitPage() {
  const { showToast } = useToast();
  const todayStr = new Date().toISOString().slice(0, 10);

  const [students, setStudents] = useState([]);
  const [selectedStudentId, setSelectedStudentId] = useState("");
  const [insideList, setInsideList] = useState([]);
  const [historyList, setHistoryList] = useState([]);
  const [filterDate, setFilterDate] = useState(todayStr);
  const [loading, setLoading] = useState(true);

  const [correctTarget, setCorrectTarget] = useState(null);
  const [correctInTime, setCorrectInTime] = useState("");
  const [correctOutTime, setCorrectOutTime] = useState("");
  const [correctReason, setCorrectReason] = useState("");

  const loadData = async () => {
    setLoading(true);
    try {
      const [stRes, inRes, histRes] = await Promise.all([
        api.get("/students?status=ACTIVE"),
        api.get("/entry-exit/currently-inside"),
        api.get(`/entry-exit?start_date=${filterDate}&end_date=${filterDate}`),
      ]);
      setStudents(stRes.data);
      if (!selectedStudentId && stRes.data.length > 0) {
        setSelectedStudentId(String(stRes.data[0].id));
      }
      setInsideList(inRes.data);
      setHistoryList(histRes.data);
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [filterDate]);

  const selectedStudent = students.find((s) => String(s.id) === String(selectedStudentId));
  const isSelectedInside = insideList.some((i) => String(i.student_id) === String(selectedStudentId));

  const handleCheckIn = async () => {
    if (!selectedStudentId) return;
    try {
      await api.post("/entry-exit/check-in", { student_id: Number(selectedStudentId) });
      showToast(`Checked IN: ${selectedStudent?.full_name}`);
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const handleCheckOut = async (studentId, studentName) => {
    try {
      const res = await api.post("/entry-exit/check-out", { student_id: Number(studentId) });
      showToast(
        `Checked OUT: ${studentName} (${res.data.duration_minutes} mins inside)`
      );
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const openCorrection = (rec) => {
    setCorrectTarget(rec);
    const toLocalInput = (iso) => {
      if (!iso) return "";
      const d = new Date(iso);
      const tzOffset = d.getTimezoneOffset() * 60000;
      return new Date(d.getTime() - tzOffset).toISOString().slice(0, 16);
    };
    setCorrectInTime(toLocalInput(rec.in_time));
    setCorrectOutTime(toLocalInput(rec.out_time));
    setCorrectReason("");
  };

  const handleCorrectionSubmit = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/entry-exit/${correctTarget.id}/correct`, {
        in_time: correctInTime ? new Date(correctInTime).toISOString() : null,
        out_time: correctOutTime ? new Date(correctOutTime).toISOString() : null,
        reason: correctReason,
      });
      showToast("Entry/Exit record corrected with audit log");
      setCorrectTarget(null);
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  return (
    <Layout
      title="Student IN-TIME & OUT-TIME Tracking"
      subtitle="Track physical academy entry and exit separately from class attendance"
    >
      {/* Quick Check-In / Check-Out Console */}
      <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5 mb-6">
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
          <div className="flex-1">
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
              Select Student for IN-TIME / OUT-TIME
            </label>
            <select
              value={selectedStudentId}
              onChange={(e) => setSelectedStudentId(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm font-medium"
            >
              <option value="">-- Choose a Student --</option>
              {students.map((st) => (
                <option key={st.id} value={st.id}>
                  {st.full_name} ({st.student_code}) — {st.instrument_name}
                </option>
              ))}
            </select>
            {selectedStudent && (
              <p className="text-xs text-slate-500 mt-2">
                Assigned Class Slot:{" "}
                <span className="font-semibold text-accent-700">
                  {selectedStudent.next_schedule
                    ? `${selectedStudent.next_schedule.class_date} (${selectedStudent.next_schedule.start_time.slice(
                        0,
                        5
                      )} - ${selectedStudent.next_schedule.end_time.slice(0, 5)})`
                    : "No upcoming slot assigned"}
                </span>{" "}
                • Status:{" "}
                <span className={isSelectedInside ? "text-emerald-700 font-bold" : "text-slate-600 font-semibold"}>
                  {isSelectedInside ? "Currently Inside Academy" : "Outside Academy"}
                </span>
              </p>
            )}
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <button
              onClick={handleCheckIn}
              disabled={!selectedStudentId || isSelectedInside}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold disabled:opacity-40 transition"
            >
              <LogIn className="w-4 h-4" /> Record IN-TIME
            </button>
            <button
              onClick={() => handleCheckOut(selectedStudentId, selectedStudent?.full_name)}
              disabled={!selectedStudentId || !isSelectedInside}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold disabled:opacity-40 transition"
            >
              <LogOut className="w-4 h-4" /> Record OUT-TIME
            </button>
          </div>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="space-y-6">
          {/* Currently Inside Academy */}
          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-base font-bold text-navy-900 flex items-center gap-2">
                  <DoorOpen className="w-4 h-4 text-emerald-600" />
                  Currently Inside Academy ({insideList.length})
                </h3>
                <p className="text-xs text-slate-500">
                  Students staying past expected class duration are highlighted in red
                </p>
              </div>
            </div>

            {insideList.length === 0 ? (
              <p className="text-xs text-slate-400 py-8 text-center">
                No students are currently checked in.
              </p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {insideList.map((rec) => (
                  <div
                    key={rec.id}
                    className={`p-4 rounded-2xl border transition ${
                      rec.is_overstay
                        ? "bg-rose-50/70 border-rose-300"
                        : "bg-slate-50 border-slate-200"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-bold text-navy-900 text-sm">{rec.student_name}</p>
                        <p className="text-xs text-slate-500">
                          {rec.student_code} • {rec.instrument_name}
                        </p>
                      </div>
                      {rec.is_overstay ? (
                        <StatusBadge status="OVERSTAY" label="OVERSTAY" />
                      ) : (
                        <StatusBadge status="CHECKED_IN" />
                      )}
                    </div>
                    <div className="mt-3 text-xs text-slate-600 space-y-1">
                      <p className="flex items-center gap-1.5">
                        <Clock className="w-3.5 h-3.5 text-slate-400" />
                        IN:{" "}
                        {new Date(rec.in_time).toLocaleTimeString("en-IN", {
                          timeZone: "Asia/Kolkata",
                          hour: "2-digit",
                          minute: "2-digit",
                        })}{" "}
                        ({rec.elapsed_minutes}m elapsed / {rec.expected_duration_minutes || 60}m expected)
                      </p>
                      <p>Slot: {rec.assigned_slot_label || "Unscheduled"}</p>
                    </div>
                    {rec.is_overstay && (
                      <p className="mt-2 text-[11px] font-semibold text-rose-700 flex items-center gap-1">
                        <AlertTriangle className="w-3.5 h-3.5" /> Stayed beyond expected class duration
                      </p>
                    )}
                    <button
                      onClick={() => handleCheckOut(rec.student_id, rec.student_name)}
                      className="mt-3 w-full py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-xs font-semibold transition"
                    >
                      Check Out Now
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Entry/Exit History */}
          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 border-b border-slate-100">
              <h3 className="text-base font-bold text-navy-900">Entry / Exit Log</h3>
              <input
                type="date"
                value={filterDate}
                onChange={(e) => setFilterDate(e.target.value)}
                className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-medium"
              />
            </div>
            {historyList.length === 0 ? (
              <EmptyState
                icon={DoorOpen}
                title="No entry/exit records for this date"
                description="Record student check-ins above or select another date."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                      <th className="py-3 px-4">Student</th>
                      <th className="py-3 px-4">IN-TIME</th>
                      <th className="py-3 px-4">OUT-TIME</th>
                      <th className="py-3 px-4">Total Time</th>
                      <th className="py-3 px-4">Status</th>
                      <th className="py-3 px-4 text-right">Correct</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 text-sm">
                    {historyList.map((r) => (
                      <tr key={r.id} className={r.is_overstay ? "bg-rose-50/40" : ""}>
                        <td className="py-3 px-4">
                          <p className="font-semibold text-navy-900">{r.student_name}</p>
                          <p className="text-xs text-slate-500">
                            {r.student_code} • {r.instrument_name}
                          </p>
                        </td>
                        <td className="py-3 px-4 text-xs">
                          {new Date(r.in_time).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata" })}
                          <p className="text-[11px] text-slate-400">By {r.recorded_in_by_name}</p>
                        </td>
                        <td className="py-3 px-4 text-xs">
                          {r.out_time ? (
                            <>
                              {new Date(r.out_time).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata" })}
                              <p className="text-[11px] text-slate-400">
                                By {r.recorded_out_by_name}
                              </p>
                            </>
                          ) : (
                            <span className="text-emerald-700 font-semibold">Inside Academy</span>
                          )}
                        </td>
                        <td className="py-3 px-4 text-xs font-semibold">
                          {r.duration_minutes !== null ? `${r.duration_minutes} mins` : `${r.elapsed_minutes}m...`}
                          {r.is_overstay && (
                            <span className="ml-1.5 text-rose-600 font-bold">(Overstay)</span>
                          )}
                        </td>
                        <td className="py-3 px-4">
                          <StatusBadge status={r.status} />
                          {r.correction_reason && (
                            <p className="text-[11px] text-amber-700 mt-1">
                              Corrected: {r.correction_reason}
                            </p>
                          )}
                        </td>
                        <td className="py-3 px-4 text-right">
                          <button
                            onClick={() => openCorrection(r)}
                            title="Authorized Correction"
                            className="p-2 rounded-lg text-slate-600 hover:bg-slate-100"
                          >
                            <Edit3 className="w-4 h-4" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Correction Modal */}
      <Modal
        isOpen={!!correctTarget}
        onClose={() => setCorrectTarget(null)}
        title={`Correct Entry/Exit — ${correctTarget?.student_name || ""}`}
        subtitle="Corrections require a reason and are recorded in the audit log"
        size="sm"
      >
        <form onSubmit={handleCorrectionSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">IN-TIME</label>
            <input
              type="datetime-local"
              value={correctInTime}
              onChange={(e) => setCorrectInTime(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">OUT-TIME</label>
            <input
              type="datetime-local"
              value={correctOutTime}
              onChange={(e) => setCorrectOutTime(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">
              Correction Reason * (min 5 chars)
            </label>
            <textarea
              required
              minLength={5}
              rows={2}
              value={correctReason}
              onChange={(e) => setCorrectReason(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setCorrectTarget(null)}
              className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-semibold text-slate-600"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold"
            >
              Save Correction
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
