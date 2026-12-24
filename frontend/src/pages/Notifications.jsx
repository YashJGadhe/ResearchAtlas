/**
 * /notifications — full notification center.
 *
 * Features:
 *   - Tabs: All / Unread / Publications / Account
 *   - Date grouping (Today / Yesterday / This week / Older)
 *   - Bulk actions: mark all read, clear all
 *   - Per-row delete + click-to-open
 *   - Load more (30 per page)
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import Navbar from "../components/Navbar.jsx";
import NotificationItem from "../components/NotificationItem.jsx";
import NotificationTab from "../components/NotificationTab.jsx";
import ConfirmModal from "../components/ConfirmModal.jsx";
import EmptyState from "../components/EmptyState.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { useToast } from "../components/Toast.jsx";
import { useNotifications } from "../context/NotificationContext.jsx";
import { notificationApi } from "../api/notificationApi.js";

const PAGE_SIZE = 30;

const TABS = [
  { key: "all", label: "All" },
  { key: "unread", label: "Unread" },
  { key: "publications", label: "Publications" },
  { key: "account", label: "Account" },
];

// Map tab key → server-side filter
function tabToQuery(tab) {
  switch (tab) {
    case "unread":
      return { unreadOnly: true };
    case "publications":
      return { type: "publication_new" };
    case "account":
      return { type: "registration_approved" }; // uses one type; we'll switch filter logic below
    default:
      return {};
  }
}

export default function Notifications() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const { refresh: refreshBell, markAllRead: markAllReadCtx } =
    useNotifications();

  const [tab, setTab] = useState("all");
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);
  const [busyClear, setBusyClear] = useState(false);

  // ---------------------------------------------------------------
  // Fetch
  // ---------------------------------------------------------------
  const fetchPage = useCallback(
    async ({ append = false } = {}) => {
      const offset = append ? items.length : 0;
      const params = {
        limit: PAGE_SIZE,
        offset,
        ...tabToQuery(tab),
      };

      // Account tab: fetch multiple account-related types
      // Simplest approach: fetch 'all' and filter client-side for this tab
      if (tab === "account") {
        delete params.type;
      }

      if (append) setLoadingMore(true);
      else setLoading(true);

      try {
        const data = await notificationApi.list(params);
        let fetched = data.items || [];

        // Client-side filter for the account tab
        if (tab === "account") {
          const accountTypes = new Set([
            "registration_approved",
            "registration_rejected",
            "password_reset",
            "role_changed",
            "account_deactivated",
          ]);
          fetched = fetched.filter((n) => accountTypes.has(n.type));
        }

        setItems((prev) => (append ? [...prev, ...fetched] : fetched));
        setTotal(data.total || 0);
        setUnreadCount(data.unread_count || 0);
      } catch (err) {
        showToast(
          err?.response?.data?.detail || "Failed to load notifications.",
          "error"
        );
      } finally {
        setLoading(false);
        setLoadingMore(false);
      }
    },
    [tab, items.length, showToast]
  );

  // Reload whenever tab changes
  useEffect(() => {
    fetchPage({ append: false });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab]);

  // ---------------------------------------------------------------
  // Group items by date bucket
  // ---------------------------------------------------------------
  const grouped = useMemo(() => {
    const now = new Date();
    const startOfToday = new Date(
      now.getFullYear(),
      now.getMonth(),
      now.getDate()
    ).getTime();
    const startOfYesterday = startOfToday - 24 * 60 * 60 * 1000;
    const startOfWeek = startOfToday - 6 * 24 * 60 * 60 * 1000;

    const buckets = {
      Today: [],
      Yesterday: [],
      "This week": [],
      Older: [],
    };

    for (const n of items) {
      const ts = new Date(n.created_at).getTime();
      if (ts >= startOfToday) buckets.Today.push(n);
      else if (ts >= startOfYesterday) buckets.Yesterday.push(n);
      else if (ts >= startOfWeek) buckets["This week"].push(n);
      else buckets.Older.push(n);
    }

    return Object.entries(buckets).filter(([, list]) => list.length > 0);
  }, [items]);

  // ---------------------------------------------------------------
  // Actions
  // ---------------------------------------------------------------
  async function handleMarkAllRead() {
    try {
      await markAllReadCtx();
      setItems((prev) => prev.map((n) => ({ ...n, read: true })));
      setUnreadCount(0);
      showToast("All notifications marked as read", "success");
    } catch {
      showToast("Failed to mark all as read", "error");
    }
  }

  async function handleClearAll() {
    setBusyClear(true);
    try {
      await notificationApi.clearAll();
      setItems([]);
      setTotal(0);
      setUnreadCount(0);
      await refreshBell();
      setConfirmClear(false);
      showToast("All notifications cleared", "success");
    } catch (err) {
      showToast(
        err?.response?.data?.detail || "Failed to clear notifications.",
        "error"
      );
    } finally {
      setBusyClear(false);
    }
  }

  async function handleOpen(n) {
    // Mark read first
    if (!n.read) {
      setItems((prev) =>
        prev.map((x) => (x._id === n._id ? { ...x, read: true } : x))
      );
      setUnreadCount((c) => Math.max(0, c - 1));
      try {
        await notificationApi.markRead(n._id);
        refreshBell();
      } catch {
        // ignore
      }
    }
    if (n.link) navigate(n.link);
  }

  async function handleDelete(n) {
    setItems((prev) => prev.filter((x) => x._id !== n._id));
    if (!n.read) setUnreadCount((c) => Math.max(0, c - 1));
    try {
      await notificationApi.deleteOne(n._id);
      refreshBell();
    } catch {
      // Re-fetch to stay consistent
      fetchPage({ append: false });
    }
  }

  // ---------------------------------------------------------------
  // Tabs config with live counts
  // ---------------------------------------------------------------
  const tabsWithCounts = TABS.map((t) => {
    if (t.key === "unread") return { ...t, count: unreadCount };
    return t;
  });

  // ---------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------
  const hasMore = items.length < total;
  const isEmpty = !loading && items.length === 0;

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg-app)" }}>
      <Navbar />

      <main
        className="container"
        style={{
          paddingTop: "var(--space-6)",
          paddingBottom: "var(--space-10)",
        }}
      >
        {/* Header */}
        <div
          style={{
            display: "flex",
            alignItems: "flex-end",
            justifyContent: "space-between",
            gap: "var(--space-4)",
            flexWrap: "wrap",
            marginBottom: "var(--space-5)",
          }}
        >
          <div>
            <h1 style={{ marginBottom: 4 }}>Notifications</h1>
            <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
              Your recent alerts and activity.
            </p>
          </div>
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            {unreadCount > 0 && (
              <button
                className="btn btn-secondary btn-sm"
                onClick={handleMarkAllRead}
              >
                Mark all as read
              </button>
            )}
            {items.length > 0 && (
              <button
                className="btn btn-ghost btn-sm"
                style={{ color: "var(--error)" }}
                onClick={() => setConfirmClear(true)}
              >
                Clear all
              </button>
            )}
          </div>
        </div>

        {/* Tabs */}
        <div
          style={{
            borderBottom: "1px solid var(--border)",
            marginBottom: "var(--space-4)",
          }}
        >
          <NotificationTab
            tabs={tabsWithCounts}
            active={tab}
            onChange={setTab}
          />
        </div>

        {/* Content */}
        {loading ? (
          <NotifSkeleton />
        ) : isEmpty ? (
          <div className="card" style={{ padding: 0 }}>
            <EmptyState
              icon={tab === "unread" ? "✅" : "🔔"}
              title={
                tab === "unread"
                  ? "You're all caught up"
                  : "No notifications yet"
              }
              description={
                tab === "unread"
                  ? "No unread notifications."
                  : "Notifications will appear here when there's activity on your account."
              }
            />
          </div>
        ) : (
          <>
            {grouped.map(([bucket, list]) => (
              <section key={bucket} style={{ marginBottom: "var(--space-5)" }}>
                <h3 className="notif-bucket-title">{bucket}</h3>
                <div className="card" style={{ padding: 0, overflow: "hidden" }}>
                  {list.map((n) => (
                    <NotificationItem
                      key={n._id}
                      notification={n}
                      onOpen={handleOpen}
                      onDelete={handleDelete}
                    />
                  ))}
                </div>
              </section>
            ))}

            {hasMore && (
              <div style={{ textAlign: "center", marginTop: "var(--space-4)" }}>
                <button
                  className="btn btn-secondary"
                  onClick={() => fetchPage({ append: true })}
                  disabled={loadingMore}
                >
                  {loadingMore ? (
                    <>
                      <span className="spinner" /> Loading…
                    </>
                  ) : (
                    `Load more (${total - items.length} remaining)`
                  )}
                </button>
              </div>
            )}
          </>
        )}
      </main>

      {confirmClear && (
        <ConfirmModal
          title="Clear all notifications?"
          message="This will permanently delete all your notifications. This action cannot be undone."
          confirmLabel="Clear all"
          destructive
          busy={busyClear}
          onConfirm={handleClearAll}
          onCancel={() => setConfirmClear(false)}
        />
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Skeleton placeholder
// ---------------------------------------------------------------------------
function NotifSkeleton() {
  return (
    <div className="stack">
      {[1, 2, 3].map((group) => (
        <div key={group}>
          <Skeleton width={80} height={14} style={{ marginBottom: 8 }} />
          <div className="card" style={{ padding: 0, overflow: "hidden" }}>
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                style={{
                  display: "flex",
                  gap: 12,
                  padding: "14px 16px",
                  borderBottom: "1px solid var(--border)",
                }}
              >
                <Skeleton width={30} height={30} radius={15} />
                <div style={{ flex: 1 }}>
                  <Skeleton
                    width="60%"
                    height={12}
                    style={{ marginBottom: 6 }}
                  />
                  <Skeleton width="90%" height={10} style={{ marginBottom: 4 }} />
                  <Skeleton width={60} height={9} />
                </div>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}