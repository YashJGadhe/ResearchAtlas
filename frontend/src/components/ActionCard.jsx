import { useState } from "react";

export default function ActionCard({
  icon,
  title,
  description,
  cta,
  onClick,
  accent = "var(--accent)",
}) {
  const [hover, setHover] = useState(false);

  return (
    <div
      className="card action-card"
      onClick={onClick}
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onClick?.();
        }
      }}
      role="button"
      tabIndex={0}
      style={{
        padding: "var(--space-5)",
        cursor: "pointer",
        borderColor: hover ? accent : "var(--border)",
        boxShadow: hover ? "var(--shadow-md)" : "var(--shadow-sm)",
        transform: hover ? "translateY(-2px)" : "translateY(0)",
        transition: "all 0.15s ease",
        display: "flex",
        flexDirection: "column",
        gap: "var(--space-3)",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <span
          style={{
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center",
            width: 32,
            height: 32,
            borderRadius: 8,
            background: `${accent}15`,
            color: accent,
            fontSize: 16,
          }}
          aria-hidden="true"
        >
          {icon}
        </span>
        <h3 style={{ color: accent, fontSize: 15 }}>{title}</h3>
      </div>

      <p
        style={{
          color: "var(--text-secondary)",
          fontSize: 13,
          lineHeight: 1.55,
          margin: 0,
        }}
      >
        {description}
      </p>

      <div style={{ marginTop: "auto", paddingTop: 4 }}>
        <span
          style={{
            color: accent,
            fontWeight: 500,
            fontSize: 13,
            display: "inline-flex",
            alignItems: "center",
            gap: 4,
          }}
        >
          {cta}
          <span
            style={{
              transform: hover ? "translateX(2px)" : "none",
              transition: "transform 0.15s",
            }}
            aria-hidden="true"
          >
            →
          </span>
        </span>
      </div>
    </div>
  );
}