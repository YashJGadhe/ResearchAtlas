/**
 * LoadingButton — a button that disables itself and shows a spinner
 * while an async onClick is running.
 *
 * Usage:
 *   <LoadingButton
 *     className="btn btn-primary"
 *     onClick={async () => { await doStuff(); }}
 *   >
 *     Fetch Papers
 *   </LoadingButton>
 */

import { useState } from "react";

export default function LoadingButton({
  children,
  onClick,
  className = "btn btn-primary",
  disabled = false,
  loadingText,
  style,
  ...rest
}) {
  const [loading, setLoading] = useState(false);

  async function handleClick(e) {
    if (loading || disabled) return;
    setLoading(true);
    try {
      if (onClick) await onClick(e);
    } finally {
      setLoading(false);
    }
  }

  return (
    <button
      type="button"
      className={className}
      onClick={handleClick}
      disabled={loading || disabled}
      style={{ position: "relative", ...style }}
      {...rest}
    >
      {loading && <span className="spinner" aria-hidden="true" />}
      <span>{loading && loadingText ? loadingText : children}</span>
    </button>
  );
}