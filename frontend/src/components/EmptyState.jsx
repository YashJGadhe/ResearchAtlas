/**
 * EmptyState — a consistent empty-state block.
 *
 * Usage:
 *   <EmptyState
 *     icon="📄"
 *     title="No papers yet"
 *     description="Fetch papers for this faculty to get started."
 *     action={<LoadingButton onClick={...}>Fetch papers</LoadingButton>}
 *   />
 */

export default function EmptyState({
  icon = "📭",
  title = "Nothing here yet",
  description = "",
  action = null,
  compact = false,
}) {
  return (
    <div
      style={{
        padding: compact ? "var(--space-6)" : "var(--space-10)",
        textAlign: "center",
        color: "var(--text-secondary)",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: "var(--space-3)",
      }}
    >
      <div
        aria-hidden="true"
        style={{
          fontSize: compact ? 28 : 40,
          lineHeight: 1,
          marginBottom: "var(--space-2)",
        }}
      >
        {icon}
      </div>
      <div
        style={{
          fontSize: 15,
          fontWeight: 600,
          color: "var(--text-primary)",
        }}
      >
        {title}
      </div>
      {description && (
        <p
          style={{
            fontSize: 13,
            color: "var(--text-secondary)",
            maxWidth: 420,
            margin: 0,
          }}
        >
          {description}
        </p>
      )}
      {action && <div style={{ marginTop: "var(--space-2)" }}>{action}</div>}
    </div>
  );
}