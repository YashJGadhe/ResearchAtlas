/**
 * Admin: Pending Registrations
 *
 * Lists all pending faculty registrations.
 * Admin can:
 *   - View submitted details
 *   - See suggested faculty matches
 *   - Approve (link to existing faculty OR create new)
 *   - Reject
 */

import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../../components/Navbar.jsx";
import { useToast } from "../../components/Toast.jsx";
import { adminRegistrationApi } from "../../api/adminRegistrationApi.js";
import RegistrationCardMobile from "../../components/RegistrationCardMobile.jsx";
import { useAuth } from "../../context/AuthContext.jsx";

export default function PendingRegistrations() {
  const { user, viewMode } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const isAdmin = user?.role === "admin" && viewMode !== "faculty";

  const [registrations, setRegistrations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState(null);
  const [suggestions, setSuggestions] = useState([]);
  const [loadingSuggestions, setLoadingSuggestions] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const res = await adminRegistrationApi.list("pending");
      setRegistrations(res.items || []);
    } catch (err) {
      showToast(err?.response?.data?.detail || "Failed to load.", "error");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!isAdmin) {
      // Non-admins shouldn't see this page — bounce them to dashboard
      navigate("/dashboard", { replace: true });
      return;
    }
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAdmin, navigate]);
  async function openReview(reg) {
    setSelected(reg);
    setSuggestions([]);
    setLoadingSuggestions(true);
    try {
      const sug = await adminRegistrationApi.suggest(reg.id);
      setSuggestions(sug || []);
    } catch {
      setSuggestions([]);
    } finally {
      setLoadingSuggestions(false);
    }
  }

  async function handleApprove({ matched_faculty_id, create_new_faculty }) {
    if (!selected) return;
    if (!create_new_faculty && !matched_faculty_id) {
      showToast("Please pick a faculty record or choose 'Create new'.", "error");
      return;
    }

    setActionBusy(true);
    try {
      const res = await adminRegistrationApi.approve(selected.id, {
        matched_faculty_id,
        create_new_faculty,
      });
      showToast(`Approved — Atlas ID: ${res.atlas_id}`, "success", 8000);
      setSelected(null);
      await load();
    } catch (err) {
      showToast(err?.response?.data?.detail || "Approval failed.", "error");
    } finally {
      setActionBusy(false);
    }
  }

  async function handleReject() {
    if (!selected) return;
    const reason = window.prompt(
      `Reject registration for ${selected.email}?\n\nOptional reason:`
    );
    if (reason === null) return;

    setActionBusy(true);
    try {
      await adminRegistrationApi.reject(selected.id, reason || null);
      showToast("Registration rejected", "success");
      setSelected(null);
      await load();
    } catch (err) {
      showToast(err?.response?.data?.detail || "Rejection failed.", "error");
    } finally {
      setActionBusy(false);
    }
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
        <div style={{ marginBottom: "var(--space-6)" }}>
          <h1 style={{ marginBottom: 4 }}>Pending Registrations</h1>
          <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
            Review and approve new faculty accounts.
          </p>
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
        ) : registrations.length === 0 ? (
          <div
            className="card"
            style={{
              padding: "var(--space-10)",
              textAlign: "center",
              color: "var(--text-secondary)",
            }}
          >
            <div style={{ fontSize: 40, marginBottom: 8 }}>📭</div>
            <h3 style={{ marginBottom: 6 }}>No pending registrations</h3>
            <p style={{ fontSize: 13 }}>New faculty sign-ups will appear here.</p>
          </div>
        ) : (
          <>
          <div className="users-table-wrap">
          <div className="card" style={{ overflow: "hidden", padding: 0 }}>
            <div className="table-scroll">
            <table
              style={{
                width: "100%",
                borderCollapse: "collapse",
                fontSize: 13,
              }}
            >
              <thead>
                <tr>
                  <th style={th}>Name</th>
                  <th style={th}>Email</th>
                  <th style={th}>Gender</th>
                  <th style={th}>Registered</th>
                  <th style={{ ...th, textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {registrations.map((r) => (
                  <tr
                    key={r.id}
                    style={{ borderBottom: "1px solid var(--border)" }}
                  >
                    <td style={td}>{r.name}</td>
                    <td style={td}>
                      <span
                        style={{
                          fontFamily: "var(--font-mono)",
                          fontSize: 12,
                        }}
                      >
                        {r.email}
                      </span>
                    </td>
                    <td style={td}>{r.gender}</td>
                    <td style={td}>
                      {r.created_at
                        ? new Date(r.created_at).toLocaleString()
                        : "—"}
                    </td>
                    <td style={{ ...td, textAlign: "right" }}>
                      <button
                        className="btn btn-primary btn-sm"
                        onClick={() => openReview(r)}
                      >
                        Review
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
            {registrations.map((r) => (
              <RegistrationCardMobile
                key={r.id}
                reg={r}
                onReview={openReview}
              />
            ))}
          </div>
          </>
        )}
      </main>

      {/* Review modal */}
      {selected && (
        <div
          style={backdrop}
          onClick={() => !actionBusy && setSelected(null)}
        >
          <div
            style={{ ...modal, maxWidth: 560 }}
            onClick={(e) => e.stopPropagation()}
          >
            <h2 style={{ marginBottom: 4 }}>Review Registration</h2>
            <p
              style={{
                color: "var(--text-secondary)",
                fontSize: 13,
                marginBottom: 16,
              }}
            >
              {selected.name} · {selected.email}
            </p>

            <div
              style={{
                padding: 14,
                background: "var(--bg-subtle)",
                borderRadius: "var(--radius)",
                fontSize: 13,
                marginBottom: 16,
              }}
            >
              <div style={{ marginBottom: 4 }}>
                <strong>Name:</strong> {selected.name}
              </div>
              <div style={{ marginBottom: 4 }}>
                <strong>Email:</strong> {selected.email}
              </div>
              <div>
                <strong>Gender:</strong> {selected.gender}
              </div>
            </div>

            {/* Strong match warning */}
            {(() => {
              const strongMatches = suggestions.filter(
                (s) => s.similarity >= 0.8
              );
              if (strongMatches.length === 0) return null;
              const top = strongMatches[0];
              return (
                <div
                  style={{
                    padding: "12px 14px",
                    background: "#FFFBEB",
                    border: "2px solid #F59E0B",
                    borderRadius: "var(--radius)",
                    marginBottom: 16,
                    display: "flex",
                    gap: 10,
                    alignItems: "flex-start",
                  }}
                >
                  <span style={{ fontSize: 20 }}>⚠️</span>
                  <div style={{ flex: 1 }}>
                    <div
                      style={{
                        fontWeight: 700,
                        fontSize: 13,
                        color: "#B45309",
                        marginBottom: 4,
                      }}
                    >
                      Strong match found ({Math.round(top.similarity * 100)}%)
                    </div>
                    <div
                      style={{
                        fontSize: 12,
                        color: "#92400E",
                        lineHeight: 1.5,
                      }}
                    >
                      <strong>{top.name}</strong> appears to already be in
                      the system. Linking to this record will give the new
                      user immediate access to existing metrics, papers, and
                      history.
                      <br />
                      Only choose <strong>"Create new"</strong> if this is
                      genuinely a different person.
                    </div>
                  </div>
                </div>
              );
            })()}

            {/* Suggested matches */}
            <div style={{ marginBottom: 16 }}>
              <div
                style={{
                  fontSize: 12,
                  fontWeight: 600,
                  color: "var(--text-secondary)",
                  textTransform: "uppercase",
                  letterSpacing: "0.04em",
                  marginBottom: 8,
                }}
              >
                Suggested Matches
              </div>

              {loadingSuggestions ? (
                <div style={{ color: "var(--text-tertiary)", fontSize: 12 }}>
                  Loading suggestions…
                </div>
              ) : suggestions.length === 0 ? (
                <div style={{ color: "var(--text-tertiary)", fontSize: 12 }}>
                  No matching faculty records found.
                </div>
              ) : (
                suggestions.map((s, i) => {
                  const isStrong = s.similarity >= 0.8;
                  return (
                    <button
                      key={s.faculty_id}
                      onClick={() =>
                        handleApprove({
                          matched_faculty_id: s.faculty_id,
                          create_new_faculty: false,
                        })
                      }
                      disabled={actionBusy}
                      style={{
                        display: "flex",
                        width: "100%",
                        justifyContent: "space-between",
                        alignItems: "center",
                        padding: "10px 12px",
                        marginBottom: 6,
                        background: isStrong
                          ? "#FEF3C7"
                          : "var(--bg-surface)",
                        border: isStrong
                          ? "1px solid #F59E0B"
                          : "1px solid var(--border)",
                        borderRadius: "var(--radius)",
                        cursor: "pointer",
                        fontSize: 13,
                        textAlign: "left",
                      }}
                    >
                      <div>
                        <div style={{ fontWeight: 500 }}>
                          {isStrong && "⭐ "}
                          {s.name}
                        </div>
                        {s.department && (
                          <div
                            style={{
                              fontSize: 11,
                              color: "var(--text-tertiary)",
                            }}
                          >
                            {s.designation} · {s.department}
                          </div>
                        )}
                      </div>
                      <span
                        style={{
                          fontSize: 11,
                          fontWeight: 600,
                          color: isStrong ? "#B45309" : "var(--accent)",
                        }}
                      >
                        Match {Math.round(s.similarity * 100)}% →
                      </span>
                    </button>
                  );
                })
              )}
            </div>

            {/* Alternative action: create new */}
            {(() => {
              const hasStrong = suggestions.some((s) => s.similarity >= 0.8);
              return (
                <button
                  className="btn btn-secondary"
                  onClick={() => {
                    if (hasStrong) {
                      const ok = window.confirm(
                        "⚠ A strong match already exists for this person.\n\n" +
                          "Are you sure you want to create a NEW faculty record?\n\n" +
                          "Choose Cancel if you meant to link to the existing one."
                      );
                      if (!ok) return;
                    }
                    handleApprove({
                      matched_faculty_id: null,
                      create_new_faculty: true,
                    });
                  }}
                  disabled={actionBusy}
                  style={{
                    width: "100%",
                    marginBottom: 12,
                    borderColor: hasStrong ? "#F59E0B" : "var(--border)",
                    color: hasStrong ? "#B45309" : "var(--text-primary)",
                  }}
                >
                  ➕ Approve as new faculty record
                </button>
              );
            })()}

            {actionBusy && (
              <p
                style={{
                  fontSize: 12,
                  color: "var(--text-tertiary)",
                  textAlign: "center",
                  marginBottom: 8,
                }}
              >
                Processing…
              </p>
            )}

            <div className="row" style={{ gap: 8, marginTop: 16 }}>
              <button
                className="btn btn-ghost"
                style={{ color: "var(--error)" }}
                onClick={handleReject}
                disabled={actionBusy}
              >
                Reject
              </button>
              <div className="spacer" />
              <button
                className="btn btn-secondary"
                onClick={() => !actionBusy && setSelected(null)}
                disabled={actionBusy}
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
const th = {
  padding: "10px 12px",
  textAlign: "left",
  fontWeight: 600,
  fontSize: 12,
  color: "var(--text-secondary)",
  background: "var(--bg-subtle)",
  borderBottom: "1px solid var(--border)",
};

const td = { padding: "12px", verticalAlign: "middle" };

const backdrop = {
  position: "fixed",
  inset: 0,
  background: "rgba(17, 24, 39, 0.4)",
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  zIndex: 1000,
  padding: "var(--space-4)",
};

const modal = {
  background: "var(--bg-surface)",
  borderRadius: "var(--radius-lg)",
  boxShadow: "var(--shadow-lg)",
  padding: "var(--space-6)",
  width: "100%",
  maxHeight: "90vh",
  overflowY: "auto",
};