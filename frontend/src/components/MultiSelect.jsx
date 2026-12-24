import { useEffect, useRef, useState } from "react";

/**
 * Lightweight multi-select dropdown.
 * Props:
 *   label       — label text
 *   options     — [{ value, label }]
 *   value       — array of selected values
 *   onChange    — (newArray) => void
 *   placeholder — shown when nothing is selected
 *   width       — optional px width
 */
export default function MultiSelect({
  label,
  options,
  value = [],
  onChange,
  placeholder = "All",
  width,
}) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  // close on outside click
  useEffect(() => {
    function onDocClick(e) {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    }
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  function toggle(optValue) {
    const has = value.includes(optValue);
    const next = has
      ? value.filter((v) => v !== optValue)
      : [...value, optValue];
    onChange(next);
  }

  function clearAll() {
    onChange([]);
  }

  const summary =
    value.length === 0
      ? placeholder
      : value.length <= 2
        ? value.join(", ")
        : `${value.slice(0, 2).join(", ")} +${value.length - 2}`;

  return (
    <div ref={ref} style={{ position: "relative", width }}>
      {label && (
        <label
          style={{
            display: "block",
            fontSize: 12,
            fontWeight: 500,
            marginBottom: 4,
            color: "var(--text-secondary)",
          }}
        >
          {label}
        </label>
      )}

      <button
        type="button"
        className="input"
        onClick={() => setOpen((v) => !v)}
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 6,
          cursor: "pointer",
          textAlign: "left",
          color: value.length === 0 ? "var(--text-primary)" : "var(--text-primary)",
          background: "var(--bg-surface)",
        }}
      >
        <span
          style={{
            overflow: "hidden",
            textOverflow: "ellipsis",
            whiteSpace: "nowrap",
            flex: 1,
          }}
        >
          {summary}
        </span>
        <span style={{ fontSize: 10, color: "var(--text-tertiary)" }}>
          {value.length > 0 ? `${value.length}▾` : "▾"}
        </span>
      </button>

      {open && (
        <div
          style={{
            position: "absolute",
            top: "calc(100% + 4px)",
            left: 0,
            right: 0,
            maxHeight: 280,
            overflowY: "auto",
            background: "var(--bg-surface)",
            border: "1px solid var(--border)",
            borderRadius: "var(--radius)",
            boxShadow: "var(--shadow-lg)",
            zIndex: 200,
            padding: "6px 0",
          }}
        >
          {/* Header with clear */}
          <div
            className="row"
            style={{
              padding: "6px 12px",
              borderBottom: "1px solid var(--border)",
              fontSize: 11,
            }}
          >
            <span style={{ color: "var(--text-tertiary)" }}>
              {value.length} selected
            </span>
            <div className="spacer" />
            {value.length > 0 && (
              <button
                type="button"
                onClick={clearAll}
                style={{
                  background: "none",
                  border: "none",
                  color: "var(--accent)",
                  cursor: "pointer",
                  fontSize: 11,
                  padding: 0,
                }}
              >
                Clear
              </button>
            )}
          </div>

          {options.length === 0 ? (
            <div
              style={{
                padding: "12px",
                fontSize: 12,
                color: "var(--text-tertiary)",
                textAlign: "center",
              }}
            >
              No options
            </div>
          ) : (
            options.map((opt) => {
              const checked = value.includes(opt.value);
              return (
                <label
                  key={opt.value}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    padding: "8px 12px",
                    fontSize: 13,
                    cursor: "pointer",
                    background: checked ? "var(--accent-subtle)" : "transparent",
                  }}
                  onMouseEnter={(e) => {
                    if (!checked) e.currentTarget.style.background = "var(--bg-subtle)";
                  }}
                  onMouseLeave={(e) => {
                    if (!checked) e.currentTarget.style.background = "transparent";
                  }}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggle(opt.value)}
                  />
                  <span>{opt.label}</span>
                </label>
              );
            })
          )}
        </div>
      )}
    </div>
  );
}