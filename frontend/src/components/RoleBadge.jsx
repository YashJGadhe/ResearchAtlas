export default function RoleBadge({ role }) {
  const isAdmin = role === "admin";
  return (
    <span
      className="badge"
      style={{
        background: isAdmin ? "#DBEAFE" : "var(--bg-subtle)",
        color: isAdmin ? "#1E40AF" : "var(--text-secondary)",
      }}
    >
      {role}
    </span>
  );
}