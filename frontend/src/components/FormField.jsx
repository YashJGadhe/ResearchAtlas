/**
 * FormField — consistent label + input + error/hint block.
 *
 * Usage:
 *   <FormField label="Email" error={emailErr} hint="Must be @raisoni.net">
 *     <input className="input" ... />
 *   </FormField>
 */

export default function FormField({
  label,
  htmlFor,
  error,
  hint,
  children,
  style,
}) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6, ...style }}>
      {label && (
        <label
          htmlFor={htmlFor}
          style={{
            fontSize: 13,
            fontWeight: 500,
            color: "var(--text-primary)",
          }}
        >
          {label}
        </label>
      )}

      {children}

      {error ? (
        <p
          role="alert"
          style={{
            fontSize: 12,
            color: "#B91C1C",
            margin: 0,
            display: "flex",
            alignItems: "center",
            gap: 4,
          }}
        >
          <span aria-hidden="true">⚠</span> {error}
        </p>
      ) : hint ? (
        <p
          style={{
            fontSize: 12,
            color: "var(--text-tertiary)",
            margin: 0,
          }}
        >
          {hint}
        </p>
      ) : null}
    </div>
  );
}