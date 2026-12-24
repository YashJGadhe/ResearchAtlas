import { useEffect, useState, useCallback, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../components/Toast.jsx";
import { userApi } from "../api/userApi.js";
import UserCardMobile from "../components/UserCardMobile.jsx";
import DeletedUserCardMobile from "../components/DeletedUserCardMobile.jsx";
import RoleBadge from "../components/RoleBadge.jsx";

export default function Users() {
  const { user, viewMode } = useAuth(); 
  const { showToast } = useToast();
  const navigate = useNavigate();

  const isAdmin = user?.role === "admin" && viewMode !== "faculty";

  const [tab, setTab] = useState("active");
  const [users, setUsers] = useState([]);
  const [deleted, setDeleted] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(null);
  const [confirmDelete, setConfirmDelete] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [a, d] = await Promise.all([
        userApi.list(),
        userApi.listDeleted().catch(() => ({ items: [] })),
      ]);
      setUsers(a.items || []);
      setDeleted(d.items || []);
    } catch (err) {
      showToast(err?.response?.data?.detail || "Failed to load users.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  // ---- Derived: does the service admin exist? ----
  const hasServiceAdmin = useMemo(
    () => users.some((u) => u.is_service_account),
    [users]
  );

  // ---- Create Service Admin ----
  async function handleCreateServiceAdmin() {
    try {
      const res = await userApi.createServiceAdmin();
      if (res.created) {
        showToast(
          `Service admin created. Temporary password: ${res.temporary_password}`,
          "success",
          15000
        );
      } else {
        showToast(res.message, "info");
      }
      await load();
    } catch (err) {
      showToast(
        err?.response?.data?.detail || "Failed to create service admin.",
        "error"
      );
    }
  }

  useEffect(() => {
    if (!isAdmin) {
      navigate("/dashboard");
      return;
    }
    load();
  }, [isAdmin, navigate, load]);

  async function handleDelete(u) {
    try {
      await userApi.remove(u.id);
      showToast(`"${u.email}" moved to Deleted`, "success");
      setConfirmDelete(null);
      await load();
    } catch (err) {
      showToast(err?.response?.data?.detail || "Delete failed.", "error");
    }
  }

  async function handleRestore(u) {
    try {
      await userApi.restore(u.id);
      showToast(`"${u.email}" restored`, "success");
      await load();
    } catch (err) {
      showToast(err?.response?.data?.detail || "Restore failed.", "error");
    }
  }

  async function handleToggleActive(u) {
    try {
      await userApi.update(u.id, { is_active: !u.is_active });
      showToast(
        `"${u.email}" ${u.is_active ? "deactivated" : "activated"}`,
        "success"
      );
      await load();
    } catch (err) {
      showToast(err?.response?.data?.detail || "Update failed.", "error");
    }
  }

  if (!isAdmin) {
    navigate("/dashboard", { replace: true });
    return null;
  }

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg-app)" }}>
      <Navbar />

      <main
        className="container"
        style={{
          paddingTop: "var(--space-6)",
          paddingBottom: "var(--space-10)",
        }}
      >
        <div className="row users-header" style={{ marginBottom: "var(--space-5)" }}>
          <div>
            <h1 style={{ marginBottom: 4 }}>User Management</h1>
            <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
              Manage who can access Research Atlas and what they can do.
            </p>
          </div>
          <div className="spacer" />
          {!hasServiceAdmin && (
            <button
              className="btn btn-secondary btn-sm"
              onClick={handleCreateServiceAdmin}
              title="Create the CSE service admin account for handovers"
            >
              Create Service Admin
            </button>
          )}
          <button
            className="btn btn-primary btn-sm"
            onClick={() => navigate("/register")}
          >
            + Add user
          </button>
        </div>

        {/* Tabs */}
        <div
          className="row"
          style={{
            gap: 4,
            marginBottom: "var(--space-4)",
            borderBottom: "1px solid var(--border)",
          }}
        >
          <TabButton
            active={tab === "active"}
            onClick={() => setTab("active")}
            label="Active"
            count={users.length}
          />
          <TabButton
            active={tab === "deleted"}
            onClick={() => setTab("deleted")}
            label="Deleted"
            count={deleted.length}
          />
        </div>

        {loading ? (
          <div
            className="card"
            style={{ padding: "var(--space-10)", textAlign: "center" }}
          >
            <div
              className="spinner"
              style={{ color: "var(--accent)", margin: "0 auto 12px" }}
            />
            Loading…
          </div>
        ) : tab === "active" ? (
          <UsersTable
            users={users}
            currentUserId={user.id}
            onEdit={(u) => setEditing(u)}
            onDelete={(u) => setConfirmDelete(u)}
            onToggleActive={handleToggleActive}
          />
        ) : (
          <DeletedUsersTable users={deleted} onRestore={handleRestore} />
        )}
      </main>

      {editing && (
        <EditUserModal
          user={editing}
          currentUserId={user.id}
          onClose={() => setEditing(null)}
          onSaved={async () => {
            setEditing(null);
            await load();
          }}
        />
      )}

      {confirmDelete && (
        <ConfirmDeleteModal
          user={confirmDelete}
          onCancel={() => setConfirmDelete(null)}
          onConfirm={() => handleDelete(confirmDelete)}
        />
      )}
    </div>
  );
}

// ============================================================================
function TabButton({ active, onClick, label, count }) {
  return (
    <button
      onClick={onClick}
      style={{
        background: "transparent",
        border: "none",
        padding: "10px 14px",
        fontSize: 13,
        fontWeight: 500,
        color: active ? "var(--accent)" : "var(--text-secondary)",
        borderBottom: active
          ? "2px solid var(--accent)"
          : "2px solid transparent",
        marginBottom: -1,
        cursor: "pointer",
      }}
    >
      {label}{" "}
      <span
        style={{
          marginLeft: 6,
          padding: "1px 7px",
          borderRadius: 999,
          fontSize: 11,
          background: active ? "var(--accent-subtle)" : "var(--bg-subtle)",
          color: active ? "var(--accent)" : "var(--text-tertiary)",
        }}
      >
        {count}
      </span>
    </button>
  );
}

// ============================================================================
function UsersTable({ users, currentUserId, onEdit, onDelete, onToggleActive }) {
  if (!users || users.length === 0) {
    return (
      <div
        className="card"
        style={{
          padding: "var(--space-10)",
          textAlign: "center",
          color: "var(--text-secondary)",
        }}
      >
        No users.
      </div>
    );
  }

  return (
    <>
    <div className="users-table-wrap">
    <div className="card" style={{ overflow: "hidden", padding: 0 }}>
      <div className="table-scroll">
      <table
        style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}
      >
        <thead>
          <tr>
            <th style={thStyle}>Name</th>
            <th style={thStyle}>Email</th>
            <th style={thStyle}>Role</th>
            <th style={thStyle}>Status</th>
            <th style={{ ...thStyle, textAlign: "right" }}>Actions</th>
          </tr>
        </thead>
        <tbody>
          {users.map((u) => {
            const isSelf = u.id === currentUserId;
            return (
              <tr
                key={u.id}
                style={{ borderBottom: "1px solid var(--border)" }}
              >
                <td style={tdStyle}>
                  <span style={{ fontWeight: 500 }}>{u.name}</span>
                  {isSelf && (
                    <span
                      style={{
                        marginLeft: 8,
                        fontSize: 11,
                        color: "var(--text-tertiary)",
                      }}
                    >
                      (you)
                    </span>
                  )}
                  {u.is_service_account && (
                    <span
                      style={{
                        marginLeft: 8,
                        fontSize: 10,
                        fontWeight: 600,
                        background: "#7C3AED",
                        color: "#fff",
                        padding: "2px 6px",
                        borderRadius: 3,
                        letterSpacing: "0.03em",
                        verticalAlign: "middle",
                      }}
                    >
                      SERVICE
                    </span>
                  )}
                </td>
                <td style={tdStyle}>
                  <span
                    style={{ fontFamily: "var(--font-mono)", fontSize: 12 }}
                  >
                    {u.email}
                  </span>
                </td>
                <td style={tdStyle}>
                  <span
                    className={`badge ${
                      u.role === "admin" ? "badge-success" : "badge-neutral"
                    }`}
                  >
                    {u.role}
                  </span>
                </td>
                <td style={tdStyle}>
                  <span
                    className={`badge ${
                      u.is_active ? "badge-success" : "badge-warning"
                    }`}
                  >
                    {u.is_active ? "active" : "inactive"}
                  </span>
                </td>
                <td style={{ ...tdStyle, textAlign: "right" }}>
                  <div
                    className="row"
                    style={{ gap: 6, justifyContent: "flex-end" }}
                  >
                    <button
                      className="btn btn-ghost btn-sm"
                      onClick={() => onEdit(u)}
                    >
                      Edit
                    </button>
                    {!u.is_service_account ? (
                      <>
                        <button
                          className="btn btn-ghost btn-sm"
                          onClick={() => onToggleActive(u)}
                          disabled={isSelf}
                          title={
                            isSelf ? "You cannot deactivate yourself" : ""
                          }
                        >
                          {u.is_active ? "Deactivate" : "Activate"}
                        </button>
                        <button
                          className="btn btn-ghost btn-sm"
                          style={{ color: "var(--error)" }}
                          onClick={() => onDelete(u)}
                          disabled={isSelf}
                          title={isSelf ? "You cannot delete yourself" : ""}
                        >
                          Delete
                        </button>
                      </>
                    ) : (
                      <span
                        style={{
                          fontSize: 11,
                          color: "var(--text-tertiary)",
                          padding: "4px 8px",
                        }}
                        title="Service account — protected from deletion and deactivation"
                      >
                        🔒 Protected
                      </span>
                    )}
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      </div>
    </div>
    </div>

    <div className="users-cards-wrap">
      {users.map((u) => (
        <UserCardMobile
          key={u.id}
          user={u}
          isSelf={u.id === currentUserId}
          onEdit={() => onEdit(u)}
          onDelete={() => onDelete(u)}
          onToggleActive={() => onToggleActive(u)}
        />
      ))}
    </div>
    </>
  );
}

// ============================================================================
function DeletedUsersTable({ users, onRestore }) {
  const [busyId, setBusyId] = useState(null);

  if (!users || users.length === 0) {
    return (
      <div
        className="card"
        style={{
          padding: "var(--space-10)",
          textAlign: "center",
          color: "var(--text-secondary)",
        }}
      >
        No deleted users.
      </div>
    );
  }

  async function handle(id) {
    setBusyId(id);
    try {
      await onRestore(users.find((u) => u.id === id));
    } finally {
      setBusyId(null);
    }
  }

  return (
    <>
    <div className="users-table-wrap">
    <div className="card" style={{ overflow: "hidden", padding: 0 }}>
      <div className="table-scroll">
      <table
        style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}
      >
        <thead>
          <tr>
            <th style={thStyle}>Name</th>
            <th style={thStyle}>Email</th>
            <th style={thStyle}>Role</th>
            <th style={thStyle}>Deleted at</th>
            <th style={{ ...thStyle, textAlign: "right" }}>Actions</th>
          </tr>
        </thead>
        <tbody>
          {users.map((u) => (
            <tr
              key={u.id}
              style={{ borderBottom: "1px solid var(--border)" }}
            >
              <td style={tdStyle}>{u.name}</td>
              <td style={tdStyle}>
                <span
                  style={{ fontFamily: "var(--font-mono)", fontSize: 12 }}
                >
                  {u.email}
                </span>
              </td>
              <td style={tdStyle}>
                <span className="badge badge-neutral">{u.role}</span>
              </td>
              <td style={tdStyle}>
                {u.deleted_at ? new Date(u.deleted_at).toLocaleString() : "—"}
              </td>
              <td style={{ ...tdStyle, textAlign: "right" }}>
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => handle(u.id)}
                  disabled={busyId === u.id}
                >
                  {busyId === u.id ? <span className="spinner" /> : "Restore"}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
    </div>
    </div>

    <div className="users-cards-wrap">
      {users.map((u) => (
        <DeletedUserCardMobile
          key={u.id}
          user={u}
          onRestore={() => handle(u.id)}
          restoring={busyId === u.id}
        />
      ))}
    </div>
    </>
  );
}

// ============================================================================
function EditUserModal({ user, currentUserId, onClose, onSaved }) {
  const { showToast } = useToast();

  const [name, setName] = useState(user.name);
  const [role, setRole] = useState(user.role);
  const [isActive, setIsActive] = useState(user.is_active);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [resettingPwd, setResettingPwd] = useState(false);
  const [tempPassword, setTempPassword] = useState(null);
  const [copied, setCopied] = useState(false);

  const isSelf = user.id === currentUserId;
  const isService = user.is_service_account === true;

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      const payload = { name: name.trim() };
      if (!isSelf && !isService) {
        payload.role = role;
        payload.is_active = isActive;
      }
      await userApi.update(user.id, payload);
      showToast("User updated", "success");
      onSaved();
    } catch (err) {
      setError(err?.response?.data?.detail || "Update failed.");
    } finally {
      setSaving(false);
    }
  }

  async function handleResetPassword() {
    const ok = window.confirm(
      `Reset password for ${user.email}?\n\n` +
        `A temporary password will be generated. The user will be required ` +
        `to change it on their next login.`
    );
    if (!ok) return;

    setResettingPwd(true);
    setError("");
    try {
      const res = await userApi.resetPassword(user.id);
      setTempPassword(res.temporary_password);
      showToast("Password reset. Copy the temporary password.", "success");
    } catch (err) {
      setError(err?.response?.data?.detail || "Reset failed.");
    } finally {
      setResettingPwd(false);
    }
  }

  async function copyPassword() {
    try {
      await navigator.clipboard.writeText(tempPassword);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // clipboard may fail — ignore
    }
  }

  return (
    <div style={backdropStyle} onClick={onClose}>
      <div
        style={{ ...modalStyle, maxWidth: 520 }}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 style={{ marginBottom: "var(--space-4)" }}>Edit user</h2>

        {/* Temporary password panel */}
        {tempPassword && (
          <div
            style={{
              padding: "14px 16px",
              background: "#FFFBEB",
              border: "1px solid #FDE68A",
              borderRadius: "var(--radius)",
              marginBottom: "var(--space-5)",
            }}
          >
            <div
              style={{
                fontSize: 12,
                fontWeight: 600,
                color: "#B45309",
                marginBottom: 8,
              }}
            >
              ✅ Password reset successful
            </div>
            <p
              style={{
                fontSize: 12,
                color: "#92400E",
                marginBottom: 10,
              }}
            >
              Share this temporary password with <strong>{user.email}</strong>.
              They will be required to change it on their next login.
            </p>

            <div
              className="row"
              style={{
                gap: 8,
                background: "#fff",
                padding: "10px 12px",
                borderRadius: "var(--radius)",
                border: "1px solid var(--border)",
              }}
            >
              <code
                style={{
                  flex: 1,
                  fontFamily: "var(--font-mono)",
                  fontSize: 14,
                  fontWeight: 600,
                  color: "var(--text-primary)",
                  letterSpacing: "0.05em",
                }}
              >
                {tempPassword}
              </code>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={copyPassword}
              >
                {copied ? "✓ Copied" : "📋 Copy"}
              </button>
            </div>

            <p
              style={{
                fontSize: 11,
                color: "#B45309",
                marginTop: 8,
              }}
            >
              ⚠ This password is shown only once. Copy it now.
            </p>
          </div>
        )}

        {/* Service account banner */}
        {isService && (
          <div
            style={{
              padding: "10px 14px",
              background: "#F5F3FF",
              border: "1px solid #C4B5FD",
              borderRadius: "var(--radius)",
              marginBottom: "var(--space-4)",
              fontSize: 12,
              color: "#6D28D9",
            }}
          >
            🔒 <strong>Service Account.</strong> This account is used for admin
            handover. Role and status are locked.
          </div>
        )}

        <form onSubmit={handleSubmit} className="stack">
          <div>
            <label style={labelStyle}>Name</label>
            <input
              className="input"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </div>

          <div>
            <label style={labelStyle}>Email</label>
            <input className="input" value={user.email} disabled />
          </div>

          <div>
            <label style={labelStyle}>Role</label>
            <select
              className="input"
              value={role}
              onChange={(e) => setRole(e.target.value)}
              disabled={isSelf || isService}
            >
              <option value="faculty">Faculty</option>
              <option value="admin">Admin</option>
            </select>
            {isSelf && (
              <p
                style={{
                  marginTop: 4,
                  fontSize: 11,
                  color: "var(--text-tertiary)",
                }}
              >
                You cannot change your own role.
              </p>
            )}
            {isService && (
              <p
                style={{
                  marginTop: 4,
                  fontSize: 11,
                  color: "#7C3AED",
                  fontWeight: 500,
                }}
              >
                🔒 Service account — role is locked.
              </p>
            )}
          </div>

          <div>
            <label style={labelStyle}>Status</label>
            <select
              className="input"
              value={isActive ? "active" : "inactive"}
              onChange={(e) => setIsActive(e.target.value === "active")}
              disabled={isSelf || isService}
            >
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </select>
            {isSelf && (
              <p
                style={{
                  marginTop: 4,
                  fontSize: 11,
                  color: "var(--text-tertiary)",
                }}
              >
                You cannot deactivate yourself.
              </p>
            )}
            {isService && (
              <p
                style={{
                  marginTop: 4,
                  fontSize: 11,
                  color: "#7C3AED",
                  fontWeight: 500,
                }}
              >
                🔒 Service account — status is locked.
              </p>
            )}
          </div>

          {/* ---- Password Reset ---- */}
          {!isSelf && (
            <div
              style={{
                marginTop: "var(--space-4)",
                paddingTop: "var(--space-4)",
                borderTop: "1px solid var(--border)",
              }}
            >
              <label
                style={{
                  display: "block",
                  fontSize: 12,
                  fontWeight: 600,
                  marginBottom: 8,
                  color: "var(--text-secondary)",
                  textTransform: "uppercase",
                  letterSpacing: "0.04em",
                }}
              >
                Password
              </label>

              <p
                style={{
                  fontSize: 12,
                  color: "var(--text-tertiary)",
                  marginBottom: 12,
                }}
              >
                Generate a temporary password. The user must change it on
                their next login.
              </p>

              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleResetPassword}
                disabled={resettingPwd}
                style={{ width: "100%" }}
              >
                {resettingPwd ? (
                  <>
                    <span className="spinner" /> Generating…
                  </>
                ) : (
                  "🔑 Reset Password"
                )}
              </button>
            </div>
          )}

          {error && (
            <div
              style={{
                padding: "10px 12px",
                background: "var(--error-bg)",
                color: "#B91C1C",
                borderRadius: "var(--radius)",
                fontSize: 13,
                border: "1px solid #FECACA",
              }}
            >
              {error}
            </div>
          )}

          <div className="row" style={{ gap: 8, marginTop: "var(--space-3)" }}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onClose}
              disabled={saving}
            >
              Cancel
            </button>
            <div className="spacer" />
            <button
              type="submit"
              className="btn btn-primary"
              disabled={saving}
            >
              {saving ? (
                <>
                  <span className="spinner" /> Saving…
                </>
              ) : (
                "Save changes"
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ============================================================================
function ConfirmDeleteModal({ user, onCancel, onConfirm }) {
  const [busy, setBusy] = useState(false);
  return (
    <div style={backdropStyle} onClick={onCancel}>
      <div
        style={{ ...modalStyle, maxWidth: 420 }}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 style={{ marginBottom: 8 }}>Delete user?</h2>
        <p style={{ color: "var(--text-secondary)", marginBottom: 4 }}>
          <strong>{user.email}</strong> will be moved to{" "}
          <em>Deleted Users</em>.
        </p>
        <p
          style={{
            color: "var(--text-tertiary)",
            fontSize: 12,
            marginBottom: 20,
          }}
        >
          They will not be able to log in. You can restore them later.
        </p>
        <div className="row" style={{ gap: 8 }}>
          <button
            className="btn btn-secondary"
            onClick={onCancel}
            disabled={busy}
          >
            Cancel
          </button>
          <div className="spacer" />
          <button
            className="btn btn-primary"
            style={{ background: "var(--error)" }}
            onClick={async () => {
              setBusy(true);
              try {
                await onConfirm();
              } finally {
                setBusy(false);
              }
            }}
            disabled={busy}
          >
            {busy ? (
              <>
                <span className="spinner" /> Deleting…
              </>
            ) : (
              "Delete"
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
const thStyle = {
  padding: "10px 12px",
  textAlign: "left",
  fontWeight: 600,
  fontSize: 12,
  color: "var(--text-secondary)",
  background: "var(--bg-subtle)",
  borderBottom: "1px solid var(--border)",
};

const tdStyle = { padding: "12px", verticalAlign: "middle" };

const labelStyle = {
  display: "block",
  fontSize: 12,
  fontWeight: 500,
  marginBottom: 4,
  color: "var(--text-secondary)",
};

const backdropStyle = {
  position: "fixed",
  inset: 0,
  background: "rgba(17, 24, 39, 0.4)",
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  zIndex: 1000,
  padding: "var(--space-4)",
};

const modalStyle = {
  background: "var(--bg-surface)",
  borderRadius: "var(--radius-lg)",
  boxShadow: "var(--shadow-lg)",
  padding: "var(--space-6)",
  width: "100%",
  maxWidth: 460,
};