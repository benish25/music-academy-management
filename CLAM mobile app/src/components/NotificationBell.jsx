import React, { useEffect, useRef, useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
import { useNavigate } from "react-router-dom";
import api from "../api/client";
import { triggerLocalAlert } from "../utils/mobile";

export default function NotificationBell() {
  const [unreadCount, setUnreadCount] = useState(0);
  const [items, setItems] = useState([]);
  const [open, setOpen] = useState(false);
  const prevUnreadRef = useRef(0);
  const navigate = useNavigate();

  const loadNotifications = async () => {
    try {
      const [countRes, listRes] = await Promise.all([
        api.get("/notifications/unread-count"),
        api.get("/notifications?limit=6"),
      ]);
      const nextCount = countRes.data.unread_count || 0;
      const list = listRes.data || [];
      if (nextCount > prevUnreadRef.current && list.length > 0 && !list[0].is_read) {
        triggerLocalAlert(list[0].title, list[0].message, list[0].id);
      }
      prevUnreadRef.current = nextCount;
      setUnreadCount(nextCount);
      setItems(list);
    } catch {
      // ignore transient poll errors
    }
  };

  useEffect(() => {
    loadNotifications();
    const timer = setInterval(loadNotifications, 30000);
    return () => clearInterval(timer);
  }, []);

  const markRead = async (id) => {
    await api.post(`/notifications/${id}/read`);
    loadNotifications();
  };

  const markAllRead = async () => {
    await api.post("/notifications/read-all");
    loadNotifications();
  };

  return (
    <div className="relative">
      <button
        onClick={() => setOpen((o) => !o)}
        className="relative p-2 rounded-xl bg-black hover:bg-neutral-800 text-white transition"
        aria-label="Notifications"
      >
        <Bell className="w-5 h-5" />
        {unreadCount > 0 && (
          <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-accent-600 text-white text-[10px] font-bold flex items-center justify-center">
            {unreadCount > 99 ? "99+" : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-30" onClick={() => setOpen(false)} />
          <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-white rounded-2xl shadow-elevated border border-slate-200 z-40 overflow-hidden">
            <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100 bg-slate-50">
              <span className="text-sm font-bold text-navy-900">Notifications</span>
              {unreadCount > 0 && (
                <button
                  onClick={markAllRead}
                  className="text-xs font-semibold text-accent-600 hover:text-accent-700 flex items-center gap-1"
                >
                  <CheckCheck className="w-3.5 h-3.5" /> Mark all read
                </button>
              )}
            </div>
            <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
              {items.length === 0 ? (
                <div className="py-8 text-center text-xs text-slate-400">No notifications yet</div>
              ) : (
                items.map((n) => (
                  <div
                    key={n.id}
                    onClick={() => !n.is_read && markRead(n.id)}
                    className={`px-4 py-3 cursor-pointer transition ${
                      n.is_read ? "bg-white hover:bg-slate-50" : "bg-accent-50/50 hover:bg-accent-50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-xs font-semibold text-navy-900">{n.title}</p>
                      {!n.is_read && <span className="w-2 h-2 rounded-full bg-accent-600 shrink-0" />}
                    </div>
                    <p className="text-xs text-slate-600 mt-0.5 leading-relaxed">{n.message}</p>
                    <p className="text-[10px] text-slate-400 mt-1">
                      {new Date(n.created_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })}
                    </p>
                  </div>
                ))
              )}
            </div>
            <button
              onClick={() => {
                setOpen(false);
                navigate("/notifications");
              }}
              className="w-full py-2.5 text-xs font-semibold text-center text-accent-600 hover:bg-slate-50 border-t border-slate-100"
            >
              View all notifications
            </button>
          </div>
        </>
      )}
    </div>
  );
}
