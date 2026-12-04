import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Camera,
  Download,
  Edit3,
  Eye,
  GraduationCap,
  Plus,
  Power,
  Search,
  Trash2,
  Upload,
  UserCheck,
} from "lucide-react";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import EmptyState from "../components/EmptyState";
import Modal from "../components/Modal";
import StatusBadge from "../components/StatusBadge";
import api, { getErrorMessage, resolveUploadUrl } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../components/Toast";
import { capturePhotoFile, isNativeApp } from "../utils/mobile";

const INITIAL_STUDENT_FORM = {
  full_name: "",
  date_of_birth: "",
  gender: "Male",
  phone: "",
  guardian_name: "",
  guardian_phone: "",
  email: "",
  address: "",
  profile_photo_url: "",
  instrument_id: "",
  skill_level: "Beginner",
  class_mode: "Offline",
  joining_date: new Date().toISOString().slice(0, 10),
  status: "ACTIVE",
  assigned_staff_id: "",
};

export default function StudentsPage() {
  const { isAdmin, isManager } = useAuth();
  const { showToast } = useToast();

  const [students, setStudents] = useState([]);
  const [instruments, setInstruments] = useState([]);
  const [staffDirectory, setStaffDirectory] = useState([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [instrumentFilter, setInstrumentFilter] = useState("");
  const [staffFilter, setStaffFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [modeFilter, setModeFilter] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingStudent, setEditingStudent] = useState(null);
  const [form, setForm] = useState(INITIAL_STUDENT_FORM);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);

  const [assignModalStudent, setAssignModalStudent] = useState(null);
  const [assignStaffId, setAssignStaffId] = useState("");

  const loadData = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (instrumentFilter) params.set("instrument_id", instrumentFilter);
      if (staffFilter) params.set("staff_id", staffFilter);
      if (statusFilter) params.set("status", statusFilter);
      if (modeFilter) params.set("class_mode", modeFilter);

      const [stRes, instRes, dirRes] = await Promise.all([
        api.get(`/students?${params.toString()}`),
        api.get("/instruments"),
        api.get("/staff/directory"),
      ]);
      setStudents(stRes.data);
      setInstruments(instRes.data);
      setStaffDirectory(dirRes.data);
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [instrumentFilter, staffFilter, statusFilter, modeFilter]);

  const handleSearch = (e) => {
    e.preventDefault();
    loadData();
  };

  const openCreateModal = () => {
    setEditingStudent(null);
    setForm({
      ...INITIAL_STUDENT_FORM,
      instrument_id: instruments[0]?.id || "",
      joining_date: new Date().toISOString().slice(0, 10),
    });
    setModalOpen(true);
  };

  const openEditModal = (st) => {
    setEditingStudent(st);
    setForm({
      full_name: st.full_name,
      date_of_birth: st.date_of_birth,
      gender: st.gender,
      phone: st.phone,
      guardian_name: st.guardian_name || "",
      guardian_phone: st.guardian_phone || "",
      email: st.email || "",
      address: st.address || "",
      profile_photo_url: st.profile_photo_url || "",
      instrument_id: st.instrument_id,
      skill_level: st.skill_level,
      class_mode: st.class_mode || "Offline",
      joining_date: st.joining_date,
      status: st.status,
      assigned_staff_id: st.assigned_staff_id || "",
    });
    setModalOpen(true);
  };

  const uploadPhotoFile = async (file) => {
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await api.post("/uploads/photo", fd);
      setForm((prev) => ({ ...prev, profile_photo_url: res.data.url }));
      showToast("Student photo uploaded");
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setUploading(false);
    }
  };

  const handlePhotoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    await uploadPhotoFile(file);
  };

  const handleCameraCapture = async () => {
    try {
      const file = await capturePhotoFile();
      await uploadPhotoFile(file);
    } catch (err) {
      if (!String(err?.message || "").toLowerCase().includes("cancel")) {
        showToast(getErrorMessage(err, "Camera capture failed"), "error");
      }
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        full_name: form.full_name,
        date_of_birth: form.date_of_birth,
        gender: form.gender,
        phone: form.phone,
        guardian_name: form.guardian_name,
        guardian_phone: form.guardian_phone,
        email: form.email || null,
        address: form.address,
        profile_photo_url: form.profile_photo_url || null,
        instrument_id: Number(form.instrument_id),
        skill_level: form.skill_level,
        class_mode: form.class_mode,
        joining_date: form.joining_date,
        status: form.status,
      };
      if (!editingStudent && isAdmin && form.assigned_staff_id) {
        payload.assigned_staff_id = Number(form.assigned_staff_id);
      }

      if (editingStudent) {
        await api.put(`/students/${editingStudent.id}`, payload);
        showToast("Student updated successfully");
      } else {
        await api.post("/students", payload);
        showToast("Student registered successfully");
      }
      setModalOpen(false);
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setSaving(false);
    }
  };

  const handleAssignStaff = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/students/${assignModalStudent.id}/assign-staff`, {
        staff_id: Number(assignStaffId),
      });
      showToast("Student assigned to staff");
      setAssignModalStudent(null);
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const toggleStudentStatus = async (st) => {
    const next = st.status === "ACTIVE" ? "INACTIVE" : "ACTIVE";
    try {
      await api.patch(`/students/${st.id}/status`, { status: next });
      showToast(`${st.full_name} marked ${next}`);
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const handleDeleteStudent = async (st) => {
    if (!window.confirm(`Permanently delete inactive student "${st.full_name}" (${st.student_code})?`)) {
      return;
    }
    try {
      await api.delete(`/students/${st.id}`);
      showToast("Student deleted");
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const handleExport = async () => {
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (instrumentFilter) params.set("instrument_id", instrumentFilter);
      if (staffFilter) params.set("staff_id", staffFilter);
      if (statusFilter) params.set("status", statusFilter);
      if (modeFilter) params.set("class_mode", modeFilter);

      const res = await api.get(`/students/export?${params.toString()}`, {
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement("a");
      a.href = url;
      a.download = "students_export.csv";
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  return (
    <Layout
      title="Student Management"
      subtitle={
        isManager
          ? "Admin Staff view: oversee all enrolled students, Online/Offline modes, and staff assignments"
          : isAdmin
          ? "Manage all enrolled students, Online/Offline modes, staff assignments, and profiles"
          : "View and register students assigned to your studio"
      }
    >
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 mb-6">
        <form onSubmit={handleSearch} className="flex flex-wrap items-center gap-2.5 flex-1">
          <div className="relative flex-1 min-w-[200px] max-w-xs">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, ID, phone..."
              className="w-full pl-10 pr-4 py-2 rounded-xl bg-white border border-slate-200 text-sm"
            />
          </div>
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
          {isAdmin && (
            <select
              value={staffFilter}
              onChange={(e) => setStaffFilter(e.target.value)}
              className="px-3 py-2 rounded-xl bg-white border border-slate-200 text-sm"
            >
              <option value="">All Staff</option>
              {staffDirectory.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.full_name}
                </option>
              ))}
            </select>
          )}
          <select
            value={modeFilter}
            onChange={(e) => setModeFilter(e.target.value)}
            className="px-3 py-2 rounded-xl bg-white border border-slate-200 text-sm"
          >
            <option value="">All Modes</option>
            <option value="Online">Online</option>
            <option value="Offline">Offline</option>
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 rounded-xl bg-white border border-slate-200 text-sm"
          >
            <option value="">All Status</option>
            <option value="ACTIVE">Active</option>
            <option value="INACTIVE">Inactive</option>
          </select>
          <button
            type="submit"
            className="px-3.5 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold"
          >
            Filter
          </button>
        </form>

        <div className="flex items-center gap-2.5 shrink-0">
          <button
            onClick={handleExport}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold"
          >
            <Download className="w-4 h-4" /> Export CSV
          </button>
          <button
            onClick={openCreateModal}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold transition"
          >
            <Plus className="w-4 h-4" /> Register Student
          </button>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading students..." />
      ) : students.length === 0 ? (
        <EmptyState
          icon={GraduationCap}
          title="No students found"
          description="Register a new student or adjust your search and filter criteria."
          action={
            <button
              onClick={openCreateModal}
              className="px-4 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold"
            >
              Register Student
            </button>
          }
        />
      ) : (
        <>
          {/* Mobile Card List */}
          <div className="md:hidden space-y-3">
            {students.map((st) => (
              <div
                key={st.id}
                className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-4 space-y-3"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    {st.profile_photo_url ? (
                      <img
                        src={resolveUploadUrl(st.profile_photo_url)}
                        alt={st.full_name}
                        className="w-11 h-11 rounded-xl object-cover border border-slate-200 shrink-0"
                      />
                    ) : (
                      <div className="w-11 h-11 rounded-xl bg-navy-900 text-white font-bold flex items-center justify-center shrink-0">
                        {st.full_name[0]}
                      </div>
                    )}
                    <div className="min-w-0">
                      <Link
                        to={`/students/${st.id}`}
                        className="font-bold text-navy-900 text-sm block truncate"
                      >
                        {st.full_name}
                      </Link>
                      <p className="text-xs text-slate-500">
                        {st.student_code} • {st.phone}
                      </p>
                    </div>
                  </div>
                  <StatusBadge status={st.status} />
                </div>

                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="px-2.5 py-1 rounded-lg bg-slate-100 font-semibold text-slate-700">
                    {st.instrument_name} • {st.skill_level}
                  </span>
                  <StatusBadge status={st.class_mode || "Offline"} label={st.class_mode || "Offline"} />
                </div>

                <div className="text-xs text-slate-600 flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100">
                  <span>Staff: {st.assigned_staff_name || "Unassigned"}</span>
                  <div className="flex flex-wrap items-center justify-end gap-1.5">
                    <Link
                      to={`/students/${st.id}`}
                      className="px-2.5 py-1.5 rounded-lg bg-black text-white text-xs font-semibold"
                    >
                      View
                    </Link>
                    <button
                      onClick={() => openEditModal(st)}
                      className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold text-slate-700"
                    >
                      Edit
                    </button>
                    {isAdmin && (
                      <button
                        onClick={() => {
                          setAssignModalStudent(st);
                          setAssignStaffId(st.assigned_staff_id || staffDirectory[0]?.id || "");
                        }}
                        className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold text-slate-700"
                      >
                        Assign
                      </button>
                    )}
                    <button
                      onClick={() => toggleStudentStatus(st)}
                      className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold text-slate-700"
                    >
                      {st.status === "ACTIVE" ? "Inactivate" : "Activate"}
                    </button>
                    {st.status === "INACTIVE" && (
                      <button
                        onClick={() => handleDeleteStudent(st)}
                        className="px-2.5 py-1.5 rounded-lg border border-rose-200 text-rose-700 text-xs font-semibold"
                      >
                        Delete
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Desktop Table */}
          <div className="hidden md:block bg-white rounded-2xl border border-slate-200/80 shadow-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  <th className="py-3.5 px-4">Student</th>
                  <th className="py-3.5 px-4">Instrument & Level</th>
                  <th className="py-3.5 px-4">Class Mode</th>
                  <th className="py-3.5 px-4">Assigned Staff</th>
                  <th className="py-3.5 px-4">Next Time Slot</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {students.map((st) => (
                  <tr key={st.id} className="hover:bg-slate-50/70">
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-3">
                        {st.profile_photo_url ? (
                          <img
                            src={resolveUploadUrl(st.profile_photo_url)}
                            alt={st.full_name}
                            className="w-10 h-10 rounded-xl object-cover border border-slate-200"
                          />
                        ) : (
                          <div className="w-10 h-10 rounded-xl bg-navy-900 text-white font-bold flex items-center justify-center">
                            {st.full_name[0]}
                          </div>
                        )}
                        <div>
                          <Link
                            to={`/students/${st.id}`}
                            className="font-semibold text-navy-900 hover:text-accent-600"
                          >
                            {st.full_name}
                          </Link>
                          <p className="text-xs text-slate-500">
                            {st.student_code} • {st.phone}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="font-medium text-slate-800">{st.instrument_name}</span>
                      <p className="text-xs text-slate-500">{st.skill_level}</p>
                    </td>
                    <td className="py-3.5 px-4">
                      <StatusBadge status={st.class_mode || "Offline"} label={st.class_mode || "Offline"} />
                    </td>
                    <td className="py-3.5 px-4">
                      {st.assigned_staff_name ? (
                        <div>
                          <p className="font-medium text-slate-800">{st.assigned_staff_name}</p>
                          <p className="text-xs text-slate-400">{st.assigned_staff_code}</p>
                        </div>
                      ) : (
                        <span className="text-xs text-amber-600 font-semibold">Unassigned</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4">
                      {st.next_schedule ? (
                        <div>
                          <p className="text-xs font-bold text-accent-700">
                            {st.next_schedule.class_date}
                          </p>
                          <p className="text-xs text-slate-500">
                            {st.next_schedule.start_time.slice(0, 5)} -{" "}
                            {st.next_schedule.end_time.slice(0, 5)}
                          </p>
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400">No upcoming slot</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4">
                      <StatusBadge status={st.status} />
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center justify-end gap-1.5">
                        <Link
                          to={`/students/${st.id}`}
                          title="View Profile"
                          className="p-2 rounded-lg text-slate-600 hover:bg-slate-100"
                        >
                          <Eye className="w-4 h-4" />
                        </Link>
                        <button
                          onClick={() => openEditModal(st)}
                          title="Edit Student"
                          className="p-2 rounded-lg text-slate-600 hover:bg-slate-100"
                        >
                          <Edit3 className="w-4 h-4" />
                        </button>
                        {isAdmin && (
                          <button
                            onClick={() => {
                              setAssignModalStudent(st);
                              setAssignStaffId(st.assigned_staff_id || staffDirectory[0]?.id || "");
                            }}
                            title="Assign Staff"
                            className="p-2 rounded-lg text-slate-600 hover:bg-accent-50 hover:text-accent-700"
                          >
                            <UserCheck className="w-4 h-4" />
                          </button>
                        )}
                        <button
                          onClick={() => toggleStudentStatus(st)}
                          title={st.status === "ACTIVE" ? "Inactivate Student" : "Activate Student"}
                          className="p-2 rounded-lg text-slate-600 hover:bg-amber-50 hover:text-amber-700"
                        >
                          <Power className="w-4 h-4" />
                        </button>
                        {st.status === "INACTIVE" && (
                          <button
                            onClick={() => handleDeleteStudent(st)}
                            title="Delete Inactive Student"
                            className="p-2 rounded-lg text-slate-600 hover:bg-rose-50 hover:text-rose-700"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          </div>
        </>
      )}

      {/* Register / Edit Student Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingStudent ? `Edit Student: ${editingStudent.full_name}` : "Register New Student"}
        subtitle="Unique Student ID (STU-YYYY-XXXX) is generated automatically"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name *</label>
              <input
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Date of Birth *</label>
              <input
                type="date"
                required
                value={form.date_of_birth}
                onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Gender *</label>
              <select
                value={form.gender}
                onChange={(e) => setForm({ ...form, gender: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              >
                <option value="Male">Male</option>
                <option value="Female">Female</option>
                <option value="Other">Other</option>
                <option value="Prefer not to say">Prefer not to say</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Phone Number *</label>
              <input
                required
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Parent / Guardian Name</label>
              <input
                value={form.guardian_name}
                onChange={(e) => setForm({ ...form, guardian_name: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Guardian Phone</label>
              <input
                value={form.guardian_phone}
                onChange={(e) => setForm({ ...form, guardian_phone: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Email</label>
              <input
                type="email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Joining Date *</label>
              <input
                type="date"
                required
                value={form.joining_date}
                onChange={(e) => setForm({ ...form, joining_date: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Instrument *</label>
              <select
                required
                value={form.instrument_id}
                onChange={(e) => setForm({ ...form, instrument_id: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              >
                {instruments.map((inst) => (
                  <option key={inst.id} value={inst.id}>
                    {inst.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Skill Level *</label>
              <select
                value={form.skill_level}
                onChange={(e) => setForm({ ...form, skill_level: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              >
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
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
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Status</label>
              <select
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              >
                <option value="ACTIVE">Active</option>
                <option value="INACTIVE">Inactive</option>
              </select>
            </div>
            {!editingStudent && isAdmin && (
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Assign Staff (Optional)</label>
                <select
                  value={form.assigned_staff_id}
                  onChange={(e) => setForm({ ...form, assigned_staff_id: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
                >
                  <option value="">Unassigned</option>
                  {staffDirectory.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.full_name} ({s.staff_code})
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Address</label>
            <textarea
              rows={2}
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Profile Photo</label>
            <div className="flex flex-wrap items-center gap-2.5">
              {isNativeApp() && (
                <button
                  type="button"
                  onClick={handleCameraCapture}
                  disabled={uploading}
                  className="inline-flex items-center gap-2 px-3.5 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-xs font-semibold"
                >
                  <Camera className="w-4 h-4" />
                  {uploading ? "Uploading..." : "Take / Pick Photo"}
                </button>
              )}
              <label className="inline-flex items-center gap-2 px-3.5 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-xs font-semibold text-slate-700 cursor-pointer">
                <Upload className="w-4 h-4" />
                {uploading ? "Uploading..." : "Upload File"}
                <input type="file" accept="image/*" className="hidden" onChange={handlePhotoUpload} />
              </label>
              {form.profile_photo_url && (
                <span className="text-xs text-emerald-700 font-medium">Photo attached</span>
              )}
            </div>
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
              className="px-5 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold disabled:opacity-60"
            >
              {saving ? "Saving..." : editingStudent ? "Update Student" : "Register Student"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Assign Staff Modal (Admin Only) */}
      <Modal
        isOpen={!!assignModalStudent}
        onClose={() => setAssignModalStudent(null)}
        title={`Assign Staff — ${assignModalStudent?.full_name || ""}`}
        size="sm"
      >
        <form onSubmit={handleAssignStaff} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Select Instructor</label>
            <select
              required
              value={assignStaffId}
              onChange={(e) => setAssignStaffId(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            >
              {staffDirectory.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.full_name} ({s.staff_code})
                </option>
              ))}
            </select>
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setAssignModalStudent(null)}
              className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-semibold text-slate-600"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold"
            >
              Confirm Assignment
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
