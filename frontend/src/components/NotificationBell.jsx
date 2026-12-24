/**
 * NotificationBell — bell icon with unread badge + dropdown panel.
 * Works both in the desktop navbar and inside the mobile drawer.
 */

import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useNotifications } from "../context/NotificationContext.jsx";
import NotificationItem from "./NotificationItem.jsx";

export default function NotificationBell({ variant = "desktop" }) {
  const {
    unreadCount,
    notifications,
    loading,
    markRead,
    markAllRead,
    deleteOne,
  } = useNotifications();
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const navigate = useNavigate();

  // Close on outside click
  useEffect(() => {
    function onDocClick(e) {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    }
    if (open) {
      document.addEventListener("mousedown", onDocClick);
      return () => document.removeEventListener("mousedown", onDocClick);
    }
  }, [open]);

  // Close on escape
  useEffect(() => {
    function onKey(e) {
      if (e.key === "Escape") setOpen(false);
    }
    if (open) {
      document.addEventListener("keydown", onKey);
      return () => document.removeEventListener("keydown", onKey);
    }
  }, [open]);

  async function handleOpenNotification(n) {
    if (!n.read) await markRead(n._id);
    setOpen(false);
    if (n.link) navigate(n.link);
  }

  const preview = notifications.slice(0, 5);
  const badge = unreadCount > 99 ? "99+" : unreadCount;

  return (
    <div
      ref={ref}
      className={`notif-bell-wrap notif-bell-${variant}`}
    >
      <button
        type="button"
        className="notif-bell-btn"
        onClick={() => setOpen((v) => !v)}
        aria-label={`Notifications${unreadCount ? `, ${unreadCount} unread` : ""}`}
        aria-expanded={open}
      >
        <span className="notif-bell-icon" aria-hidden="true">🔔</span>
        {unreadCount > 0 && (
          <span className="notif-bell-badge">{badge}</span>
        )}
      </button>

      {open && (
        <div
          className="notif-panel"
          role="dialog"
          aria-label="Notifications"
        >
          <header className="notif-panel-header">
            <span className="notif-panel-title">Notifications</span>
            {unreadCount > 0 && (
              <button
                type="button"
                className="notif-panel-action"
                onClick={markAllRead}
              >
                Mark all read
              </button>
            )}
          </header>

          <div className="notif-panel-body">
            {loading && notifications.length === 0 ? (
              <div className="notif-panel-loading">
                <span className="spinner" /> Loading…
              </div>
            ) : preview.length === 0 ? (
              <div className="notif-panel-empty">
                <div className="notif-panel-empty-icon" aria-hidden="true">
                  🔔
                </div>
                <div className="notif-panel-empty-title">
                  No notifications yet
                </div>
                <div className="notif-panel-empty-sub">
                  You're all caught up.
                </div>
              </div>
            ) : (
              preview.map((n) => (
                <NotificationItem
                  key={n._id}
                  notification={n}
                  compact
                  onOpen={handleOpenNotification}
                  onDelete={(nn) => deleteOne(nn._id)}
                />
              ))
            )}
          </div>

          {notifications.length > 0 && (
            <footer className="notif-panel-footer">
              <button
                type="button"
                className="notif-panel-view-all"
                onClick={() => {
                  setOpen(false);
                  navigate("/notifications");
                }}
              >
                View all →
              </button>
            </footer>
          )}
        </div>
      )}
    </div>
  );
}