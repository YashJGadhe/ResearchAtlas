/**
 * FiltersDrawer — bottom-sheet drawer on mobile for filters.
 *
 * Children should be the filter grid. This component handles:
 *   - open/close animation
 *   - backdrop
 *   - body scroll lock while open
 *   - Escape key to close
 */

import { useEffect } from "react";

export default function FiltersDrawer({
  open,
  onClose,
  onClear,
  activeCount,
  children,
}) {
  // Lock body scroll while open
  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, [open]);

  // Close on Escape
  useEffect(() => {
    if (!open) return;
    function onKey(e) {
      if (e.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <>
      <div className="filters-drawer-backdrop" onClick={onClose} />

      <div
        className="filters-drawer"
        role="dialog"
        aria-modal="true"
        aria-label="Filters"
      >
        <div className="filters-drawer-header">
          <h3 style={{ fontSize: 16, margin: 0 }}>
            Filters
            {activeCount > 0 && (
              <span
                className="badge badge-neutral"
                style={{ marginLeft: 8 }}
              >
                {activeCount} active
              </span>
            )}
          </h3>
          <button
            onClick={onClose}
            aria-label="Close"
            style={{
              background: "transparent",
              border: "none",
              fontSize: 22,
              lineHeight: 1,
              color: "var(--text-secondary)",
              cursor: "pointer",
              padding: 4,
            }}
          >
            ×
          </button>
        </div>

        <div className="filters-drawer-body">{children}</div>

        <div className="filters-drawer-footer">
          <button
            className="btn btn-secondary"
            onClick={onClear}
            disabled={activeCount === 0}
          >
            Clear all
          </button>
          <button className="btn btn-primary" onClick={onClose}>
            Show results
          </button>
        </div>
      </div>
    </>
  );
}