import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../components/Toast.jsx";
import { facultyApi } from "../api/facultyApi.js";
import { userApi } from "../api/userApi.js";
import StatCard from "../components/StatCard.jsx";
import ActionCard from "../components/ActionCard.jsx";
import Banner from "../components/Banner.jsx";
import MissingFacultyModal from "../components/MissingFacultyModal.jsx";

const SOURCE_LABELS = {
  google_scholar: "Google Scholar",
  scopus: "Scopus",
  wos: "Web of Science",
};

export default function Dashboard() {
  const { user, viewMode } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const isAdmin = user?.role === "admin" && viewMode !== "faculty";
  const isFaculty = user?.role === "faculty" || viewMode === "faculty";

  const [loading, setLoading] = useState(true);
  const [activeFaculty, setActiveFaculty] = useState([]);
  const [metricsById, setMetricsById] = useState({});
  const [deletedCount, setDeletedCount] = useState(0);
  const [userStats, setUserStats] = useState({ total: 0, admins: 0, faculty: 0 });
  const [lastFetched, setLastFetched] = useState(null);
  const [myMetrics, setMyMetrics] = useState(null);
  const [modalSource, setModalSource] = useState(null); // "google_scholar" | "scopus" | "wos"

  const hasIdentifiers = !!user?.faculty_id && !!user?.profile_completed;
  const hasNoMetrics =
    !myMetrics ||
    ((myMetrics.google_scholar?.paper_count ?? 0) === 0 &&
      (myMetrics.scopus?.paper_count ?? 0) === 0 &&
      (myMetrics.wos?.paper_count ?? 0) === 0);

  // Auto-open change-password modal
  useEffect(() => {
    if (user?.must_change_password) {
      const t = setTimeout(() => {
        window.dispatchEvent(new CustomEvent("openChangePassword"));
      }, 300);
      return () => clearTimeout(t);
    }
  }, [user?.must_change_password]);

  // Load data
  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        if (isFaculty && user?.faculty_id) {
          try {
            const m = await facultyApi.getMetrics(user.faculty_id);
            setMyMetrics(m);
          } catch {
            setMyMetrics(null);
          }
        }

        if (isAdmin) {
          const [facRes, metRes] = await Promise.all([
            facultyApi.list(),
            facultyApi.getAllMetrics().catch(() => ({ items: [] })),
          ]);

          const byId = {};
          for (const m of metRes.items || []) byId[m.faculty_id] = m;

          let latest = null;
          for (const m of metRes.items || []) {
            const t = m.last_fetched;
            if (t && (!latest || t > latest)) latest = t;
          }

          setActiveFaculty(facRes.items || []);
          setMetricsById(byId);
          setLastFetched(latest);

          const [delRes, uStats] = await Promise.all([
            facultyApi.listDeleted().catch(() => ({ total: 0 })),
            userApi.getStats().catch(() => null),
          ]);
          setDeletedCount(delRes.total || 0);
          if (uStats) setUserStats(uStats);
        }
      } catch (err) {
        showToast(
          err?.response?.data?.detail || "Failed to load data.",
          "error"
        );
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [isAdmin, isFaculty, user?.faculty_id, showToast]);

  // Derived admin counts
  const successCounts = useMemo(() => {
    const total = activeFaculty.length;
    const count = (src) =>
      activeFaculty.filter((f) => metricsById[f.id]?.[src]?.status === "success")
        .length;
    return {
      total,
      gs: count("google_scholar"),
      scopus: count("scopus"),
      wos: count("wos"),
    };
  }, [activeFaculty, metricsById]);

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg-app)" }}>
      <Navbar />

      <main className="container dashboard-main">
        {/* Header */}
        <div className="dashboard-header">
          <div className="dashboard-welcome">
            <h1>Dashboard</h1>
            <p>
              Welcome back, <strong>{user?.name}</strong>
              {user?.atlas_id && ` · ${user.atlas_id}`}
            </p>
          </div>
          {lastFetched && (
            <div className="dashboard-meta">
              <span>🕐</span> Data updated {timeAgo(lastFetched)}
            </div>
          )}
        </div>

        {/* Banners */}
        {user?.must_change_password && (
          <Banner
            variant="warning"
            title="Please change your password"
            action={{ label: "Change Password", onClick: () => window.dispatchEvent(new CustomEvent("openChangePassword")) }}
            style={{ marginBottom: "var(--space-5)" }}
          >
            Your account is using a temporary password.
          </Banner>
        )}

        {isFaculty && !user?.profile_completed && (
          <Banner
            variant="info"
            title="Complete your profile"
            action={{ label: "Complete Profile", onClick: () => navigate("/profile") }}
            style={{ marginBottom: "var(--space-5)" }}
          >
            Add your academic IDs (ORCID, Scopus, Google Scholar, WoS) so your
            publications can be fetched automatically.
          </Banner>
        )}

        {isFaculty && hasIdentifiers && hasNoMetrics && (
          <Banner
            variant="info"
            icon="⏳"
            title="Metrics not fetched yet"
            style={{ marginBottom: "var(--space-5)" }}
          >
            Your academic IDs are set, but no metrics have been fetched yet.
            They'll appear automatically on the next bulk fetch.
          </Banner>
        )}

        {/* Admin section */}
        {isAdmin && (
          <>
            <div className="grid grid-4 dashboard-grid">
              <StatCard
                icon="🎓"
                label="Total Faculty"
                value={successCounts.total}
                sub={
                  deletedCount > 0
                    ? `${deletedCount} deleted`
                    : "active in the system"
                }
                accent="var(--accent)"
                onClick={() => navigate("/faculty")}
              />
              <StatCard
                icon="👥"
                label="Total Users"
                value={userStats.total}
                sub={`${userStats.admins} admin${
                  userStats.admins === 1 ? "" : "s"
                } · ${userStats.faculty} faculty`}
                accent="#7C3AED"
                onClick={() => navigate("/users")}
              />
              <StatCard
                icon="📚"
                label="Google Scholar"
                value={`${successCounts.gs}/${successCounts.total}`}
                sub="sources succeeded"
                accent="#2563EB"
                hint="Click to see which faculty are missing"
                onClick={() => setModalSource("google_scholar")}
              />
              <StatCard
                icon="📄"
                label="Scopus"
                value={`${successCounts.scopus}/${successCounts.total}`}
                sub="sources succeeded"
                accent="#059669"
                hint="Click to see which faculty are missing"
                onClick={() => setModalSource("scopus")}
              />
            </div>

            {/* WoS full-width row so we don't get 5-wide */}
            <div className="grid grid-4 dashboard-grid">
              <StatCard
                icon="🕸"
                label="Web of Science"
                value={`${successCounts.wos}/${successCounts.total}`}
                sub="sources succeeded"
                accent="#D97706"
                hint="Click to see which faculty are missing"
                onClick={() => setModalSource("wos")}
              />
            </div>

            <div style={{ marginBottom: "var(--space-4)" }}>
              <h2 style={{ marginBottom: 4 }}>Quick access</h2>
              <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
                Jump to a module
              </p>
            </div>

            <div className="grid grid-4">
              <ActionCard
                icon="🎓"
                title="Faculty Research Metrics"
                description="View citation counts, h-index, and i-index for all faculty."
                cta="Open Faculty Metrics"
                onClick={() => navigate("/faculty")}
                accent="#2563EB"
              />
              <ActionCard
                icon="📄"
                title="Research Papers"
                description="Browse all publications across faculty. Filter by year, source, quartile, and joint status."
                cta="Open Research Papers"
                onClick={() => navigate("/papers")}
                accent="#7C3AED"
              />
              <ActionCard
                icon="👥"
                title="User Management"
                description="Add, edit, activate/deactivate, or delete users."
                cta="Manage Users"
                onClick={() => navigate("/users")}
                accent="#059669"
              />
              <ActionCard
                icon="📋"
                title="Pending Registrations"
                description="Approve or reject new faculty registration requests."
                cta="Review Pending"
                onClick={() => navigate("/admin/registrations")}
                accent="#DC2626"
              />
            </div>
          </>
        )}

        {/* Faculty section */}
        {isFaculty && (
          <>
            <div className="grid grid-4 dashboard-grid">
              <StatCard
                icon="📚"
                label="Google Scholar"
                value={myMetrics?.google_scholar?.paper_count ?? 0}
                sub={`${myMetrics?.google_scholar?.citation_count ?? 0} citations`}
                accent="#2563EB"
              />
              <StatCard
                icon="📄"
                label="Scopus"
                value={myMetrics?.scopus?.paper_count ?? 0}
                sub={`${myMetrics?.scopus?.citation_count ?? 0} citations`}
                accent="#059669"
              />
              <StatCard
                icon="🕸"
                label="Web of Science"
                value={myMetrics?.wos?.paper_count ?? 0}
                sub={`${myMetrics?.wos?.citation_count ?? 0} citations`}
                accent="#D97706"
              />
              <StatCard
                icon="🎯"
                label="h-index (GS)"
                value={myMetrics?.google_scholar?.h_index ?? 0}
                sub="from Google Scholar"
                accent="#7C3AED"
              />
            </div>

            <div style={{ marginBottom: "var(--space-4)" }}>
              <h2 style={{ marginBottom: 4 }}>Quick access</h2>
              <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
                Your research at a glance
              </p>
            </div>

            <div className="grid grid-4">
              <ActionCard
                icon="👤"
                title="My Profile"
                description={
                  user?.profile_completed
                    ? "View and update your profile, academic IDs, and LinkedIn."
                    : "Complete your profile by adding academic IDs so your papers can be fetched."
                }
                cta="Open Profile"
                onClick={() => navigate("/profile")}
                accent={user?.profile_completed ? "#059669" : "#DC2626"}
              />
              <ActionCard
                icon="📄"
                title="My Papers"
                description="Browse your publications aggregated from ORCID, Scopus, WoS, and Google Scholar."
                cta="View My Papers"
                onClick={() => navigate("/papers")}
                accent="#7C3AED"
              />
              <ActionCard
                icon="🎓"
                title="My Metrics"
                description="View your citation counts, h-index, and i-index across platforms."
                cta="View My Metrics"
                onClick={() => navigate("/faculty")}
                accent="#2563EB"
              />
            </div>
          </>
        )}

        {/* Empty state — admin with no faculty */}
        {isAdmin && !loading && successCounts.total === 0 && (
          <div
            className="card"
            style={{
              padding: "var(--space-10)",
              textAlign: "center",
              color: "var(--text-secondary)",
            }}
          >
            <div style={{ fontSize: 40, marginBottom: 12 }}>📭</div>
            <div
              style={{
                fontSize: 15,
                fontWeight: 600,
                color: "var(--text-primary)",
                marginBottom: 6,
              }}
            >
              No faculty yet
            </div>
            <p style={{ fontSize: 13, margin: 0 }}>
              Add faculty members to start tracking their research.
            </p>
          </div>
        )}
      </main>

      {/* Modal */}
      {modalSource && (
        <MissingFacultyModal
          source={modalSource}
          sourceLabel={SOURCE_LABELS[modalSource]}
          faculty={activeFaculty}
          metricsById={metricsById}
          onClose={() => setModalSource(null)}
        />
      )}
    </div>
  );
}

function timeAgo(isoString) {
  if (!isoString) return "";
  try {
    const then = new Date(isoString).getTime();
    const now = Date.now();
    const diff = Math.max(0, now - then);
    const s = Math.floor(diff / 1000);
    if (s < 60) return "just now";
    const m = Math.floor(s / 60);
    if (m < 60) return `${m}m ago`;
    const h = Math.floor(m / 60);
    if (h < 24) return `${h}h ago`;
    const d = Math.floor(h / 24);
    if (d < 30) return `${d}d ago`;
    return `${Math.floor(d / 30)}mo ago`;
  } catch {
    return "";
  }
}