import React, { useEffect, useState } from "react";
import { ArrowLeft, Mail, MapPin, Phone } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import StatusBadge from "../components/StatusBadge";
import StatCard from "../components/StatCard";
import api, { getErrorMessage, resolveUploadUrl } from "../api/client";
import { useToast } from "../components/Toast";

export default function StaffProfilePage() {
  const { id } = useParams();
  const [staff, setStaff] = useState(null);
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const { showToast } = useToast();

  useEffect(() => {
    Promise.all([api.get(`/staff/${id}`), api.get(`/staff/${id}/students`)])
      .then(([sRes, stRes]) => {
        setStaff(sRes.data);
        setStudents(stRes.data);
      })
      .catch((err) => showToast(getErrorMessage(err), "error"))
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <Layout title="Staff Profile & Statistics" subtitle="Detailed instructor profile and attendance metrics">
      <div className="mb-4">
        <Link
          to="/staff-management"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-accent-700 hover:text-accent-800"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Staff Directory
        </Link>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : !staff ? (
        <div className="p-6 bg-white rounded-2xl border border-slate-200 text-sm text-slate-500">
          Staff profile not found.
        </div>
      ) : (
        <div className="space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-6">
            <div className="flex items-center gap-4">
              {staff.profile_picture_url ? (
                <img
                  src={resolveUploadUrl(staff.profile_picture_url)}
                  alt={staff.full_name}
                  className="w-16 h-16 rounded-2xl object-cover border border-slate-200"
                />
              ) : (
                <div className="w-16 h-16 rounded-2xl bg-navy-900 text-white text-xl font-bold flex items-center justify-center">
                  {staff.full_name[0]}
                </div>
              )}
              <div>
                <div className="flex items-center gap-2.5">
                  <h2 className="text-xl font-bold text-navy-900">{staff.full_name}</h2>
                  <StatusBadge status={staff.status} />
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  {staff.staff_code} • @{staff.username} • Joined {staff.joining_date}
                </p>
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {(staff.specializations || []).map((s) => (
                    <span
                      key={s}
                      className="px-2.5 py-0.5 rounded-lg bg-accent-50 text-accent-700 text-xs font-semibold"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div className="text-xs text-slate-600 space-y-1.5">
              <p className="flex items-center gap-2">
                <Mail className="w-3.5 h-3.5 text-slate-400" /> {staff.email}
              </p>
              <p className="flex items-center gap-2">
                <Phone className="w-3.5 h-3.5 text-slate-400" /> {staff.phone}
              </p>
              {staff.address && (
                <p className="flex items-center gap-2">
                  <MapPin className="w-3.5 h-3.5 text-slate-400" /> {staff.address}
                </p>
              )}
            </div>
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
            <StatCard title="Assigned Students" value={staff.assigned_student_count} accent="purple" />
            <StatCard title="Classes Marked" value={staff.attendance_stats.total_records} accent="navy" />
            <StatCard title="Present" value={staff.attendance_stats.present_count} accent="emerald" />
            <StatCard title="Late" value={staff.attendance_stats.late_count} accent="amber" />
            <StatCard
              title="Attendance Rate"
              value={`${staff.attendance_stats.attendance_percentage}%`}
              accent="purple"
            />
          </div>

          <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-6">
            <h3 className="text-base font-bold text-navy-900 mb-4">Managed Students</h3>
            {students.length === 0 ? (
              <p className="text-xs text-slate-400 py-6 text-center">No active students assigned.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                      <th className="py-2.5 px-3">Student ID</th>
                      <th className="py-2.5 px-3">Full Name</th>
                      <th className="py-2.5 px-3">Instrument</th>
                      <th className="py-2.5 px-3">Skill Level</th>
                      <th className="py-2.5 px-3">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {students.map((st) => (
                      <tr key={st.id}>
                        <td className="py-2.5 px-3 font-mono text-xs">{st.student_code}</td>
                        <td className="py-2.5 px-3 font-semibold text-navy-900">
                          <Link to={`/students/${st.id}`} className="hover:text-accent-600">
                            {st.full_name}
                          </Link>
                        </td>
                        <td className="py-2.5 px-3">{st.instrument_name}</td>
                        <td className="py-2.5 px-3">{st.skill_level}</td>
                        <td className="py-2.5 px-3">
                          <StatusBadge status={st.status} />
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
    </Layout>
  );
}
