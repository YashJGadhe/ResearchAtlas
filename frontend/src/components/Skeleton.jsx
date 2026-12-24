/**
 * Skeleton — placeholder loading states.
 *
 * Primitives:
 *   <Skeleton width={200} height={16} />
 *   <Skeleton.Text lines={3} />
 *   <Skeleton.Avatar size={40} />
 *   <Skeleton.Card height={140} />
 *   <Skeleton.TableRow cols={8} />
 *
 * Composition:
 *   <Skeleton.DashboardCards count={4} />
 *   <Skeleton.TableRows count={5} cols={8} />
 */

import "../styles/skeleton.css";

// ---------------------------------------------------------------------------
// Base
// ---------------------------------------------------------------------------
function SkeletonBase({
  width = "100%",
  height = 14,
  radius = 4,
  style = {},
}) {
  return (
    <span
      className="skeleton"
      style={{
        width: typeof width === "number" ? `${width}px` : width,
        height: typeof height === "number" ? `${height}px` : height,
        borderRadius: radius,
        ...style,
      }}
    />
  );
}

// ---------------------------------------------------------------------------
// Text block (multiple stacked lines)
// ---------------------------------------------------------------------------
function TextSkeleton({ lines = 3, width = "100%" }) {
  return (
    <div style={{ width }}>
      {Array.from({ length: lines }).map((_, i) => (
        <div
          key={i}
          className="skeleton skeleton-text"
          style={{ width: i === lines - 1 ? "55%" : "100%" }}
        />
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Avatar circle
// ---------------------------------------------------------------------------
function AvatarSkeleton({ size = 40 }) {
  return (
    <span
      className="skeleton skeleton-avatar"
      style={{ width: size, height: size }}
    />
  );
}

// ---------------------------------------------------------------------------
// Card placeholder
// ---------------------------------------------------------------------------
function CardSkeleton({ height = 120, lines = 2, showAvatar = false }) {
  return (
    <div className="skeleton-card" style={{ minHeight: height }}>
      <div className="row" style={{ gap: "var(--space-3)" }}>
        {showAvatar && <AvatarSkeleton size={40} />}
        <div style={{ flex: 1 }}>
          <SkeletonBase width="65%" height={16} style={{ marginBottom: 10 }} />
          <TextSkeleton lines={lines} />
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Table row placeholder
// ---------------------------------------------------------------------------
function TableRowSkeleton({ cols = 8 }) {
  return (
    <div className="skeleton-row">
      {Array.from({ length: cols }).map((_, i) => (
        <SkeletonBase
          key={i}
          width={i === 0 ? 32 : `${60 + (i % 3) * 20}px`}
          height={12}
          style={{ flex: i === 0 ? "0 0 32px" : "1 1 auto" }}
        />
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Composed: N table rows
// ---------------------------------------------------------------------------
function TableRowsSkeleton({ count = 5, cols = 8 }) {
  return (
    <>
      {Array.from({ length: count }).map((_, i) => (
        <TableRowSkeleton key={i} cols={cols} />
      ))}
    </>
  );
}

// ---------------------------------------------------------------------------
// Composed: dashboard summary cards
// ---------------------------------------------------------------------------
function DashboardCardsSkeleton({ count = 4 }) {
  return (
    <div className="grid grid-4">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="skeleton-card" style={{ height: 110 }}>
          <SkeletonBase width="55%" height={12} style={{ marginBottom: 12 }} />
          <SkeletonBase width="40%" height={28} style={{ marginBottom: 10 }} />
          <SkeletonBase width="70%" height={10} />
        </div>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Composed: paper / faculty list cards
// ---------------------------------------------------------------------------
function PaperListSkeleton({ count = 5 }) {
  return (
    <div className="stack">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="skeleton-card" style={{ minHeight: 96 }}>
          <SkeletonBase width="55%" height={16} style={{ marginBottom: 12 }} />
          <SkeletonBase width="85%" height={11} style={{ marginBottom: 6 }} />
          <SkeletonBase width="40%" height={11} />
        </div>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Public API — Skeleton + nested sub-components
// ---------------------------------------------------------------------------
const Skeleton = Object.assign(SkeletonBase, {
  Text: TextSkeleton,
  Avatar: AvatarSkeleton,
  Card: CardSkeleton,
  TableRow: TableRowSkeleton,
  TableRows: TableRowsSkeleton,
  DashboardCards: DashboardCardsSkeleton,
  PaperList: PaperListSkeleton,
});

export default Skeleton;