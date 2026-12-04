import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CalendarClock,
  Edit3,
  Plus,
  RefreshCw,
  XCircle,
} from "lucide-react";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import EmptyState from "../components/EmptyState";
import Modal from "../components/Modal";
import StatusBadge from "../components/StatusBadge";
import api, { getErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../components/Toast";

const WEEKDAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];

function getRangeForView(anchorDate, viewMode) {
  const d = new Date(anchorDate + "T00:00:00");
  if (viewMode === "daily") {
    return { start: anchorDate, end: anchorDate };
  }
  if (viewMode === "weekly") {
    const day = d.getDay();
    const diffToMon = (day === 0 ? -6 : 1 - day);
    const mon = new Date(d);
    mon.setDate(d.getDate() + diffToMon);
    const sun = new Date(mon);
    sun.setDate(mon.getDate() + 6);
    return {
      start: mon.toISOString().slice(0, 10),
      end: sun.toISOString().slice(0, 10),
    };
  }
  // monthly
  const first = new Date(d.getFullYear(), d.getMonth(), 1);
  const last = new Date(d.getFullYear(), d.getMonth() + 1, 0);
  return {
    start: first.toISOString().slice(0, 10),
    end: last.toISOString().slice(0, 10),
  };
}

export default function SchedulesPage() {
  const { isAdmin, isManager } = useAuth();
  const { showToast } = useToast();

  const todayStr = new Date().toISOString().slice(0, 10);
  const [viewMode, setViewMode] = useState("weekly");
  const [anchorDate, setAnchorDate] = useState(todayStr);
  const [staffFilter, setStaffFilter] = useState("");
  const [instrumentFilter, setInstrumentFilter] = useState("");
  const [modeFilter, setModeFilter] = useState("");

  const [schedules, setSchedules] = useState([]);
  const [students, setStudents] = useState([]);
  const [staffList, setStaffList] = useState([]);
  const [instruments, setInstruments] = useState([]);
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [conflictWarning, setConflictWarning] = useState("");
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    student_id: "",
    instrument_id: "",
    staff_id: "",
    class_date: todayStr,
    start_time: "16:00",
    end_time: "17:00",
    class_mode: "Offline",
    recurrence_type: "NONE",
    recurrence_days: [],
    recurrence_end_date: "",
    class_capacity: 1,
    status: "SCHEDULED",
    notes: "",
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const { start, end } = getRangeForView(anchorDate, viewMode);
      const params = new URLSearchParams({ start_date: start, end_date: end });
      if (staffFilter) params.set("staff_id", staffFilter);
      if (instrumentFilter) params.set("instrument_id", instrumentFilter);
      if (modeFilter) params.set("class_mode", modeFilter);

      const [schRes, stRes, dirRes, instRes] = await Promise.all([
        api.get(`/schedules?${params.toString()}`),
        api.get("/students?status=ACTIVE"),
        api.get("/staff/directory"),
        api.get("/instruments"),
      ]);
      setSchedules(schRes.data);
      setStudents(stRes.data);
      setStaffList(dirRes.data);
      setInstruments(instRes.data);
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [viewMode, anchorDate, staffFilter, instrumentFilter, modeFilter]);

  const openCreateModal = () => {
    setEditing(null);
    setConflictWarning("");
    const firstStudent = students[0];
    setForm({
      student_id: firstStudent?.id || "",
      instrument_id: firstStudent?.instrument_id || instruments[0]?.id || "",
      staff_id: firstStudent?.assigned_staff_id || staffList[0]?.id || "",
      class_date: anchorDate,
      start_time: "16:00",
      end_time: "17:00",
      class_mode: firstStudent?.class_mode || "Offline",
      recurrence_type: "NONE",
      recurrence_days: [],
      recurrence_end_date: "",
      class_capacity: 1,
      status: "SCHEDULED",
      notes: "",
    });
    setModalOpen(true);
  };

  const openEditModal = (sc) => {
    setEditing(sc);
    setConflictWarning("");
    setForm({
      student_id: sc.student_id,
      instrument_id: sc.instrument_id,
      staff_id: sc.staff_id,
      class_date: sc.class_date,
      start_time: sc.start_time.slice(0, 5),
      end_time: sc.end_time.slice(0, 5),
      class_mode: sc.class_mode || "Offline",
      recurrence_type: sc.recurrence_type,
      recurrence_days: sc.recurrence_days || [],
      recurrence_end_date: "",
      class_capacity: sc.class_capacity,
      status: sc.status === "SCHEDULED" ? "RESCHEDULED" : sc.status,
      notes: sc.notes || "",
    });
    setModalOpen(true);
  };

  const handleStudentSelect = (studentId) => {
    const st = students.find((s) => s.id === Number(studentId));
    setForm((prev) => ({
      ...prev,
      student_id: studentId,
      instrument_id: st?.instrument_id || prev.instrument_id,
      staff_id: st?.assigned_staff_id || prev.staff_id,
      class_mode: st?.class_mode || prev.class_mode,
    }));
  };

  const toggleWeekday = (day) => {
    setForm((prev) => ({
      ...prev,
      recurrence_days: prev.recurrence_days.includes(day)
        ? prev.recurrence_days.filter((d) => d !== day)
        : [...prev.recurrence_days, day],
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setConflictWarning("");
    setSaving(true);
    try {
      if (editing) {
        await api.put(`/schedules/${editing.id}`, {
          student_id: Number(form.student_id),
          instrument_id: Number(form.instrument_id),
          staff_id: Number(form.staff_id),
          class_date: form.class_date,
          start_time: form.start_time,
          end_time: form.end_time,
          class_mode: form.class_mode,
          class_capacity: Number(form.class_capacity),
          status: form.status,
          notes: form.notes,
        });
        showToast("Class schedule updated");
      } else {
        await api.post("/schedules", {
          student_id: Number(form.student_id),
          instrument_id: Number(form.instrument_id),
          staff_id: Number(form.staff_id),
          class_date: form.class_date,
          start_time: form.start_time,
          end_time: form.end_time,
          class_mode: form.class_mode,
          recurrence_type: form.recurrence_type,
          recurrence_days: form.recurrence_days,
          recurrence_end_date: form.recurrence_end_date || null,
          class_capacity: Number(form.class_capacity),
          notes: form.notes,
        });
        showToast("Class time slot(s) allocated");
      }
      setModalOpen(false);
      loadData();
    } catch (err) {
      const msg = getErrorMessage(err);
      if (err?.response?.status === 409) {
        setConflictWarning(msg);
      }
      showToast(msg, "error");
    } finally {
      setSaving(false);
    }
  };

  const handleCancelClass = async (sc) => {
    if (!window.confirm(`Cancel class for ${sc.student_name} on ${sc.class_date}?`)) return;
    try {
      await api.post(`/schedules/${sc.id}/cancel`);
      showToast("Class cancelled");
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const { start, end } = getRangeForView(anchorDate, viewMode);

  return (
    <Layout
      title="Class Time Slot Management"
      subtitle={
        isManager
          ? "Admin Staff view: coordinate instructor slots, Online/Offline sessions, and conflict checks"
          : isAdmin
          ? "Allocate, reschedule, and prevent overlapping instructor or student slots"
          : "View your assigned students' class schedules (read-only)"
      }
    >
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 mb-6">
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex rounded-xl bg-white border border-slate-200 p-1">
            {["daily", "weekly", "monthly"].map((mode) => (
              <button
                key={mode}
                onClick={() => setViewMode(mode)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize transition ${
                  viewMode === mode ? "bg-black text-white" : "text-slate-600 hover:bg-slate-100"
                }`}
              >
                {mode}
              </button>
            ))}
          </div>

          <input
            type="date"
            value={anchorDate}
            onChange={(e) => setAnchorDate(e.target.value)}
            className="px-3 py-2 rounded-xl bg-white border border-slate-200 text-sm"
          />

          {isAdmin && (
            <select
              value={staffFilter}
              onChange={(e) => setStaffFilter(e.target.value)}
              className="px-3 py-2 rounded-xl bg-white border border-slate-200 text-sm"
            >
              <option value="">All Staff</option>
              {staffList.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.full_name}
                </option>
              ))}
            </select>
          )}

          <select
            value={instrumentFilter}
            onChange={(e) => setInstrumentFilter(e.target.value)}
            className="px-3 py-2 rounded-xl bg-white border border-slate-200 text-sm"
          >
            <option value="">All Instruments</option>
            {instruments.map((i) => (
              <option key={i.id} value={i.id}>
                {i.name}
              </option>
            ))}
          </select>

          <select
            value={modeFilter}
            onChange={(e) => setModeFilter(e.target.value)}
            className="px-3 py-2 rounded-xl bg-white border border-slate-200 text-sm"
          >
            <option value="">All Modes</option>
            <option value="Online">Online</option>
            <option value="Offline">Offline</option>
          </select>

          <span className="text-xs text-slate-500 font-medium px-2">
            Showing {start} to {end}
          </span>
        </div>

        {isAdmin && (
          <button
            onClick={openCreateModal}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold transition shrink-0"
          >
            <Plus className="w-4 h-4" /> Allocate Time Slot
          </button>
        )}
      </div>

      {loading ? (
        <LoadingSpinner label="Loading class schedules..." />
      ) : schedules.length === 0 ? (
        <EmptyState
          icon={CalendarClock}
          title="No class schedules in this period"
          description={
            isAdmin
              ? "Allocate a new time slot for a student and staff instructor."
              : "No assigned classes are scheduled for this date range."
          }
          action={
            isAdmin && (
              <button
                onClick={openCreateModal}
                className="px-4 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold"
              >
                Allocate Time Slot
              </button>
            )
          }
        />
      ) : (
        <>
          <div className="md:hidden space-y-3">
            {schedules.map((sc) => (
              <div
                key={sc.id}
                className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-4 space-y-2.5"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-bold text-navy-900 text-sm">{sc.student_name}</p>
                    <p className="text-xs text-slate-500">
                      {sc.class_date} • {sc.start_time.slice(0, 5)} - {sc.end_time.slice(0, 5)}
                    </p>
                  </div>
                  <StatusBadge status={sc.status} />
                </div>
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="px-2 py-0.5 rounded-md bg-slate-100 font-semibold">
                    {sc.instrument_name}
                  </span>
                  <StatusBadge status={sc.class_mode || "Offline"} label={sc.class_mode || "Offline"} />
                  <span className="text-slate-500">Staff: {sc.staff_name}</span>
                </div>
                {isAdmin && (
                  <div className="flex gap-2 pt-2 border-t border-slate-100">
                    <button
                      onClick={() => openEditModal(sc)}
                      className="px-3 py-1.5 rounded-lg bg-black text-white text-xs font-semibold"
                    >
                      Reschedule
                    </button>
                    {sc.status !== "CANCELLED" && (
                      <button
                        onClick={() => handleCancelClass(sc)}
                        className="px-3 py-1.5 rounded-lg border border-rose-300 text-rose-700 text-xs font-semibold"
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>

          <div className="hidden md:block bg-white rounded-2xl border border-slate-200/80 shadow-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  <th className="py-3.5 px-4">Date & Time</th>
                  <th className="py-3.5 px-4">Student</th>
                  <th className="py-3.5 px-4">Instrument</th>
                  <th className="py-3.5 px-4">Mode</th>
                  <th className="py-3.5 px-4">Staff Instructor</th>
                  <th className="py-3.5 px-4">Capacity</th>
                  <th className="py-3.5 px-4">Status</th>
                  {isAdmin && <th className="py-3.5 px-4 text-right">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {schedules.map((sc) => (
                  <tr key={sc.id} className="hover:bg-slate-50/70">
                    <td className="py-3.5 px-4">
                      <p className="font-semibold text-navy-900">{sc.class_date}</p>
                      <p className="text-xs font-medium text-accent-700">
                        {sc.start_time.slice(0, 5)} - {sc.end_time.slice(0, 5)} ({sc.duration_minutes}m)
                      </p>
                    </td>
                    <td className="py-3.5 px-4">
                      <p className="font-semibold text-slate-900">{sc.student_name}</p>
                      <p className="text-xs text-slate-500">{sc.student_code}</p>
                    </td>
                    <td className="py-3.5 px-4 font-medium">{sc.instrument_name}</td>
                    <td className="py-3.5 px-4">
                      <StatusBadge status={sc.class_mode || "Offline"} label={sc.class_mode || "Offline"} />
                    </td>
                    <td className="py-3.5 px-4">
                      <p className="font-medium text-slate-800">{sc.staff_name}</p>
                      <p className="text-xs text-slate-400">{sc.staff_code}</p>
                    </td>
                    <td className="py-3.5 px-4 text-xs font-semibold text-slate-700">
                      {sc.booked_count} / {sc.class_capacity}
                    </td>
                    <td className="py-3.5 px-4">
                      <StatusBadge status={sc.status} />
                    </td>
                    {isAdmin && (
                      <td className="py-3.5 px-4">
                        <div className="flex items-center justify-end gap-1.5">
                          <button
                            onClick={() => openEditModal(sc)}
                            title="Reschedule / Edit"
                            className="p-2 rounded-lg text-slate-600 hover:bg-slate-100"
                          >
                            <Edit3 className="w-4 h-4" />
                          </button>
                          {sc.status !== "CANCELLED" && (
                            <button
                              onClick={() => handleCancelClass(sc)}
                              title="Cancel Class"
                              className="p-2 rounded-lg text-slate-600 hover:bg-rose-50 hover:text-rose-700"
                            >
                              <XCircle className="w-4 h-4" />
                            </button>
                          )}
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          </div>
        </>
      )}

      {/* Allocate / Edit Schedule Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? "Reschedule / Modify Class Slot" : "Allocate Class Time Slot"}
        subtitle="System automatically validates staff overlaps, student conflicts, and capacity"
      >
        {conflictWarning && (
          <div className="mb-4 p-3.5 rounded-xl bg-rose-50 border border-rose-300 flex items-start gap-2.5 text-rose-800 text-xs font-semibold">
            <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
            <span>{conflictWarning}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Student *</label>
              <select
                required
                value={form.student_id}
                onChange={(e) => handleStudentSelect(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              >
                <option value="">Select Student</option>
                {students.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.full_name} ({s.student_code})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Instrument *</label>
              <select
                required
                value={form.instrument_id}
                onChange={(e) => setForm({ ...form, instrument_id: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              >
                {instruments.map((i) => (
                  <option key={i.id} value={i.id}>
                    {i.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Assigned Staff *</label>
              <select
                required
                value={form.staff_id}
                onChange={(e) => setForm({ ...form, staff_id: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              >
                <option value="">Select Staff</option>
                {staffList.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.full_name} ({s.staff_code})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Class Date *</label>
              <input
                type="date"
                required
                value={form.class_date}
                onChange={(e) => setForm({ ...form, class_date: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Start Time *</label>
              <input
                type="time"
                required
                value={form.start_time}
                onChange={(e) => setForm({ ...form, start_time: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">End Time *</label>
              <input
                type="time"
                required
                value={form.end_time}
                onChange={(e) => setForm({ ...form, end_time: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Class Capacity *</label>
              <input
                type="number"
                min={1}
                max={30}
                required
                value={form.class_capacity}
                onChange={(e) => setForm({ ...form, class_capacity: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Class Mode *</label>
              <select
                value={form.class_mode}
                onChange={(e) => setForm({ ...form, class_mode: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm font-semibold"
              >
                <option value="Offline">Offline (In-Person)</option>
                <option value="Online">Online (Live Virtual)</option>
              </select>
            </div>

            {editing ? (
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Status</label>
                <select
                  value={form.status}
                  onChange={(e) => setForm({ ...form, status: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
                >
                  <option value="SCHEDULED">Scheduled</option>
                  <option value="RESCHEDULED">Rescheduled</option>
                  <option value="COMPLETED">Completed</option>
                  <option value="CANCELLED">Cancelled</option>
                </select>
              </div>
            ) : (
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  Recurring Schedule
                </label>
                <select
                  value={form.recurrence_type}
                  onChange={(e) => setForm({ ...form, recurrence_type: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
                >
                  <option value="NONE">One-time Session</option>
                  <option value="DAILY">Daily</option>
                  <option value="WEEKDAYS">Selected Weekdays</option>
                </select>
              </div>
            )}
          </div>

          {!editing && form.recurrence_type !== "NONE" && (
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
              {form.recurrence_type === "WEEKDAYS" && (
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1.5">
                    Select Weekdays *
                  </label>
                  <div className="flex flex-wrap gap-1.5">
                    {WEEKDAYS.map((day) => (
                      <button
                        type="button"
                        key={day}
                        onClick={() => toggleWeekday(day)}
                        className={`px-2.5 py-1 rounded-lg text-xs font-semibold border ${
                          form.recurrence_days.includes(day)
                            ? "bg-black text-white border-black"
                            : "bg-white text-slate-600 border-slate-300"
                        }`}
                      >
                        {day}
                      </button>
                    ))}
                  </div>
                </div>
              )}
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  Repeat Until (optional, defaults to 4 weeks)
                </label>
                <input
                  type="date"
                  value={form.recurrence_end_date}
                  onChange={(e) => setForm({ ...form, recurrence_end_date: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white"
                />
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Notes</label>
            <textarea
              rows={2}
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-semibold text-slate-600"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 px-5 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold disabled:opacity-60"
            >
              {saving ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" /> Validating...
                </>
              ) : editing ? (
                "Update Schedule"
              ) : (
                "Allocate Slot"
              )}
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
