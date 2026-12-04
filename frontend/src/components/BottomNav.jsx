import React from "react";
import { NavLink } from "react-router-dom";
import {
  CalendarClock,
  ClipboardCheck,
  DoorOpen,
  GraduationCap,
  LayoutDashboard,
  Menu,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function BottomNav({ onOpenMore }) {
  const { isAdmin, isManager } = useAuth();

  const items = isAdmin
    ? [
        {
          to: isManager ? "/manager/dashboard" : "/admin/dashboard",
          label: "Home",
          icon: LayoutDashboard,
        },
        { to: "/students", label: "Students", icon: GraduationCap },
        { to: "/schedules", label: "Slots", icon: CalendarClock },
        { to: "/attendance", label: "Attend", icon: ClipboardCheck },
      ]
    : [
        { to: "/staff/dashboard", label: "Home", icon: LayoutDashboard },
        { to: "/students", label: "Students", icon: GraduationCap },
        { to: "/attendance", label: "Attend", icon: ClipboardCheck },
        { to: "/entry-exit", label: "IN / OUT", icon: DoorOpen },
      ];

  return (
    <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-white/95 backdrop-blur-md border-t border-slate-200 px-2 pb-[env(safe-area-inset-bottom)] shadow-elevated">
      <div className="grid grid-cols-5 h-16">
        {items.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex flex-col items-center justify-center gap-1 text-[11px] font-semibold transition ${
                  isActive ? "text-black" : "text-slate-400 hover:text-slate-700"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span
                    className={`px-3 py-1 rounded-full transition ${
                      isActive ? "bg-black text-white" : ""
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                  </span>
                  <span>{item.label}</span>
                </>
              )}
            </NavLink>
          );
        })}

        <button
          type="button"
          onClick={onOpenMore}
          className="flex flex-col items-center justify-center gap-1 text-[11px] font-semibold text-slate-500 hover:text-black"
        >
          <span className="px-3 py-1 rounded-full">
            <Menu className="w-4 h-4" />
          </span>
          <span>More</span>
        </button>
      </div>
    </nav>
  );
}
