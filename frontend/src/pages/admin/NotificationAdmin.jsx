/**
 * /admin/notifications — Quota + Scheduler dashboard.
 *
 * Cards:
 *   1. Quota usage (ORCID/Scopus/GS/WoS) with progress bars
 *   2. Scheduler status — next run times + manual trigger buttons
 *   3. System stats — totals, unread, emails sent, top types
 */

import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import Navbar from "../../components/Navbar.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../components/Toast.jsx";
import { adminNotificationApi } from "../../api/adminNotificationApi.js";
import Skeleton from "../../components/Skeleton.jsx";
import LoadingButton from "../../components/LoadingButton.jsx";
import "../../styles/admin-notifications.css";

const SOURCE_LABELS = {
  orcid: "ORCID",
  scopus: "Scopus",
  google_scholar: "Google Scholar",
  wos: "Web of Science",
};

const SOURCE_COLORS = {
  orcid: "#16A34A",
  scopus: "#2563EB",
  google_scholar: "#7C3AED",
  wos: "#D97706",
};

export default function NotificationAdmin() {
  const navigate = useNavigate();
  const { user, viewMode } = useAuth();
  const { showToast } = useToast();

  const isAdmin = user?.role === "admin" && viewMode !== "faculty";

  const [loading, setLoading] = useState(true);
  const [quota, setQuota] = useState(null);
  const [scheduler, setScheduler] = useState(null);
  const [stats, setStats] = useState(null);
  const [lastScan, setLastScan] = useState(null);
  const [scanBusy, setScanBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [q, s, st] = await Promise.all([
        adminNotificationApi.quota(),
        adminNotificationApi.schedulerStatus().catch(() => null),
        adminNotificationApi.stats().catch(() => null),
      ]);
      setQuota(q);
      setScheduler(s);
      setStats(st);
    } catch (err) {
      showToast(
        err?.response?.data?.detail || "Failed to load admin data.",
        "error"
      );
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    if (!isAdmin) {
      navigate("/dashboard", { replace: true });
      return;
    }
    load();
  }, [isAdmin, navigate, load]);

  async function handleScan(sources) {
    setScanBusy(true);
    setLastScan(null);
    showToast(
      `Scanning ${sources.join(", ")}… this may take a moment.`,
      "info",
      5000
    );
    try {
      const res = await adminNotificationApi.triggerScan({ sources });
      setLastScan(res.result);
      const newCount = res.result?.new_total ?? res.result?.new ?? 0;
      const notified = res.result?.notified_total ?? res.result?.notified ?? 0;
      showToast(
        `✅ Scan complete — ${newCount} new, ${notified} notified`,
        "success",
        6000
      );
      // Refresh quota after scan
      const q = await adminNotificationApi.quota();
      setQuota(q);
    } catch (err) {
      showToast(
        err?.response?.data?.detail || "Scan failed.",
        "error"
      );
    } finally {
      setScanBusy(false);
    }
  }

  async function handleReset(source) {
    if (!confirm(`Reset quota counter for ${source || "all sources"}?`)) return;
    try {
      await adminNotificationApi.resetQuota(source);
      showToast(`Quota reset for ${source || "all sources"}`, "success");
      const q = await adminNotificationApi.quota();
      setQuota(q);
    } catch (err) {
      showToast(err?.response?.data?.detail || "Reset failed.", "error");
    }
  }

  if (!isAdmin) return null;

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
        <div
          style={{
            marginBottom: "var(--space-5)",
            display: "flex",
            alignItems: "flex-start",
            justifyContent: "space-between",
            gap: "var(--space-4)",
            flexWrap: "wrap",
          }}
        >
          <div>
            <h1 style={{ marginBottom: 4 }}>Notification Admin</h1>
            <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
              Quota tracking, scan control, and audit trail.
            </p>
          </div>
          <button
            className="btn btn-secondary"
            onClick={() => navigate("/admin/notifications/history")}
          >
            View history →
          </button>
        </div>

        {loading ? (
          <div className="stack">
            <Skeleton.Card height={180} />
            <Skeleton.Card height={180} />
            <Skeleton.Card height={140} />
          </div>
        ) : (
          <div className="stack">
            {/* ============ CARD 1: Quota ============ */}
            <section className="card" style={{ padding: "var(--space-5)" }}>
              <div className="row" style={{ marginBottom: "var(--space-4)" }}>
                <h2 style={{ fontSize: 16, margin: 0 }}>API Quota</h2>
                <div className="spacer" />
                <button
                  className="btn btn-ghost btn-sm"
                  onClick={() => handleReset(null)}
                  title="Reset all counters (dev)"
                >
                  Reset all
                </button>
              </div>

              <div className="quota-grid">
                {(quota?.sources || []).map((s) => (
                  <QuotaCard
                    key={s.source}
                    quota={s}
                    onReset={() => handleReset(s.source)}
                  />
                ))}
              </div>
            </section>

            {/* ============ CARD 2: Scheduler + Scan ============ */}
            <section className="card" style={{ padding: "var(--space-5)" }}>
              <div className="row" style={{ marginBottom: "var(--space-4)" }}>
                <h2 style={{ fontSize: 16, margin: 0 }}>Scheduler</h2>
                <div className="spacer" />
                {scheduler?.enabled ? (
                  <span className="badge badge-success">● Enabled</span>
                ) : (
                  <span className="badge badge-warning">● Disabled</span>
                )}
              </div>

              {/* Next runs */}
              {scheduler?.jobs?.length > 0 ? (
                <div className="scheduler-jobs">
                  {scheduler.jobs.map((j) => (
                    <div key={j.id} className="scheduler-job">
                      <div>
                        <div className="scheduler-job-name">{j.name}</div>
                        <div className="scheduler-job-cron">{j.trigger}</div>
                      </div>
                      <div className="scheduler-job-next">
                        {j.next_run_time
                          ? `in ${formatDuration(j.next_run_time)}`
                          : "—"}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p
                  style={{
                    color: "var(--text-secondary)",
                    fontSize: 13,
                    margin: 0,
                  }}
                >
                  Scheduler not running. Check server logs.
                </p>
              )}

              {/* Manual scan */}
              <div
                style={{
                  marginTop: "var(--space-5)",
                  paddingTop: "var(--space-4)",
                  borderTop: "1px solid var(--border)",
                }}
              >
                <h3
                  style={{
                    fontSize: 13,
                    textTransform: "uppercase",
                    letterSpacing: "0.04em",
                    color: "var(--text-secondary)",
                    marginBottom: "var(--space-3)",
                  }}
                >
                  Run scan now
                </h3>
                <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
                  <LoadingButton
                    className="btn btn-secondary"
                    onClick={() => handleScan(["orcid", "scopus"])}
                    disabled={scanBusy}
                    loadingText="Scanning…"
                  >
                    Daily scan (ORCID + Scopus)
                  </LoadingButton>

                  <LoadingButton
                    className="btn btn-secondary"
                    onClick={() => handleScan(["wos"])}
                    disabled={scanBusy}
                    loadingText="Scanning…"
                  >
                    Weekly scan (WoS)
                  </LoadingButton>

                  <LoadingButton
                    className="btn btn-secondary"
                    onClick={() => handleScan(["google_scholar"])}
                    disabled={scanBusy}
                    loadingText="Scanning…"
                    title="Costs ~65 SerpAPI calls. Free tier: 100/month."
                  >
                    Monthly scan (Google Scholar)
                  </LoadingButton>

                  <LoadingButton
                    className="btn btn-primary"
                    onClick={() =>
                      handleScan(["orcid", "scopus", "google_scholar", "wos"])
                    }
                    disabled={scanBusy}
                    loadingText="Scanning…"
                    title="Runs all sources. Consumes SerpAPI + WoS quota — use sparingly."
                  >
                    Scan all sources
                  </LoadingButton>
                </div>

                {lastScan && (
                  <div className="scan-result">
                    <div className="scan-result-row">
                      <span>Faculty scanned</span>
                      <strong>
                        {lastScan.faculty_scanned ?? lastScan.faculty_name ?? "1"}
                      </strong>
                    </div>
                    <div className="scan-result-row">
                      <span>New papers detected</span>
                      <strong>{lastScan.new_total ?? lastScan.new ?? 0}</strong>
                    </div>
                    <div className="scan-result-row">
                      <span>Notifications sent</span>
                      <strong>
                        {lastScan.notified_total ?? lastScan.notified ?? 0}
                      </strong>
                    </div>
                    <div className="scan-result-row">
                      <span>Finished</span>
                      <strong>
                        {lastScan.finished_at
                          ? new Date(lastScan.finished_at).toLocaleTimeString()
                          : "just now"}
                      </strong>
                    </div>
                  </div>
                )}
              </div>
            </section>

            {/* ============ CARD 3: Stats ============ */}
            {stats && (
              <section className="card" style={{ padding: "var(--space-5)" }}>
                <h2 style={{ fontSize: 16, marginBottom: "var(--space-4)" }}>
                  Notification Stats
                </h2>
                <div className="stats-grid">
                  <StatBox label="Total" value={stats.total} />
                  <StatBox label="Unread" value={stats.unread} accent="#2563EB" />
                  <StatBox
                    label="Last 24h"
                    value={stats.last_24h}
                    accent="#7C3AED"
                  />
                  <StatBox
                    label="Emails sent"
                    value={stats.emails_sent}
                    accent="#059669"
                  />
                </div>

                {stats.by_type?.length > 0 && (
                  <div style={{ marginTop: "var(--space-5)" }}>
                    <h3
                      style={{
                        fontSize: 12,
                        textTransform: "uppercase",
                        letterSpacing: "0.04em",
                        color: "var(--text-secondary)",
                        marginBottom: "var(--space-3)",
                      }}
                    >
                      By type
                    </h3>
                    <div className="type-breakdown">
                      {stats.by_type.map((t) => (
                        <div key={t.type} className="type-row">
                          <span className="type-name">{t.type}</span>
                          <span className="type-count">{t.count}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </section>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------
function QuotaCard({ quota, onReset }) {
  const pct = quota.cap > 0 ? (quota.used / quota.cap) * 100 : 0;
  const color = SOURCE_COLORS[quota.source] || "var(--accent)";
  const isNear = pct >= 80;
  const isBlocked = quota.blocked;

  return (
    <div className="quota-card">
      <div className="quota-card-header">
        <div>
          <div className="quota-card-label">
            {SOURCE_LABELS[quota.source] || quota.source}
          </div>
          <div className="quota-card-period">
            {quota.period === "day" ? "Daily" : "Weekly"} · resets{" "}
            {quota.period === "day" ? "midnight UTC" : "Mon 00:00 UTC"}
          </div>
        </div>
        {isBlocked ? (
          <span className="badge badge-error">Blocked</span>
        ) : isNear ? (
          <span className="badge badge-warning">Near limit</span>
        ) : null}
      </div>

      <div className="quota-bar">
        <div
          className="quota-bar-fill"
          style={{
            width: `${Math.min(100, pct)}%`,
            background: color,
          }}
        />
      </div>

      <div className="quota-card-footer">
        <span>
          <strong>{quota.used}</strong> / {quota.cap} used
        </span>
        <span className="quota-remaining">{quota.remaining} left</span>
      </div>

      <button
        className="quota-reset"
        onClick={onReset}
        title="Reset counter"
      >
        Reset
      </button>
    </div>
  );
}

function StatBox({ label, value, accent = "var(--text-primary)" }) {
  return (
    <div className="stat-box">
      <div className="stat-box-label">{label}</div>
      <div className="stat-box-value" style={{ color: accent }}>
        {value ?? 0}
      </div>
    </div>
  );
}

function formatDuration(isoString) {
  try {
    const t = new Date(isoString).getTime();
    const diff = Math.max(0, t - Date.now());
    const h = Math.floor(diff / (1000 * 60 * 60));
    const m = Math.floor((diff / (1000 * 60)) % 60);
    if (h > 0) return `${h}h ${m}m`;
    return `${m}m`;
  } catch {
    return "—";
  }
}