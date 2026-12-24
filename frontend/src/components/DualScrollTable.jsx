/**
 * DualScrollTable — wraps a table with synchronized top + bottom
 * horizontal scrollbars.
 *
 * Why: browsers only render a horizontal scrollbar at the bottom.
 * For long tables with many columns, the top bar is a big usability win.
 *
 * Usage:
 *   <DualScrollTable>
 *     <table>...</table>
 *   </DualScrollTable>
 */

import { useEffect, useRef, useState } from "react";

export default function DualScrollTable({ children }) {
  const topRef = useRef(null);
  const bottomRef = useRef(null);
  const innerRef = useRef(null);

  const [overflows, setOverflows] = useState(false);
  const [contentWidth, setContentWidth] = useState(0);

  // Detect overflow and measure content width whenever children change
  useEffect(() => {
    function measure() {
      const inner = innerRef.current;
      const bottom = bottomRef.current;
      if (!inner || !bottom) return;

      const scrollWidth = inner.scrollWidth;
      const clientWidth = bottom.clientWidth;

      setContentWidth(scrollWidth);
      setOverflows(scrollWidth > clientWidth + 1);
    }

    measure();

    // Re-measure on window resize
    window.addEventListener("resize", measure);

    // Re-measure if content changes (e.g. columns toggled)
    const observer = new ResizeObserver(measure);
    if (innerRef.current) observer.observe(innerRef.current);

    return () => {
      window.removeEventListener("resize", measure);
      observer.disconnect();
    };
  }, [children]);

  // Sync top scrollbar → bottom table
  function onTopScroll(e) {
    if (bottomRef.current) {
      bottomRef.current.scrollLeft = e.currentTarget.scrollLeft;
    }
  }

  // Sync bottom table → top scrollbar
  function onBottomScroll(e) {
    if (topRef.current) {
      topRef.current.scrollLeft = e.currentTarget.scrollLeft;
    }
  }

  return (
    <div className="dual-scroll-table">
      {/* Top scrollbar — visible only when the table overflows */}
      {overflows && (
        <div
          ref={topRef}
          className="dual-scroll-table-top"
          onScroll={onTopScroll}
          aria-hidden="true"
        >
          <div style={{ width: contentWidth, height: 1 }} />
        </div>
      )}

      {/* The actual table — its own horizontal scrollbar serves as the bottom bar */}
      <div
        ref={bottomRef}
        className="dual-scroll-table-bottom table-scroll"
        onScroll={onBottomScroll}
      >
        <div ref={innerRef}>{children}</div>
      </div>
    </div>
  );
}