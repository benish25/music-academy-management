import React, { useEffect, useState } from "react";
import { Bell, Check, CheckCheck } from "lucide-react";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import EmptyState from "../components/EmptyState";
import api, { getErrorMessage } from "../api/client";
import { useToast } from "../components/Toast";

export default function NotificationsPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filterUnread, setFilterUnread] = useState(false);
  const { showToast } = useToast();

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get(`/notifications?unread_only=${filterUnread}&limit=100`);
      setItems(res.data);
    } catch (err) {
      showToast(getErrorMessage(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filterUnread]);

  const markRead = async (id) => {
    await api.post(`/notifications/${id}/read`);
    load();
  };

  const markAllRead = async () => {
    await api.post("/notifications/read-all");
    showToast("All notifications marked as read");
    load();
  };

  return (
    <Layout title="Notifications" subtitle="Academy activity alerts and schedule updates">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setFilterUnread(false)}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold border ${
              !filterUnread
                ? "bg-black text-white border-black"
                : "bg-white text-slate-700 border-slate-300"
            }`}
          >
            All Notifications
          </button>
          <button
            onClick={() => setFilterUnread(true)}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold border ${
              filterUnread
                ? "bg-black text-white border-black"
                : "bg-white text-slate-700 border-slate-300"
            }`}
          >
            Unread Only
          </button>
        </div>
        <button
          onClick={markAllRead}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-black hover:bg-neutral-800 text-white text-xs font-semibold"
        >
          <CheckCheck className="w-4 h-4" /> Mark All Read
        </button>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Bell}
          title="No notifications"
          description="You are all caught up on academy updates."
        />
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200/80 shadow-card divide-y divide-slate-100">
          {items.map((n) => (
            <div
              key={n.id}
              className={`p-4 sm:p-5 flex items-start justify-between gap-4 ${
                n.is_read ? "bg-white" : "bg-accent-50/40"
              }`}
            >
              <div>
                <div className="flex items-center gap-2">
                  {!n.is_read && <span className="w-2 h-2 rounded-full bg-accent-600" />}
                  <h4 className="text-sm font-bold text-navy-900">{n.title}</h4>
                  <span className="px-2 py-0.5 rounded-md bg-slate-100 text-[10px] font-semibold text-slate-600">
                    {n.category}
                  </span>
                </div>
                <p className="text-sm text-slate-600 mt-1">{n.message}</p>
                <p className="text-xs text-slate-400 mt-1.5">
                  {new Date(n.created_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })}
                </p>
              </div>
              {!n.is_read && (
                <button
                  onClick={() => markRead(n.id)}
                  className="shrink-0 inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-black hover:bg-neutral-800 text-white text-xs font-semibold"
                >
                  <Check className="w-3.5 h-3.5" /> Mark Read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </Layout>
  );
}
