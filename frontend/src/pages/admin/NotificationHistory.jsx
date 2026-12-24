/**
 * /admin/notifications/history — full audit view.
 */

import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import Navbar from "../../components/Navbar.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../components/Toast.jsx";
import { adminNotificationApi } from "../../api/adminNotificationApi.js";
import NotificationStatsCard from "../../components/NotificationStatsCard.jsx";
import NotificationHistoryRow from "../../components/NotificationHistoryRow.jsx";
import RecipientDrawer from "../../components/RecipientDrawer.jsx";
import QuickFilters from "../../components/QuickFilters.jsx";
import Skeleton from "../../components/Skeleton.jsx";

const PAGE_SIZE = 50;

const TYPES = [
  "publication_new",
  "publication_new_resend",
  "registration_approved",
  "registration_rejected",
  "registration_submitted",
  "password_reset",
  "role_changed",
  "account_deactivated",
  "quota_warning",
  "fetch_failed",
  "fetch_complete",
];

const STATUS_TABS = [
  { key: "all", label: "All" },
  { key: "sent", label: "Sent" },
  { key: "failed", label: "Failed" },
  { key: "skipped", label: "Skipped" },
  { key: "legacy", label: "Legacy" },
];

export default function NotificationHistory() {
  const { user, viewMode } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  // Treat "faculty view" as non-admin even if the user's real role is admin.
  // This mirrors the check in NotificationAdmin.jsx and Users.jsx.
  const isAdmin = user?.role === "admin" && viewMode !== "faculty";

  const [stats, setStats] = useState(null);
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [expandedId, setExpandedId] = useState(null);
  const [recipientDrawerId, setRecipientDrawerId] = useState(null);
  const [selectedIds, setSelectedIds] = useState(new Set());
  const [busyResend, setBusyResend] = useState(false);

  // Filters
  const [statusTab, setStatusTab] = useState("all");
  const [typeFilter, setTypeFilter] = useState("");
  const [search, setSearch] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  // Batch 3 additions
  const [readFilter, setReadFilter] = useState(null);           // null | false | true
  const [activeQuick, setActiveQuick] = useState(null);         // null | preset key
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [exporting, setExporting] = useState(false);

  // ----------------------------------------------------------------
  const buildQuery = useCallback(
    (offset = 0) => {
      const q = { limit: PAGE_SIZE, offset };
      if (statusTab !== "all") q.emailStatus = statusTab;
      if (typeFilter) q.type = typeFilter;
      if (search) q.search = search;
      if (dateFrom) q.dateFrom = dateFrom;
      if (dateTo) q.dateTo = dateTo;
      if (readFilter !== null) q.read = readFilter;
      return q;
    },
    [statusTab, typeFilter, search, dateFrom, dateTo, readFilter]
  );

  const loadStats = useCallback(async () => {
    try {
      const s = await adminNotificationApi.historyStats(30);
      setStats(s);
    } catch {}
  }, []);

  const loadPage = useCallback(
    async (offset = 0, append = false) => {
      if (append) setLoadingMore(true);
      else setLoading(true);

      try {
        const data = await adminNotificationApi.history(buildQuery(offset));
        setItems((prev) => (append ? [...prev, ...data.items] : data.items));
        setTotal(data.total);
      } catch (err) {
        showToast(
          err?.response?.data?.detail || "Failed to load history.",
          "error"
        );
      } finally {
        setLoading(false);
        setLoadingMore(false);
      }
    },
    [buildQuery, showToast]
  );

  // Reload when filters change
  useEffect(() => {
    if (!isAdmin) {
      navigate("/dashboard", { replace: true });
      return;
    }
    loadStats();
  }, [isAdmin, navigate, loadStats]);

  useEffect(() => {
    setExpandedId(null);
    setSelectedIds(new Set());
    loadPage(0, false);
  }, [statusTab, typeFilter, search, dateFrom, dateTo, readFilter]); // eslint-disable-line

  // Auto-refresh (30s) — pauses when tab is hidden
  useEffect(() => {
    if (!autoRefresh) return;
    let intervalId = null;

    function tick() {
      if (document.visibilityState === "visible") {
        loadPage(0, false);
        loadStats();
      }
    }

    intervalId = setInterval(tick, 30000);
    return () => clearInterval(intervalId);
  }, [autoRefresh, loadPage, loadStats]);

  // Quick filter handler
  function applyQuickFilter(key, preset) {
    if (!key) {
      // Deactivate — reset only the fields the quick filters touched
      setActiveQuick(null);
      setStatusTab("all");
      setTypeFilter("");
      setDateFrom("");
      setDateTo("");
      setReadFilter(null);
      return;
    }
    setActiveQuick(key);
    // Reset all, then apply the preset
    setStatusTab("all");
    setTypeFilter("");
    setDateFrom("");
    setDateTo("");
    setReadFilter(null);

    if (preset.emailStatus) setStatusTab(preset.emailStatus);
    if (preset.type) setTypeFilter(preset.type);
    if (preset.dateFrom) setDateFrom(preset.dateFrom);
    if (preset.dateTo) setDateTo(preset.dateTo);
    if (preset.read !== undefined) setReadFilter(preset.read);
  }

  // ----------------------------------------------------------------
  function toggleSelect(id, checked) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (checked) next.add(id);
      else next.delete(id);
      return next;
    });
  }

  async function handleExport() {
    setExporting(true);
    try {
      const filename = await adminNotificationApi.exportHistory({
        type: typeFilter || undefined,
        emailStatus: statusTab !== "all" ? statusTab : undefined,
        read: readFilter !== null ? readFilter : undefined,
        dateFrom: dateFrom || undefined,
        dateTo: dateTo || undefined,
        search: search || undefined,
      });
      showToast(`Downloaded ${filename}`, "success");
    } catch (err) {
      showToast(
        err?.response?.data?.detail || "Export failed.",
        "error"
      );
    } finally {
      setExporting(false);
    }
  }

  async function handleResend() {
    const ids = Array.from(selectedIds);
    if (ids.length === 0) return;

    if (!confirm(`Re-send ${ids.length} email(s)?`)) return;

    setBusyResend(true);
    try {
      const res = await adminNotificationApi.resendNotifications(ids);
      showToast(
        `Re-sent ${res.resent}/${res.requested} (${res.failed} failed)`,
        res.failed > 0 ? "warning" : "success",
        6000
      );
      setSelectedIds(new Set());
      loadPage(0, false);
      loadStats();
    } catch (err) {
      showToast(
        err?.response?.data?.detail || "Bulk re-send failed.",
        "error"
      );
    } finally {
      setBusyResend(false);
    }
  }

  function clearFilters() {
    setStatusTab("all");
    setTypeFilter("");
    setSearch("");
    setDateFrom("");
    setDateTo("");
  }

  if (!isAdmin) return null;

  const hasMore = items.length < total;

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg-app)" }}>
      <Navbar />

      <main
        className="container"
        style={{
          paddingTop: "var(--space-6)",
          paddingBottom: selectedIds.size > 0 ? 100 : "var(--space-10)",
        }}
      >
        <button
          className="btn btn-ghost btn-sm"
          onClick={() => navigate("/admin/notifications")}
          style={{ paddingLeft: 0, marginBottom: "var(--space-3)" }}
        >
          ← Back to Notification Admin
        </button>

        <div style={{ marginBottom: "var(--space-4)" }}>
          <h1 style={{ marginBottom: 4 }}>Notification History</h1>
          <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
            Every alert sent by the system, with delivery details.
          </p>
        </div>

        {/* Help note */}
        <div className="nh-help-note">
          <span className="nh-help-note-icon" aria-hidden="true">ℹ️</span>
          <div>
            <strong>About email delivery:</strong> Emails are sent via Gmail
            SMTP. College mail filters (especially on{" "}
            <code style={{ fontSize: 11 }}>@raisoni.net</code> addresses) may
            route them to <strong>Spam</strong>, <strong>Promotions</strong>,
            or hold them in <strong>quarantine</strong> — ask recipients to
            check those folders and mark the sender as safe. Failed sends are
            recorded here with the error message.
          </div>
        </div>

        {/* Stats */}
        <NotificationStatsCard stats={stats} />

        {/* Failed-email banner */}
        {stats && stats.failed > 0 && stats.failed >= 5 && (
          <div className="nh-failed-banner">
            <div className="nh-failed-banner-icon" aria-hidden="true">⚠️</div>
            <div className="nh-failed-banner-content">
              <div className="nh-failed-banner-title">
                {stats.failed} email{stats.failed === 1 ? "" : "s"} failed to send
              </div>
              <div className="nh-failed-banner-body">
                This may be a Gmail quota issue, an SMTP outage, or a
                misconfigured recipient. Check the Details sheet in the
                export, or filter to "Failed" to see the error messages.
              </div>
              <div className="nh-failed-banner-actions">
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => setStatusTab("failed")}
                >
                  View failed emails
                </button>
                <button
                  className="btn btn-ghost btn-sm"
                  onClick={() => loadStats()}
                >
                  Refresh stats
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Quick filters */}
        <QuickFilters activeKey={activeQuick} onApply={applyQuickFilter} />

        {/* Status tabs */}
        <div className="nh-tabs">
          {STATUS_TABS.map((t) => (
            <button
              key={t.key}
              className={`nh-tab ${statusTab === t.key ? "is-active" : ""}`}
              onClick={() => setStatusTab(t.key)}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* Toolbar */}
        <div className="nh-toolbar">
          <div style={{ minWidth: 200 }}>
            <label style={labelStyle}>Type</label>
            <select
              className="input"
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
            >
              <option value="">All</option>
              {TYPES.map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
          </div>

          <div style={{ flex: 1, minWidth: 200 }}>
            <label style={labelStyle}>Search</label>
            <input
              type="text"
              className="input"
              placeholder="title, body, recipient…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div>
            <label style={labelStyle}>From</label>
            <input
              type="date"
              className="input"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
            />
          </div>

          <div>
            <label style={labelStyle}>To</label>
            <input
              type="date"
              className="input"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
            />
          </div>

          <button className="btn btn-ghost" onClick={clearFilters}>
            Clear
          </button>

          <button
            className={`nh-auto-refresh ${autoRefresh ? "is-on" : ""}`}
            onClick={() => setAutoRefresh((v) => !v)}
            title={autoRefresh ? "Auto-refresh is ON (every 30s)" : "Auto-refresh is OFF"}
          >
            <span className="nh-auto-refresh-dot" aria-hidden="true" />
            {autoRefresh ? "Live" : "Auto"}
          </button>

          <button
            className="btn btn-secondary"
            onClick={handleExport}
            disabled={exporting || items.length === 0}
            title="Download the current view as Excel"
          >
            {exporting ? (
              <>
                <span className="spinner" /> Exporting…
              </>
            ) : (
              "Export Excel"
            )}
          </button>
        </div>

        {/* Table */}
        {loading ? (
          <Skeleton.TableRows count={5} cols={7} />
        ) : items.length === 0 ? (
          <div className="card nh-empty">
            <div className="nh-empty-icon">📭</div>
            <div className="nh-empty-title">No notifications match these filters</div>
            <div>Try clearing filters or a wider date range.</div>
          </div>
        ) : (
          <div className="nh-table-wrap">
            <table className="nh-table">
              <thead>
                <tr>
                  <th className="nh-checkbox-col"></th>
                  <th>When</th>
                  <th>Recipient</th>
                  <th>Type</th>
                  <th>Priority</th>
                  <th>Email</th>
                  <th>Read</th>
                </tr>
              </thead>
              <tbody>
                {items.map((n) => (
                  <NotificationHistoryRow
                    key={n._id}
                    notification={n}
                    expanded={expandedId === n._id}
                    onToggle={() =>
                      setExpandedId((cur) => (cur === n._id ? null : n._id))
                    }
                    selected={selectedIds.has(n._id)}
                    onSelectChange={(c) => toggleSelect(n._id, c)}
                    onOpenRecipient={() => setRecipientDrawerId(n.user_id)}
                    onResend={() => {
                      setSelectedIds(new Set([n._id]));
                      setTimeout(() => handleResend(), 100);
                    }}
                  />
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Load more */}
        {hasMore && !loading && (
          <div style={{ textAlign: "center", marginTop: "var(--space-4)" }}>
            <button
              className="btn btn-secondary"
              onClick={() => loadPage(items.length, true)}
              disabled={loadingMore}
            >
              {loadingMore ? (
                <><span className="spinner" /> Loading…</>
              ) : (
                `Load more (${total - items.length} remaining)`
              )}
            </button>
          </div>
        )}
      </main>

      {/* Bulk action bar */}
      {selectedIds.size > 0 && (
        <div className="nh-bulk-bar">
          <span className="nh-bulk-count">
            {selectedIds.size} selected
          </span>
          <button
            className="btn btn-ghost btn-sm"
            onClick={() => setSelectedIds(new Set())}
          >
            Clear
          </button>
          <button
            className="btn btn-primary btn-sm"
            onClick={handleResend}
            disabled={busyResend}
          >
            {busyResend ? (
              <><span className="spinner" /> Sending…</>
            ) : (
              `Re-send ${selectedIds.size} email${selectedIds.size === 1 ? "" : "s"}`
            )}
          </button>
        </div>
      )}

      {/* Recipient drawer */}
      {recipientDrawerId && (
        <RecipientDrawer
          userId={recipientDrawerId}
          onClose={() => setRecipientDrawerId(null)}
        />
      )}
    </div>
  );
}

const labelStyle = {
  display: "block",
  fontSize: 12,
  fontWeight: 500,
  marginBottom: 4,
  color: "var(--text-secondary)",
};