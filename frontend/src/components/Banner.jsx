/**
 * Banner — inline notification strip.
 *
 * Variants: warning | info | success | error
 * Usage:
 *   <Banner variant="warning" title="..." action={{ label, onClick }} />
 */

const VARIANTS = {
  warning: { bg: "#FFFBEB", border: "#FDE68A", title: "#B45309", body: "#92400E", icon: "⚠" },
  info:    { bg: "#EFF6FF", border: "#BFDBFE", title: "#1E40AF", body: "#1E3A8A", icon: "ℹ" },
  success: { bg: "#ECFDF5", border: "#A7F3D0", title: "#047857", body: "#065F46", icon: "✓" },
  error:   { bg: "#FEF2F2", border: "#FECACA", title: "#B91C1C", body: "#991B1B", icon: "⚠" },
};

export default function Banner({
  variant = "info",
  icon,
  title,
  children,
  action,
  style,
}) {
  const v = VARIANTS[variant] || VARIANTS.info;
  const displayIcon = icon ?? v.icon;

  return (
    <div
      className="card banner"
      style={{
        padding: "14px 18px",
        background: v.bg,
        border: `1px solid ${v.border}`,
        display: "flex",
        alignItems: "center",
        gap: 12,
        ...style,
      }}
    >
      {displayIcon && (
        <span aria-hidden="true" style={{ fontSize: 20, flexShrink: 0 }}>
          {displayIcon}
        </span>
      )}

      <div style={{ flex: 1, minWidth: 0 }}>
        {title && (
          <div
            style={{
              fontWeight: 600,
              fontSize: 13,
              color: v.title,
              marginBottom: children ? 3 : 0,
            }}
          >
            {title}
          </div>
        )}
        {children && (
          <div
            style={{
              fontSize: 12,
              color: v.body,
              lineHeight: 1.5,
            }}
          >
            {children}
          </div>
        )}
      </div>

      {action && (
        <button
          type="button"
          onClick={action.onClick}
          style={{
            padding: "6px 12px",
            background: v.title,
            color: "#fff",
            border: "none",
            borderRadius: "var(--radius)",
            fontSize: 12,
            fontWeight: 500,
            cursor: "pointer",
            whiteSpace: "nowrap",
          }}
        >
          {action.label}
        </button>
      )}
    </div>
  );
}