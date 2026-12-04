import React from "react";
import { NavLink } from "react-router-dom";
import {
  Bell,
  CalendarClock,
  ClipboardCheck,
  DoorOpen,
  FileBarChart2,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Settings,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function Sidebar({ open, onClose }) {
  const { user, isAdmin, isManager, logout } = useAuth();

  const adminNav = [
    {
      to: isManager ? "/manager/dashboard" : "/admin/dashboard",
      label: isManager ? "Admin Staff Dashboard" : "Dashboard",
      icon: LayoutDashboard,
    },
    {
      to: "/staff-management",
      label: isManager ? "Staff Management" : "Staff & Admin Staff",
      icon: Users,
    },
    { to: "/students", label: "Students", icon: GraduationCap },
    { to: "/schedules", label: "Class Time Slots", icon: CalendarClock },
    { to: "/attendance", label: "Attendance", icon: ClipboardCheck },
    { to: "/entry-exit", label: "Entry / Exit (IN-OUT)", icon: DoorOpen },
    { to: "/reports", label: "Reports & Exports", icon: FileBarChart2 },
    { to: "/notifications", label: "Notifications", icon: Bell },
    { to: "/settings", label: "Profile & Settings", icon: Settings },
  ];

  const staffNav = [
    { to: "/staff/dashboard", label: "My Dashboard", icon: LayoutDashboard },
    { to: "/students", label: "Students", icon: GraduationCap },
    { to: "/schedules", label: "Class Schedules", icon: CalendarClock },
    { to: "/attendance", label: "Attendance", icon: ClipboardCheck },
    { to: "/entry-exit", label: "Entry / Exit (IN-OUT)", icon: DoorOpen },
    { to: "/notifications", label: "Notifications", icon: Bell },
    { to: "/settings", label: "Profile & Settings", icon: Settings },
  ];

  const links = isAdmin ? adminNav : staffNav;

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-40 bg-navy-950/60 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 w-72 bg-navy-900 text-slate-100 flex flex-col border-r border-navy-700/70 transition-transform duration-200 lg:translate-x-0 lg:static pt-[env(safe-area-inset-top)] pb-[env(safe-area-inset-bottom)] ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between gap-2 px-4 py-4 border-b border-navy-800">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="bg-white rounded-xl px-2 py-1.5 shadow-sm shrink-0">
              <img
                src="/clam-logo.jpg"
                alt="CLAM Logo"
                className="h-9 w-auto object-contain"
              />
            </div>
            <div className="min-w-0">
              <span className="font-display font-bold text-base tracking-tight text-white block leading-none truncate">
                CLAM
              </span>
              <span className="text-[11px] text-accent-200/80 font-medium block truncate mt-0.5">
                Academy of Music
              </span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="lg:hidden p-2 rounded-lg text-slate-400 hover:text-white hover:bg-navy-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto scrollbar-thin">
          <div className="px-3 pb-2 text-[10px] font-bold uppercase tracking-widest text-slate-400">
            {isManager
              ? "Admin Staff Workspace"
              : isAdmin
              ? "CEO Administration"
              : "Instructor Workspace"}
          </div>
          {links.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3.5 py-3 rounded-xl text-sm font-medium transition-all ${
                    isActive
                      ? "bg-black text-white shadow-md"
                      : "text-slate-300 hover:bg-navy-800 hover:text-white"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-navy-800 bg-navy-950/40">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-9 h-9 rounded-full bg-accent-600/20 border border-accent-500/40 flex items-center justify-center text-accent-200 font-bold text-sm">
              {user?.full_name?.[0]?.toUpperCase() || "A"}
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-white truncate">{user?.full_name}</p>
              <p className="text-[11px] text-slate-400 truncate">
                {user?.role === "MAIN_ADMIN"
                  ? "CEO"
                  : isManager
                  ? `Admin Staff • ${user?.staff_code || "Full Access"}`
                  : `Staff • ${user?.staff_code || ""}`}
              </p>
            </div>
          </div>
          <button
            onClick={logout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2.5 rounded-xl bg-black hover:bg-neutral-800 text-white text-xs font-semibold transition"
          >
            <LogOut className="w-3.5 h-3.5" />
            Sign Out
          </button>
        </div>
      </aside>
    </>
  );
}
