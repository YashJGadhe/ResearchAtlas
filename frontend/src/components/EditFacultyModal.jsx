import { useState } from "react";
import { facultyApi } from "../api/facultyApi.js";
import { useToast } from "./Toast.jsx";

export default function EditFacultyModal({ faculty, onClose, onSaved }) {
  const { showToast } = useToast();

  const [name, setName] = useState(faculty.name || "");
  const [department, setDepartment] = useState(faculty.department || "");
  const [designation, setDesignation] = useState(faculty.designation || "");

  const ids = faculty.identifiers || {};
  const [gsId, setGsId] = useState(ids.google_scholar_id || "");
  const [scId, setScId] = useState(ids.scopus_author_id || "");
  const [wosId, setWosId] = useState(ids.wos_author_id || "");
  const [orcidId, setOrcidId] = useState(ids.orcid_id || "");

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSaving(true);

    try {
      await facultyApi.update(faculty.id, {
        name: name.trim(),
        department: department.trim() || null,
        designation: designation.trim() || null,
        identifiers: {
          google_scholar_id: gsId.trim() || null,
          scopus_author_id: scId.trim() || null,
          wos_author_id: wosId.trim() || null,
          orcid_id: orcidId.trim() || null,
        },
      });
      showToast("Faculty updated", "success");
      onSaved();
    } catch (err) {
      const msg =
        err?.response?.data?.detail || err?.message || "Update failed.";
      setError(typeof msg === "string" ? msg : "Update failed.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div style={backdropStyle} onClick={onClose}>
      <div style={modalStyle} onClick={(e) => e.stopPropagation()}>
        <div className="row" style={{ marginBottom: "var(--space-4)" }}>
          <h2>Edit faculty</h2>
          <div className="spacer" />
          <button className="btn btn-ghost btn-sm" onClick={onClose}>
            ×
          </button>
        </div>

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

          <div className="row" style={{ gap: 12 }}>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>Designation</label>
              <input
                className="input"
                value={designation}
                onChange={(e) => setDesignation(e.target.value)}
                placeholder="Professor"
              />
            </div>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>Department</label>
              <input
                className="input"
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
                placeholder="CSE"
              />
            </div>
          </div>

          <h3 style={{ marginTop: "var(--space-3)", marginBottom: 4 }}>
            Identifiers
          </h3>

          <div>
            <label style={labelStyle}>Google Scholar ID</label>
            <input
              className="input"
              value={gsId}
              onChange={(e) => setGsId(e.target.value)}
              placeholder="e.g. 5t2M6y0AAAAJ"
            />
          </div>
          <div>
            <label style={labelStyle}>Scopus Author ID</label>
            <input
              className="input"
              value={scId}
              onChange={(e) => setScId(e.target.value)}
              placeholder="e.g. 5728957000"
            />
          </div>
          <div>
            <label style={labelStyle}>WoS ID</label>
            <input
              className="input"
              value={wosId}
              onChange={(e) => setWosId(e.target.value)}
              placeholder="e.g. AAE-1312-2021"
            />
          </div>
          <div>
            <label style={labelStyle}>ORCID</label>
            <input
              className="input"
              value={orcidId}
              onChange={(e) => setOrcidId(e.target.value)}
              placeholder="0000-0002-9845-5921"
            />
          </div>

          {error && (
            <div style={errorStyle}>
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
                  <span className="spinner" />
                  Saving…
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
  maxWidth: 520,
  maxHeight: "90vh",
  overflowY: "auto",
};

const labelStyle = {
  display: "block",
  fontSize: 12,
  fontWeight: 500,
  marginBottom: 4,
  color: "var(--text-secondary)",
};

const errorStyle = {
  padding: "10px 12px",
  background: "var(--error-bg)",
  color: "#B91C1C",
  borderRadius: "var(--radius)",
  fontSize: 13,
  border: "1px solid #FECACA",
};