/**
 * NotificationStatsCard — 30-day delivery stats.
 */

export default function NotificationStatsCard({ stats }) {
  if (!stats) return null;

  return (
    <div className="nh-stats">
      <div className="nh-stat is-info">
        <div className="nh-stat-label">Total (30d)</div>
        <div className="nh-stat-value">{stats.total ?? 0}</div>
        <div className="nh-stat-sub">notifications</div>
      </div>

      <div className="nh-stat is-success">
        <div className="nh-stat-label">Emails sent</div>
        <div className="nh-stat-value">{stats.sent ?? 0}</div>
        <div className="nh-stat-sub">{stats.success_rate ?? 0}% success</div>
      </div>

      <div className="nh-stat is-error">
        <div className="nh-stat-label">Failed</div>
        <div className="nh-stat-value">{stats.failed ?? 0}</div>
        <div className="nh-stat-sub">emails</div>
      </div>

      <div className="nh-stat is-warning">
        <div className="nh-stat-label">Skipped</div>
        <div className="nh-stat-value">{stats.skipped ?? 0}</div>
        <div className="nh-stat-sub">no email</div>
      </div>

      <div className="nh-stat is-info">
        <div className="nh-stat-label">Read</div>
        <div className="nh-stat-value">{stats.read ?? 0}</div>
        <div className="nh-stat-sub">{stats.read_rate ?? 0}% read rate</div>
      </div>

      {stats.legacy > 0 && (
        <div className="nh-stat">
          <div className="nh-stat-label">Legacy</div>
          <div className="nh-stat-value">{stats.legacy}</div>
          <div className="nh-stat-sub">pre-audit records</div>
        </div>
      )}
    </div>
  );
}