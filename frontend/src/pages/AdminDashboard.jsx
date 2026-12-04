import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertCircle,
  CalendarClock,
  CheckCircle2,
  Clock,
  DoorOpen,
  GraduationCap,
  Users,
  XCircle,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import Layout from "../components/Layout";
import StatCard from "../components/StatCard";
import StatusBadge from "../components/StatusBadge";
import LoadingSpinner from "../components/LoadingSpinner";
import api, { getErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function AdminDashboard() {
  const { isManager } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get(isManager ? "/dashboard/manager" : "/dashboard/admin")
      .then((res) => setData(res.data))
      .catch((err) => setError(getErrorMessage(err, "Failed to load dashboard")))
      .finally(() => setLoading(false));
  }, [isManager]);

  return (
    <Layout
      title={isManager ? "Admin Staff Dashboard" : "CEO Dashboard"}
      subtitle={
        isManager
          ? "Admin Staff overview of academy operations, staff coordination, schedules, and student attendance"
          : "Live overview of academy operations, attendance, and student campus presence"
      }
    >
      {loading ? (
        <LoadingSpinner label="Loading academy analytics..." />
      ) : error ? (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      ) : (
        <div className="space-y-6">
          {/* 8 KPI Metrics */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              title="Total Active Students"
              value={data.total_students}
              subtitle="Enrolled across all instruments"
              icon={GraduationCap}
              accent="purple"
            />
            <StatCard
              title="Total Active Staff"
              value={data.total_active_staff}
              subtitle="Instructors & Admin Staff"
              icon={Users}
              accent="navy"
            />
            <StatCard
              title="Today's Scheduled Classes"
              value={data.todays_scheduled_classes}
              subtitle="Active slots today (IST)"
              icon={CalendarClock}
              accent="sky"
            />
            <StatCard
              title="Currently Inside Academy"
              value={data.currently_inside_academy}
              subtitle={`Today's entries: ${data.todays_entry_count}`}
              icon={DoorOpen}
              accent="emerald"
            />
            <StatCard
              title="Present Students Today"
              value={data.present_students_today}
              icon={CheckCircle2}
              accent="emerald"
            />
            <StatCard
              title="Absent Students Today"
              value={data.absent_students_today}
              icon={XCircle}
              accent="rose"
            />
            <StatCard
              title="Late Students Today"
              value={data.late_students_today}
              icon={Clock}
              accent="amber"
            />
            <StatCard
              title="Today's Entry Count"
              value={data.todays_entry_count}
              subtitle="Total IN-TIME check-ins today"
              icon={Activity}
              accent="purple"
            />
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
              <h3 className="text-base font-bold text-navy-900 mb-1">Weekly Attendance Breakdown</h3>
              <p className="text-xs text-slate-500 mb-4">Last 7 days (Present, Late, Absent)</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.weekly_attendance_chart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="present" name="Present" fill="#10B981" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="late" name="Late" fill="#F59E0B" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="absent" name="Absent" fill="#F43F5E" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
              <h3 className="text-base font-bold text-navy-900 mb-1">Monthly Attendance Trend</h3>
              <p className="text-xs text-slate-500 mb-4">4-week attendance rate (%)</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.monthly_attendance_chart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Line
                      type="monotone"
                      dataKey="rate"
                      name="Attendance %"
                      stroke="#7C3AED"
                      strokeWidth={3}
                      dot={{ r: 5, fill: "#7C3AED" }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Bottom Lists */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Today's Upcoming Classes */}
            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
              <h3 className="text-base font-bold text-navy-900 mb-3">Today's Upcoming Classes</h3>
              {data.todays_upcoming_classes.length === 0 ? (
                <p className="text-xs text-slate-400 py-8 text-center">No classes scheduled for today.</p>
              ) : (
                <div className="space-y-3">
                  {data.todays_upcoming_classes.map((c) => (
                    <div
                      key={c.id}
                      className="p-3 rounded-xl bg-slate-50 border border-slate-100 flex items-center justify-between gap-2"
                    >
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-navy-900 truncate">
                          {c.student_name}
                        </p>
                        <p className="text-xs text-slate-500 truncate">
                          {c.instrument_name} • {c.staff_name} • {c.class_mode}
                        </p>
                      </div>
                      <div className="text-right shrink-0">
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

            {/* Recent Student Registrations */}
            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
              <h3 className="text-base font-bold text-navy-900 mb-3">Recent Registrations</h3>
              {data.recent_registrations.length === 0 ? (
                <p className="text-xs text-slate-400 py-8 text-center">No students registered yet.</p>
              ) : (
                <div className="space-y-3">
                  {data.recent_registrations.map((s) => (
                    <div
                      key={s.id}
                      className="p-3 rounded-xl bg-slate-50 border border-slate-100 flex items-center justify-between gap-2"
                    >
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-navy-900 truncate">
                          {s.full_name}
                        </p>
                        <p className="text-xs text-slate-500 truncate">
                          {s.student_code} • {s.instrument_name} ({s.skill_level} • {s.class_mode})
                        </p>
                      </div>
                      <span className="text-[11px] font-medium text-slate-500 shrink-0">
                        {s.assigned_staff_name || "Unassigned"}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Recent Entry / Exit Activity */}
            <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-5">
              <h3 className="text-base font-bold text-navy-900 mb-3">
                Recent Check-In / Check-Out
              </h3>
              {data.recent_entry_exit_activity.length === 0 ? (
                <p className="text-xs text-slate-400 py-8 text-center">No campus entries recorded yet.</p>
              ) : (
                <div className="space-y-3">
                  {data.recent_entry_exit_activity.map((r) => (
                    <div
                      key={r.id}
                      className="p-3 rounded-xl bg-slate-50 border border-slate-100 flex items-center justify-between gap-2"
                    >
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-navy-900 truncate flex items-center gap-1.5">
                          {r.student_name}
                          {r.is_overstay && <AlertCircle className="w-3.5 h-3.5 text-rose-600" />}
                        </p>
                        <p className="text-xs text-slate-500">
                          IN: {new Date(r.in_time).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit" })}
                          {r.out_time &&
                            ` • OUT: ${new Date(r.out_time).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit" })}`}
                        </p>
                      </div>
                      <StatusBadge status={r.status} />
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
