/**
 * Profile page — faculty self-service.
 *
 * Sections:
 *   1. Account Info (read-only) — Atlas ID, name, email, salutation, gender
 *   2. Editable — LinkedIn URL
 *   3. Academic Identifiers — ORCID, Scopus, GS, WoS + optional URLs
 */

import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar.jsx";
import { useToast } from "../components/Toast.jsx";
import { profileApi } from "../api/profileApi.js";
import { useAuth } from "../context/AuthContext.jsx";
import ProfileSummaryCard from "../components/ProfileSummaryCard.jsx";
import Banner from "../components/Banner.jsx";
import LoadingButton from "../components/LoadingButton.jsx";

export default function Profile() {
  const { showToast } = useToast();
  const { refreshUser, user, viewMode } = useAuth();
  const navigate = useNavigate();

  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Editable form state
  const [linkedin, setLinkedin] = useState("");
  const [identifiers, setIdentifiers] = useState({
    orcid_id: "",
    scopus_author_id: "",
    google_scholar_id: "",
    wos_author_id: "",
    orcid_url: "",
    scopus_url: "",
    google_scholar_url: "",
    wos_url: "",
  });
  const [saving, setSaving] = useState(false);
  const [justCompleted, setJustCompleted] = useState(false);

  // ---- Load profile ----
  useEffect(() => {
    async function load() {
      try {
        const data = await profileApi.getMe();
        setProfile(data);
        setLinkedin(data.linkedin_url || "");
        setIdentifiers({
          orcid_id: data.identifiers?.orcid_id || "",
          scopus_author_id: data.identifiers?.scopus_author_id || "",
          google_scholar_id: data.identifiers?.google_scholar_id || "",
          wos_author_id: data.identifiers?.wos_author_id || "",
          orcid_url: data.identifiers?.orcid_url || "",
          scopus_url: data.identifiers?.scopus_url || "",
          google_scholar_url: data.identifiers?.google_scholar_url || "",
          wos_url: data.identifiers?.wos_url || "",
        });
      } catch (err) {
        const msg =
          err?.response?.data?.detail ||
          "Failed to load profile. Are you logged in as a faculty member?";
        setError(msg);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  // ---- Save ----
  async function handleSave(e) {
    e.preventDefault();
    setSaving(true);
    try {
      const wasIncomplete = !profile.profile_completed;

      // Call the API and capture the response
      const updated = await profileApi.updateMe({
        linkedin_url: linkedin,
        identifiers,
      });

      // Update local state with the fresh profile
      setProfile(updated);

      // Refresh the global AuthContext so the Navbar + Dashboard
      // reflect the new profile_completed flag
      await refreshUser();

      const nowComplete = !!updated.profile_completed;

      // If they just went from incomplete → complete, celebrate + redirect
      if (wasIncomplete && nowComplete) {
        setJustCompleted(true);
        showToast(
          "🎉 Profile completed! Redirecting to Dashboard…",
          "success",
          3000
        );
        // Give them time to see the success state, then redirect
        setTimeout(() => navigate("/dashboard"), 1800);
      } else {
        // Regular save — stay on page
        showToast("Profile updated successfully", "success");
      }
    } catch (err) {
      showToast(
        err?.response?.data?.detail || "Failed to save profile.",
        "error"
      );
    } finally {
      setSaving(false);
    }
  }

  // ---- Loading state ----
  if (loading) {
    return (
      <div style={{ minHeight: "100vh", background: "var(--bg-app)" }}>
        <Navbar />
        <main
          className="container"
          style={{ paddingTop: "var(--space-8)", textAlign: "center" }}
        >
          <div
            className="spinner"
            style={{ color: "var(--accent)", margin: "0 auto 12px" }}
          />
          Loading profile…
        </main>
      </div>
    );
  }

  // ---- Error state ----
  if (error) {
    return (
      <div style={{ minHeight: "100vh", background: "var(--bg-app)" }}>
        <Navbar />
        <main className="container" style={{ paddingTop: "var(--space-8)" }}>
          <div
            className="card"
            style={{
              padding: "var(--space-8)",
              textAlign: "center",
              maxWidth: 500,
              margin: "0 auto",
            }}
          >
            <div style={{ fontSize: 40, marginBottom: 12 }}>🔒</div>
            <h2 style={{ marginBottom: 8 }}>Profile not available</h2>
            <p
              style={{
                color: "var(--text-secondary)",
                marginBottom: 20,
                fontSize: 13,
                lineHeight: 1.6,
              }}
            >
              {error}
            </p>
            <button
              className="btn btn-primary"
              onClick={() => navigate("/dashboard")}
            >
              Back to Dashboard
            </button>
          </div>
        </main>
      </div>
    );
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
          <h1 style={{ marginBottom: 4 }}>My Profile</h1>
          <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
            Complete your profile so your publications can be fetched
            automatically.
          </p>
        </div>

        {/* ---- Success state (just completed) ---- */}
        {justCompleted && (
          <div
            className="card"
            style={{
              padding: "18px 20px",
              marginBottom: "var(--space-5)",
              background: "#ECFDF5",
              border: "2px solid #10B981",
              display: "flex",
              alignItems: "center",
              gap: 14,
              animation: "slideIn 0.3s ease",
            }}
          >
            <span style={{ fontSize: 32 }}>🎉</span>
            <div style={{ flex: 1 }}>
              <div
                style={{
                  fontWeight: 700,
                  fontSize: 16,
                  color: "#065F46",
                  marginBottom: 2,
                }}
              >
                Profile Completed!
              </div>
              <div style={{ fontSize: 13, color: "#047857" }}>
                Your academic IDs are saved. Admin can now fetch your
                publications. Redirecting to Dashboard…
              </div>
            </div>
          </div>
        )}

        {/* ---- Incomplete banner ---- */}
        {!profile.profile_completed && !justCompleted && (
          <div
            className="card"
            style={{
              padding: "14px 18px",
              marginBottom: "var(--space-5)",
              background: "#FFFBEB",
              border: "1px solid #FDE68A",
              display: "flex",
              alignItems: "center",
              gap: 12,
            }}
          >
            <span style={{ fontSize: 20 }}>📝</span>
            <div style={{ flex: 1 }}>
              <div
                style={{
                  fontWeight: 600,
                  fontSize: 13,
                  color: "#B45309",
                }}
              >
                Profile incomplete
              </div>
              <div style={{ fontSize: 12, color: "#92400E", marginTop: 2 }}>
                Fill in at least one academic identifier below to enable
                metrics fetching.
              </div>
            </div>
          </div>
        )}

        {/* ---- Completed banner (already complete, revisiting) ---- */}
        {profile.profile_completed && !justCompleted && (
          <div
            className="card"
            style={{
              padding: "14px 18px",
              marginBottom: "var(--space-5)",
              background: "#ECFDF5",
              border: "1px solid #A7F3D0",
              display: "flex",
              alignItems: "center",
              gap: 12,
            }}
          >
            <span style={{ fontSize: 20 }}>✅</span>
            <div style={{ flex: 1 }}>
              <div
                style={{
                  fontWeight: 600,
                  fontSize: 13,
                  color: "#047857",
                }}
              >
                Profile Complete
              </div>
              <div style={{ fontSize: 12, color: "#065F46", marginTop: 2 }}>
                Your academic identifiers are saved. You can update them at
                any time.
              </div>
            </div>
          </div>
        )}

                <div className="profile-layout">
          <form onSubmit={handleSave} className="stack">
            {/* ============ Section 1: Professional ============ */}
            <div className="card" style={{ padding: "var(--space-5)" }}>
              <h3 style={{ fontSize: 14, marginBottom: 4 }}>Professional</h3>
              <p
                style={{
                  color: "var(--text-tertiary)",
                  fontSize: 12,
                  marginBottom: 16,
                }}
              >
                Optional — helps collaborators find you.
              </p>

              <div>
                <label style={labelStyle}>LinkedIn URL</label>
                <input
                  type="url"
                  className="input"
                  value={linkedin}
                  onChange={(e) => setLinkedin(e.target.value)}
                  placeholder="https://linkedin.com/in/your-profile"
                />
              </div>
            </div>

            {/* ============ Section 2: Academic Identifiers ============ */}
            <div className="card" style={{ padding: "var(--space-5)" }}>
              <h3 style={{ fontSize: 14, marginBottom: 4 }}>
                Academic Identifiers
              </h3>
              <p
                style={{
                  color: "var(--text-tertiary)",
                  fontSize: 12,
                  marginBottom: 16,
                }}
              >
                Add at least one ID to enable automatic publication fetching.
              </p>

              <IdentifierField
                label="ORCID"
                idValue={identifiers.orcid_id}
                urlValue={identifiers.orcid_url}
                onIdChange={(v) =>
                  setIdentifiers((prev) => ({ ...prev, orcid_id: v }))
                }
                onUrlChange={(v) =>
                  setIdentifiers((prev) => ({ ...prev, orcid_url: v }))
                }
                idPlaceholder="0000-0000-0000-0000"
                urlPlaceholder="https://orcid.org/0000-0000-0000-0000"
              />

              <IdentifierField
                label="Scopus Author ID"
                idValue={identifiers.scopus_author_id}
                urlValue={identifiers.scopus_url}
                onIdChange={(v) =>
                  setIdentifiers((prev) => ({ ...prev, scopus_author_id: v }))
                }
                onUrlChange={(v) =>
                  setIdentifiers((prev) => ({ ...prev, scopus_url: v }))
                }
                idPlaceholder="e.g. 55786580000"
                urlPlaceholder="https://www.scopus.com/authid/detail.uri?authorId=..."
              />

              <IdentifierField
                label="Google Scholar ID"
                idValue={identifiers.google_scholar_id}
                urlValue={identifiers.google_scholar_url}
                onIdChange={(v) =>
                  setIdentifiers((prev) => ({ ...prev, google_scholar_id: v }))
                }
                onUrlChange={(v) =>
                  setIdentifiers((prev) => ({
                    ...prev,
                    google_scholar_url: v,
                  }))
                }
                idPlaceholder="e.g. 5t2M6y0AAAAJ"
                urlPlaceholder="https://scholar.google.com/citations?user=..."
              />

              <IdentifierField
                label="Web of Science Researcher ID"
                idValue={identifiers.wos_author_id}
                urlValue={identifiers.wos_url}
                onIdChange={(v) =>
                  setIdentifiers((prev) => ({ ...prev, wos_author_id: v }))
                }
                onUrlChange={(v) =>
                  setIdentifiers((prev) => ({ ...prev, wos_url: v }))
                }
                idPlaceholder="e.g. R-5522-2019 or AAE-1312-2021"
                urlPlaceholder="https://www.webofscience.com/wos/author/record/..."
              />
            </div>

            {/* Save bar */}
            <div
              className="card profile-savebar"
              style={{
                padding: "14px 20px",
                display: "flex",
                alignItems: "center",
                gap: 12,
                borderColor: profile.profile_completed
                  ? "#A7F3D0"
                  : "var(--border)",
              }}
            >
              <span
                style={{
                  fontSize: 13,
                  fontWeight: profile.profile_completed ? 600 : 400,
                  color: profile.profile_completed
                    ? "#047857"
                    : "var(--text-secondary)",
                }}
              >
                {profile.profile_completed
                  ? "✅ Profile Complete"
                  : "⏳ Fill at least one academic ID"}
              </span>
              <div className="spacer" />
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => navigate("/dashboard")}
                disabled={saving}
              >
                Cancel
              </button>
              <LoadingButton
                type="submit"
                className="btn btn-primary"
                loadingText="Saving…"
              >
                Save profile
              </LoadingButton>
            </div>
          </form>

          {/* Right column */}
          <ProfileSummaryCard profile={profile} />
        </div>
      </main>
    </div>
  );
}

// ---------------------------------------------------------------------------
function ReadOnlyField({ label, value, mono }) {
  return (
    <div>
      <div
        style={{
          fontSize: 11,
          fontWeight: 500,
          color: "var(--text-tertiary)",
          marginBottom: 4,
          textTransform: "uppercase",
          letterSpacing: "0.04em",
        }}
      >
        {label}
      </div>
      <div
        style={{
          fontSize: 14,
          fontWeight: 500,
          color: value ? "var(--text-primary)" : "var(--text-tertiary)",
          fontFamily: mono ? "var(--font-mono)" : "inherit",
        }}
      >
        {value || "—"}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
function IdentifierField({
  label,
  idValue,
  urlValue,
  onIdChange,
  onUrlChange,
  idPlaceholder,
  urlPlaceholder,
}) {
  return (
    <div
      style={{
        paddingTop: 16,
        marginTop: 16,
        borderTop: "1px solid var(--border)",
      }}
    >
      <div
        style={{
          fontSize: 12,
          fontWeight: 600,
          marginBottom: 10,
          color: "var(--text-secondary)",
        }}
      >
        {label}
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 12,
        }}
      >
        <div>
          <label style={labelSmall}>ID</label>
          <input
            className="input"
            value={idValue}
            onChange={(e) => onIdChange(e.target.value)}
            placeholder={idPlaceholder}
          />
        </div>
        <div>
          <label style={labelSmall}>URL (optional)</label>
          <input
            className="input"
            value={urlValue}
            onChange={(e) => onUrlChange(e.target.value)}
            placeholder={urlPlaceholder}
          />
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
const labelStyle = {
  display: "block",
  fontSize: 12,
  fontWeight: 500,
  marginBottom: 6,
  color: "var(--text-secondary)",
};

const labelSmall = {
  display: "block",
  fontSize: 11,
  fontWeight: 500,
  marginBottom: 4,
  color: "var(--text-tertiary)",
};