import React, { useEffect, useState } from "react";
import { CalendarClock, CheckCircle2, Clock, DoorOpen, GraduationCap } from "lucide-react";
import { Link } from "react-router-dom";
import Layout from "../components/Layout";
import StatCard from "../components/StatCard";
import StatusBadge from "../components/StatusBadge";
import LoadingSpinner from "../components/LoadingSpinner";
import api, { getErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function StaffDashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/dashboard/staff")
      .then((res) => setData(res.data))
      .catch((err) => setError(getErrorMessage(err, "Failed to load staff dashboard")))
      .finally(() => setLoading(false));
  }, []);

  return (
    <Layout
      title={`Welcome, ${user?.full_name || "Instructor"}`}
      subtitle="Your assigned students, today's teaching schedule, attendance, and IN/OUT activity"
    >
      {loading ? (
        <LoadingSpinner label="Loading your workspace..." />
      ) : error ? (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <StatCard
              title="Assigned Students"
              value={data.assigned_students_count}
              icon={GraduationCap}
              accent="purple"
            />
            <StatCard
              title="Today's Classes"
              value={data.todays_classes_count}
              icon={CalendarClock}
              accent="navy"
            />
            <StatCard
              title="Attendance Marked"
              value={data.marked_attendance_today}
              icon={CheckCircle2}
              accent="emerald"
            />
            <StatCard
              title="Pending Attendance"
              value={data.pending_attendance_today}
              icon={Clock}
              accent="amber"
            />
            <StatCard
              title="Students Inside Now"
              value={data.currently_inside_assigned}
              icon={DoorOpen}
              accent="sky"
            />
          </div>

          <div className="flex flex-wrap gap-3">
            <Link
              to="/attendance"
              className="px-4 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold transition"
            >
              Mark Today's Attendance
            </Link>
            <Link
              to="/entry-exit"
              className="px-4 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold transition"
            >
              Record Student IN / OUT Time
            </Link>
            <Link
              to="/students"
              className="px-4 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold transition"
            >
              Register / View Students
            </Link>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
              <h3 className="text-base font-bold text-navy-900 mb-3">Today's Teaching Schedule</h3>
              {data.todays_classes.length === 0 ? (
                <p className="text-xs text-slate-400 py-8 text-center">No classes scheduled today.</p>
              ) : (
                <div className="space-y-3">
                  {data.todays_classes.map((c) => (
                    <div
                      key={c.id}
                      className="p-3.5 rounded-xl bg-slate-50 border border-slate-100 flex items-center justify-between"
                    >
                      <div>
                        <p className="text-sm font-semibold text-navy-900">
                          {c.student_name} <span className="text-xs text-slate-400">({c.student_code})</span>
                        </p>
                        <p className="text-xs text-slate-500">{c.instrument_name}</p>
                      </div>
                      <div className="text-right">
                        <p className="text-xs font-bold text-accent-700">
                          {c.start_time.slice(0, 5)} - {c.end_time.slice(0, 5)}
                        </p>
                        <StatusBadge status={c.status} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
              <h3 className="text-base font-bold text-navy-900 mb-3">Assigned Students</h3>
              {data.assigned_students.length === 0 ? (
                <p className="text-xs text-slate-400 py-8 text-center">No students assigned yet.</p>
              ) : (
                <div className="space-y-3">
                  {data.assigned_students.map((s) => (
                    <Link
                      key={s.id}
                      to={`/students/${s.id}`}
                      className="p-3.5 rounded-xl bg-slate-50 hover:bg-accent-50/60 border border-slate-100 flex items-center justify-between transition"
                    >
                      <div>
                        <p className="text-sm font-semibold text-navy-900">{s.full_name}</p>
                        <p className="text-xs text-slate-500">
                          {s.student_code} • {s.instrument_name}
                        </p>
                      </div>
                      <span className="text-xs font-semibold text-accent-700">{s.skill_level}</span>
                    </Link>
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
