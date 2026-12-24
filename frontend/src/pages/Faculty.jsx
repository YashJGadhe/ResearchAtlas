import { useEffect, useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar.jsx";
import FacultyTable from "../components/FacultyTable.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../components/Toast.jsx";
import { facultyApi } from "../api/facultyApi.js";
import DeletedFacultyCardMobile from "../components/DeletedFacultyCardMobile.jsx";
import { sortFaculty } from "../constants/facultyOrder.js";

export default function Faculty() {
  const { user, viewMode } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const isAdmin = user?.role === "admin";

  const [tab, setTab] = useState("active");
  const [faculty, setFaculty] = useState([]);
  const [deletedFaculty, setDeletedFaculty] = useState([]);
  const [metricsByFacultyId, setMetricsByFacultyId] = useState({});
  const [loading, setLoading] = useState(true);
  const [fetchingAll, setFetchingAll] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [facRes, metRes, delRes] = await Promise.all([
        facultyApi.list(),
        facultyApi.getAllMetrics().catch(() => ({ items: [] })),
        isAdmin
          ? facultyApi.listDeleted().catch(() => ({ items: [] }))
          : Promise.resolve({ items: [] }),
      ]);

      setFaculty(sortFaculty(facRes.items || []));
      setDeletedFaculty(sortFaculty(delRes.items || []));

      const byId = {};
      for (const m of metRes.items || []) byId[m.faculty_id] = m;
      setMetricsByFacultyId(byId);
    } catch (err) {
      showToast(err?.response?.data?.detail || "Failed to load data.", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast, isAdmin]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleFetchAll() {
    if (!isAdmin) return;
    setFetchingAll(true);
    showToast(
      "Fetching metrics from Google Scholar, Scopus, and WoS. This may take a few minutes…",
      "info",
      6000
    );
    try {
      const res = await facultyApi.fetchAll();
      showToast(res.message || "Fetch complete.", "success", 5000);
      await load();
    } catch (err) {
      showToast(err?.response?.data?.detail || "Fetch all failed.", "error");
    } finally {
      setFetchingAll(false);
    }
  }

  async function handleRestore(id, name) {
    try {
      await facultyApi.restore(id);
      showToast(`"${name}" restored`, "success");
      await load();
    } catch (err) {
      showToast(err?.response?.data?.detail || "Restore failed.", "error");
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
        {/* Breadcrumb */}
        <div style={{ marginBottom: "var(--space-5)" }}>
          <button
            className="btn btn-ghost btn-sm"
            onClick={() => navigate("/dashboard")}
            style={{ paddingLeft: 0 }}
          >
            ← Back to Dashboard
          </button>

          <div
            style={{
              display: "flex",
              alignItems: "flex-start",
              justifyContent: "space-between",
              gap: "var(--space-4)",
              flexWrap: "wrap",
            }}
          >
            <div>
              <h1
                style={{
                  marginTop: "var(--space-3)",
                  marginBottom: 4,
                }}
              >
                Faculty Research Metrics
              </h1>
              <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
                Automatically aggregated from Google Scholar, Scopus, and Web of Science.
              </p>
            </div>

            {isAdmin && viewMode === "admin" && (
              <button
                className="btn btn-secondary"
                onClick={handleFetchAll}
                disabled={fetchingAll}
                title="Fetch metrics for all faculty"
                style={{ marginTop: "var(--space-3)" }}
              >
                {fetchingAll ? (
                  <>
                    <span className="spinner" /> Fetching all…
                  </>
                ) : (
                  "Fetch all faculty"
                )}
              </button>
            )}
          </div>
        </div>

        {/* Tabs (admin only) */}
        {isAdmin && viewMode === "admin" && (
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
              label="Active Faculty"
              count={faculty.length}
            />
            <TabButton
              active={tab === "deleted"}
              onClick={() => setTab("deleted")}
              label="Deleted Faculty"
              count={deletedFaculty.length}
            />
          </div>
        )}

        {/* Content */}
        {loading ? (
          <div
            className="card"
            style={{ padding: "var(--space-10)", textAlign: "center" }}
          >
            <div
              className="spinner"
              style={{ color: "var(--accent)", margin: "0 auto 12px" }}
            />
            Loading faculty…
          </div>
        ) : tab === "active" ? (
          <FacultyTable
            faculty={faculty}
            metricsByFacultyId={metricsByFacultyId}
            isAdmin={isAdmin}
            viewMode={viewMode}
            onRefetch={load}
          />
        ) : (
          <DeletedFacultyTable
            faculty={deletedFaculty}
            onRestore={handleRestore}
          />
        )}

        {fetchingAll && (
          <div
            style={{
              position: "fixed",
              bottom: 24,
              right: 24,
              background: "var(--bg-surface)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius-lg)",
              padding: "12px 16px",
              boxShadow: "var(--shadow-lg)",
              display: "flex",
              alignItems: "center",
              gap: 10,
              fontSize: 13,
            }}
          >
            <span className="spinner" style={{ color: "var(--accent)" }} />
            Fetching all faculty…
          </div>
        )}
      </main>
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
function DeletedFacultyTable({ faculty, onRestore }) {
  const [restoringId, setRestoringId] = useState(null);

  if (!faculty || faculty.length === 0) {
    return (
      <div
        className="card"
        style={{
          padding: "var(--space-10)",
          textAlign: "center",
          color: "var(--text-secondary)",
        }}
      >
        No deleted faculty.
      </div>
    );
  }

  async function handleRestore(id, name) {
    setRestoringId(id);
    try {
      await onRestore(id, name);
    } finally {
      setRestoringId(null);
    }
  }

  return (
    <>
      <div className="faculty-deleted-table-wrap">
        <div className="card" style={{ overflow: "hidden", padding: 0 }}>
          <div className="table-scroll">
            <table
              style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}
            >
              <thead>
                <tr>
                  <th style={thStyle}>Name</th>
                  <th style={thStyle}>Designation</th>
                  <th style={thStyle}>Department</th>
                  <th style={thStyle}>Deleted at</th>
                  <th style={{ ...thStyle, textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {faculty.map((f) => (
                  <tr
                    key={f.id}
                    style={{ borderBottom: "1px solid var(--border)" }}
                  >
                    <td style={tdStyle}>
                      <div style={{ fontWeight: 500 }}>{f.name}</div>
                    </td>
                    <td style={tdStyle}>{f.designation || "—"}</td>
                    <td style={tdStyle}>{f.department || "—"}</td>
                    <td style={tdStyle}>
                      {f.deleted_at
                        ? new Date(f.deleted_at).toLocaleString()
                        : "—"}
                    </td>
                    <td style={{ ...tdStyle, textAlign: "right" }}>
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => handleRestore(f.id, f.name)}
                        disabled={restoringId === f.id}
                      >
                        {restoringId === f.id ? (
                          <span className="spinner" />
                        ) : (
                          "Restore"
                        )}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Mobile: cards */}
      <div className="faculty-deleted-cards-wrap">
        {faculty.map((f) => (
          <DeletedFacultyCardMobile
            key={f.id}
            faculty={f}
            onRestore={handleRestore}
            restoring={restoringId === f.id}
          />
        ))}
      </div>
    </>
  );
}

const thStyle = {
  padding: "10px 12px",
  textAlign: "left",
  fontWeight: 600,
  fontSize: 12,
  color: "var(--text-secondary)",
  background: "var(--bg-subtle)",
  borderBottom: "1px solid var(--border)",
};

const tdStyle = {
  padding: "12px",
  verticalAlign: "middle",
};