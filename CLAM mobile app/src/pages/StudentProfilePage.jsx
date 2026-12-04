import React, { useEffect, useState } from "react";
import { ArrowLeft, CalendarClock, Mail, MapPin, Phone, User } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import StatusBadge from "../components/StatusBadge";
import StatCard from "../components/StatCard";
import api, { getErrorMessage, resolveUploadUrl } from "../api/client";
import { useToast } from "../components/Toast";

export default function StudentProfilePage() {
  const { id } = useParams();
  const [student, setStudent] = useState(null);
  const [summary, setSummary] = useState(null);
  const [attendanceHistory, setAttendanceHistory] = useState([]);
  const [schedules, setSchedules] = useState([]);
  const [loading, setLoading] = useState(true);
  const { showToast } = useToast();

  useEffect(() => {
    Promise.all([
      api.get(`/students/${id}`),
      api.get(`/attendance/student/${id}/summary`),
      api.get(`/attendance?student_id=${id}`),
      api.get(`/schedules?student_id=${id}`),
    ])
      .then(([stRes, sumRes, attRes, schRes]) => {
        setStudent(stRes.data);
        setSummary(sumRes.data);
        setAttendanceHistory(attRes.data);
        setSchedules(schRes.data);
      })
      .catch((err) => showToast(getErrorMessage(err), "error"))
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <Layout title="Student Profile" subtitle="Complete student profile, time slots, and attendance history">
      <div className="mb-4">
        <Link
          to="/students"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-accent-700 hover:text-accent-800"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Students
        </Link>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : !student ? (
        <div className="p-6 bg-white rounded-2xl border border-slate-200 text-sm text-slate-500">
          Student not found.
        </div>
      ) : (
        <div className="space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
            <div className="flex items-center gap-4">
              {student.profile_photo_url ? (
                <img
                  src={resolveUploadUrl(student.profile_photo_url)}
                  alt={student.full_name}
                  className="w-16 h-16 rounded-2xl object-cover border border-slate-200"
                />
              ) : (
                <div className="w-16 h-16 rounded-2xl bg-navy-900 text-white text-xl font-bold flex items-center justify-center">
                  {student.full_name[0]}
                </div>
              )}
              <div>
                <div className="flex items-center gap-2.5">
                  <h2 className="text-xl font-bold text-navy-900">{student.full_name}</h2>
                  <StatusBadge status={student.status} />
                  <StatusBadge status={student.class_mode || "Offline"} label={student.class_mode || "Offline"} />
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  {student.student_code} • {student.instrument_name} ({student.skill_level}) • Age{" "}
                  {student.age} ({student.gender})
                </p>
                <p className="text-xs text-accent-700 font-semibold mt-1">
                  Assigned Staff: {student.assigned_staff_name || "Unassigned"} • Joined{" "}
                  {student.joining_date}
                </p>
              </div>
            </div>

            <div className="text-xs text-slate-600 space-y-1.5">
              <p className="flex items-center gap-2">
                <Phone className="w-3.5 h-3.5 text-slate-400" /> {student.phone}
              </p>
              {student.email && (
                <p className="flex items-center gap-2">
                  <Mail className="w-3.5 h-3.5 text-slate-400" /> {student.email}
                </p>
              )}
              {student.guardian_name && (
                <p className="flex items-center gap-2">
                  <User className="w-3.5 h-3.5 text-slate-400" /> Guardian: {student.guardian_name}{" "}
                  ({student.guardian_phone})
                </p>
              )}
              {student.address && (
                <p className="flex items-center gap-2">
                  <MapPin className="w-3.5 h-3.5 text-slate-400" /> {student.address}
                </p>
              )}
            </div>
          </div>

          {summary && (
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
              <StatCard title="Attendance %" value={`${summary.attendance_percentage}%`} accent="purple" />
              <StatCard title="Total Sessions" value={summary.total_classes} accent="navy" />
              <StatCard title="Present" value={summary.present} accent="emerald" />
              <StatCard title="Late" value={summary.late} accent="amber" />
              <StatCard title="Absent / Leave" value={summary.absent + summary.leave} accent="rose" />
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-6">
              <h3 className="text-base font-bold text-navy-900 mb-3 flex items-center gap-2">
                <CalendarClock className="w-4 h-4 text-accent-600" /> Assigned Time Slots
              </h3>
              {schedules.length === 0 ? (
                <p className="text-xs text-slate-400 py-6 text-center">No time slots assigned.</p>
              ) : (
                <div className="space-y-2.5 max-h-80 overflow-y-auto">
                  {schedules.map((sc) => (
                    <div
                      key={sc.id}
                      className="p-3 rounded-xl bg-slate-50 border border-slate-100 flex items-center justify-between"
                    >
                      <div>
                        <p className="text-sm font-semibold text-navy-900">
                          {sc.class_date} ({sc.start_time.slice(0, 5)} - {sc.end_time.slice(0, 5)})
                        </p>
                        <p className="text-xs text-slate-500">
                          {sc.instrument_name} • {sc.staff_name} • {sc.class_mode || "Offline"}
                        </p>
                      </div>
                      <StatusBadge status={sc.status} />
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-6">
              <h3 className="text-base font-bold text-navy-900 mb-3">Attendance History</h3>
              {attendanceHistory.length === 0 ? (
                <p className="text-xs text-slate-400 py-6 text-center">No attendance recorded yet.</p>
              ) : (
                <div className="space-y-2.5 max-h-80 overflow-y-auto">
                  {attendanceHistory.map((att) => (
                    <div
                      key={att.id}
                      className="p-3 rounded-xl bg-slate-50 border border-slate-100 flex items-center justify-between"
                    >
                      <div>
                        <p className="text-sm font-semibold text-navy-900">{att.attendance_date}</p>
                        <p className="text-xs text-slate-500">
                          {att.schedule_slot_label || "Ad-hoc"} • {att.staff_name}
                          {att.remarks ? ` • "${att.remarks}"` : ""}
                        </p>
                      </div>
                      <StatusBadge status={att.status} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
