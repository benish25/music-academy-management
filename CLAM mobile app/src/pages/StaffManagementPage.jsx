import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Camera,
  Edit3,
  Eye,
  KeyRound,
  Plus,
  Power,
  Search,
  Trash2,
  Upload,
  Users,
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

const INITIAL_FORM = {
  full_name: "",
  email: "",
  phone: "",
  address: "",
  profile_picture_url: "",
  specializations: [],
  joining_date: new Date().toISOString().slice(0, 10),
  username: "",
  password: "",
  role: "STAFF",
};

export default function StaffManagementPage() {
  const { isManager, isMainAdmin } = useAuth();
  const [staffList, setStaffList] = useState([]);
  const [instruments, setInstruments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingStaff, setEditingStaff] = useState(null);
  const [form, setForm] = useState(INITIAL_FORM);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);

  const [resetTarget, setResetTarget] = useState(null);
  const [newPassword, setNewPassword] = useState("");

  const { showToast } = useToast();

  const loadData = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (statusFilter) params.set("status", statusFilter);

      const [staffRes, instRes] = await Promise.all([
        api.get(`/staff?${params.toString()}`),
        api.get("/instruments"),
      ]);
      setStaffList(staffRes.data);
      setInstruments(instRes.data);
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [statusFilter]);

  const handleSearch = (e) => {
    e.preventDefault();
    loadData();
  };

  const openCreateModal = () => {
    setEditingStaff(null);
    setForm({
      ...INITIAL_FORM,
      joining_date: new Date().toISOString().slice(0, 10),
    });
    setModalOpen(true);
  };

  const openEditModal = (sp) => {
    setEditingStaff(sp);
    setForm({
      full_name: sp.full_name,
      email: sp.email,
      phone: sp.phone,
      address: sp.address || "",
      profile_picture_url: sp.profile_picture_url || "",
      specializations: sp.specializations || [],
      joining_date: sp.joining_date,
      username: sp.username,
      password: "",
      role: sp.role || "STAFF",
    });
    setModalOpen(true);
  };

  const toggleSpecialization = (name) => {
    setForm((prev) => ({
      ...prev,
      specializations: prev.specializations.includes(name)
        ? prev.specializations.filter((s) => s !== name)
        : [...prev.specializations, name],
    }));
  };

  const uploadStaffPhoto = async (file) => {
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await api.post("/uploads/photo", fd);
      setForm((prev) => ({ ...prev, profile_picture_url: res.data.url }));
      showToast("Profile photo uploaded");
    } catch (err) {
      showToast(getErrorMessage(err, "Upload failed"), "error");
    } finally {
      setUploading(false);
    }
  };

  const handlePhotoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    await uploadStaffPhoto(file);
  };

  const handleCameraCapture = async () => {
    try {
      const file = await capturePhotoFile();
      await uploadStaffPhoto(file);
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
      if (editingStaff) {
        await api.put(`/staff/${editingStaff.id}`, {
          full_name: form.full_name,
          email: form.email,
          phone: form.phone,
          address: form.address,
          profile_picture_url: form.profile_picture_url || null,
          specializations: form.specializations,
          joining_date: form.joining_date,
          role: form.role,
        });
        showToast("Account updated");
      } else {
        await api.post("/staff", {
          ...form,
          profile_picture_url: form.profile_picture_url || null,
        });
        showToast("Staff account created");
      }
      setModalOpen(false);
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setSaving(false);
    }
  };

  const toggleStatus = async (sp) => {
    const next = sp.status === "ACTIVE" ? "INACTIVE" : "ACTIVE";
    try {
      await api.patch(`/staff/${sp.id}/status`, { status: next });
      showToast(`${sp.full_name} marked ${next}`);
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/staff/${resetTarget.id}/reset-password`, { new_password: newPassword });
      showToast(`Password reset for ${resetTarget.full_name}`);
      setResetTarget(null);
      setNewPassword("");
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  const handleDelete = async (sp) => {
    if (!window.confirm(`Delete staff account "${sp.full_name}" (${sp.staff_code})?`)) return;
    try {
      await api.delete(`/staff/${sp.id}`);
      showToast("Staff account deleted");
      loadData();
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    }
  };

  return (
    <Layout
      title={isManager ? "Staff Management" : "Staff & Admin Staff Management"}
      subtitle={
        isManager
          ? "Admin Staff view: view and manage academy instructors and staff accounts"
          : "Create and manage Admin Staff and Staff instructors with role-based access"
      }
    >
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <form onSubmit={handleSearch} className="flex flex-wrap items-center gap-2.5 flex-1">
          <div className="relative flex-1 min-w-[220px] max-w-sm">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, code, username, email..."
              className="w-full pl-10 pr-4 py-2 rounded-xl bg-white border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-accent-500"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-sm"
          >
            <option value="">All Statuses</option>
            <option value="ACTIVE">Active</option>
            <option value="INACTIVE">Inactive</option>
          </select>
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold"
          >
            Search
          </button>
        </form>

        <button
          onClick={openCreateModal}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold shadow-sm transition"
        >
          <Plus className="w-4 h-4" /> {isManager ? "Add Staff Member" : "Add Staff / Admin Staff"}
        </button>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading staff directory..." />
      ) : staffList.length === 0 ? (
        <EmptyState
          icon={Users}
          title={isManager ? "No staff members found" : "No staff or Admin Staff found"}
          description={
            isManager
              ? "Add your academy instructors so they can log in and manage assigned students."
              : "Add your academy instructors or Admin Staff so they can log in and manage operations."
          }
          action={
            <button
              onClick={openCreateModal}
              className="px-4 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold"
            >
              Add First Staff Member
            </button>
          }
        />
      ) : (
        <>
          {/* Mobile Card List */}
          <div className="md:hidden space-y-3">
            {staffList.map((sp) => (
              <div
                key={sp.id}
                className="bg-white rounded-2xl border border-slate-200/80 shadow-card p-4 space-y-3"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    {sp.profile_picture_url ? (
                      <img
                        src={resolveUploadUrl(sp.profile_picture_url)}
                        alt={sp.full_name}
                        className="w-11 h-11 rounded-xl object-cover border border-slate-200 shrink-0"
                      />
                    ) : (
                      <div className="w-11 h-11 rounded-xl bg-accent-100 text-accent-700 font-bold flex items-center justify-center shrink-0">
                        {sp.full_name[0]}
                      </div>
                    )}
                    <div className="min-w-0">
                      <p className="font-bold text-navy-900 text-sm truncate">{sp.full_name}</p>
                      <p className="text-xs text-slate-500">
                        {sp.staff_code} • @{sp.username}
                      </p>
                    </div>
                  </div>
                  <StatusBadge status={sp.status} />
                </div>

                <p className="text-xs text-slate-600">
                  {sp.phone} • Students: <strong>{sp.assigned_student_count}</strong>
                </p>

                <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-100">
                  <Link
                    to={`/staff-management/${sp.id}`}
                    className="px-3 py-1.5 rounded-lg bg-black text-white text-xs font-semibold"
                  >
                    View
                  </Link>
                  <button
                    onClick={() => openEditModal(sp)}
                    className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => {
                      setResetTarget(sp);
                      setNewPassword("");
                    }}
                    className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold"
                  >
                    Reset Password
                  </button>
                  <button
                    onClick={() => toggleStatus(sp)}
                    className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold"
                  >
                    {sp.status === "ACTIVE" ? "Deactivate" : "Activate"}
                  </button>
                  {sp.status === "INACTIVE" && (
                    <button
                      onClick={() => handleDelete(sp)}
                      className="px-3 py-1.5 rounded-lg border border-rose-200 text-rose-700 text-xs font-semibold"
                    >
                      Delete
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>

          <div className="hidden md:block bg-white rounded-2xl border border-slate-200/80 shadow-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  <th className="py-3.5 px-4">Staff Member</th>
                  <th className="py-3.5 px-4">Username & Contact</th>
                  <th className="py-3.5 px-4">Specializations</th>
                  <th className="py-3.5 px-4">Assigned Students</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {staffList.map((sp) => (
                  <tr key={sp.id} className="hover:bg-slate-50/70">
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-3">
                        {sp.profile_picture_url ? (
                          <img
                            src={resolveUploadUrl(sp.profile_picture_url)}
                            alt={sp.full_name}
                            className="w-10 h-10 rounded-xl object-cover border border-slate-200"
                          />
                        ) : (
                          <div className="w-10 h-10 rounded-xl bg-accent-100 text-accent-700 font-bold flex items-center justify-center">
                            {sp.full_name[0]}
                          </div>
                        )}
                        <div>
                          <div className="flex items-center gap-2">
                            <p className="font-semibold text-navy-900">{sp.full_name}</p>
                            <span
                              className={`px-2 py-0.5 rounded-md text-[10px] font-bold uppercase ${
                                sp.role === "MANAGER"
                                  ? "bg-black text-white"
                                  : "bg-slate-200 text-slate-700"
                              }`}
                            >
                              {sp.role === "MANAGER"
                                ? "ADMIN STAFF"
                                : sp.role === "MAIN_ADMIN"
                                ? "CEO"
                                : sp.role || "STAFF"}
                            </span>
                          </div>
                          <p className="text-xs text-slate-500">
                            {sp.staff_code} • Joined {sp.joining_date}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5 px-4">
                      <p className="font-medium text-slate-800">@{sp.username}</p>
                      <p className="text-xs text-slate-500">
                        {sp.email} • {sp.phone}
                      </p>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex flex-wrap gap-1">
                        {(sp.specializations || []).length === 0 ? (
                          <span className="text-xs text-slate-400">—</span>
                        ) : (
                          sp.specializations.map((spec) => (
                            <span
                              key={spec}
                              className="px-2 py-0.5 rounded-md bg-accent-50 text-accent-700 text-xs font-medium"
                            >
                              {spec}
                            </span>
                          ))
                        )}
                      </div>
                    </td>
                    <td className="py-3.5 px-4 font-semibold text-navy-900">
                      {sp.assigned_student_count}
                    </td>
                    <td className="py-3.5 px-4">
                      <StatusBadge status={sp.status} />
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center justify-end gap-1.5">
                        <Link
                          to={`/staff-management/${sp.id}`}
                          title="View Profile & Stats"
                          className="p-2 rounded-lg text-slate-600 hover:bg-slate-100 hover:text-navy-900"
                        >
                          <Eye className="w-4 h-4" />
                        </Link>
                        <button
                          onClick={() => openEditModal(sp)}
                          title="Edit Staff"
                          className="p-2 rounded-lg text-slate-600 hover:bg-slate-100 hover:text-navy-900"
                        >
                          <Edit3 className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => {
                            setResetTarget(sp);
                            setNewPassword("");
                          }}
                          title="Reset Password"
                          className="p-2 rounded-lg text-slate-600 hover:bg-accent-50 hover:text-accent-700"
                        >
                          <KeyRound className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => toggleStatus(sp)}
                          title={sp.status === "ACTIVE" ? "Deactivate" : "Activate"}
                          className="p-2 rounded-lg text-slate-600 hover:bg-amber-50 hover:text-amber-700"
                        >
                          <Power className="w-4 h-4" />
                        </button>
                        {sp.status === "INACTIVE" && (
                          <button
                            onClick={() => handleDelete(sp)}
                            title="Delete Inactive Staff"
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

      {/* Add / Edit Staff Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingStaff ? `Edit Staff: ${editingStaff.full_name}` : "Add New Staff Member"}
        subtitle="Staff accounts have role-scoped permissions managed by CEO"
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
              <label className="block text-xs font-semibold text-slate-600 mb-1">Email *</label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
              />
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
            {isMainAdmin && (
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Role *</label>
                <select
                  value={form.role}
                  onChange={(e) => setForm({ ...form, role: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm font-semibold"
                >
                  <option value="STAFF">Staff / Instructor</option>
                  <option value="MANAGER">Admin Staff (Full Access)</option>
                </select>
              </div>
            )}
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
          </div>

          {!editingStaff && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 p-4 rounded-xl bg-slate-50 border border-slate-200">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Username *</label>
                <input
                  required
                  value={form.username}
                  onChange={(e) => setForm({ ...form, username: e.target.value })}
                  placeholder="e.g. priya.piano"
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  Initial Password * (min 8 chars)
                </label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white"
                />
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1.5">
              Assigned Instruments / Specializations
            </label>
            <div className="flex flex-wrap gap-2">
              {instruments.map((inst) => {
                const selected = form.specializations.includes(inst.name);
                return (
                  <button
                    type="button"
                    key={inst.id}
                    onClick={() => toggleSpecialization(inst.name)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition ${
                      selected
                        ? "bg-black text-white border-black"
                        : "bg-white text-slate-600 border-slate-300 hover:border-black"
                    }`}
                  >
                    {inst.name}
                  </button>
                );
              })}
            </div>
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
            <label className="block text-xs font-semibold text-slate-600 mb-1">Profile Picture</label>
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
              {form.profile_picture_url && (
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
              {saving ? "Saving..." : editingStaff ? "Save Changes" : "Create Account"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Reset Password Modal */}
      <Modal
        isOpen={!!resetTarget}
        onClose={() => setResetTarget(null)}
        title={`Reset Password — ${resetTarget?.full_name || ""}`}
        size="sm"
      >
        <form onSubmit={handleResetPassword} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">
              New Password (min 8 characters)
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setResetTarget(null)}
              className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-semibold text-slate-600"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-sm font-semibold"
            >
              Reset Password
            </button>
          </div>
        </form>
      </Modal>
    </Layout>
  );
}
