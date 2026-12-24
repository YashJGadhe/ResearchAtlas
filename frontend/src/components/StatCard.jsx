import { useState } from "react";

export default function StatCard({
  icon,
  label,
  value,
  sub,
  accent = "var(--accent)",
  onClick,
  hint,
}) {
  const [hover, setHover] = useState(false);
  const clickable = typeof onClick === "function";

  return (
    <div
      className="card stat-card"
      onClick={clickable ? onClick : undefined}
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
      onKeyDown={
        clickable
          ? (e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                onClick();
              }
            }
          : undefined
      }
      role={clickable ? "button" : undefined}
      tabIndex={clickable ? 0 : undefined}
      title={hint}
      style={{
        padding: "var(--space-5)",
        position: "relative",
        overflow: "hidden",
        cursor: clickable ? "pointer" : "default",
        borderColor: hover && clickable ? accent : "var(--border)",
        boxShadow: hover && clickable ? "var(--shadow-md)" : "var(--shadow-sm)",
        transform: hover && clickable ? "translateY(-2px)" : "translateY(0)",
        transition: "all 0.15s ease",
        display: "flex",
        flexDirection: "column",
      }}
    >
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: 5,
          height: "100%",
          background: accent,
        }}
      />

      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 6,
          marginBottom: 10,
        }}
      >
        <span style={{ fontSize: 15 }} aria-hidden="true">{icon}</span>
        <span
          style={{
            fontSize: 11,
            fontWeight: 600,
            letterSpacing: "0.04em",
            textTransform: "uppercase",
            color: "var(--text-secondary)",
          }}
        >
          {label}
        </span>
      </div>

      <div
        style={{
          fontSize: 30,
          fontWeight: 700,
          lineHeight: 1.05,
          fontVariantNumeric: "tabular-nums",
        }}
      >
        {value}
      </div>

      {sub && (
        <div
          style={{
            fontSize: 11,
            color: "var(--text-tertiary)",
            marginTop: 8,
          }}
        >
          {sub}
        </div>
      )}
    </div>
  );
}