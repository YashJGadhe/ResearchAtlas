/**
 * NotificationTab — pill-style tab switcher with optional count badge.
 */

export default function NotificationTab({
  tabs,
  active,
  onChange,
}) {
  return (
    <div className="notif-tabs" role="tablist">
      {tabs.map((t) => {
        const isActive = t.key === active;
        return (
          <button
            key={t.key}
            type="button"
            role="tab"
            aria-selected={isActive}
            className={`notif-tab ${isActive ? "is-active" : ""}`}
            onClick={() => onChange(t.key)}
          >
            <span>{t.label}</span>
            {typeof t.count === "number" && t.count > 0 && (
              <span className="notif-tab-count">{t.count}</span>
            )}
          </button>
        );
      })}
    </div>
  );
}