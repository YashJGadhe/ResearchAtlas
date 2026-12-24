import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "./Toast.jsx";
import ReportsDropdown from "./ReportsDropdown.jsx";
import ChangePasswordModal from "./ChangePasswordModal.jsx";
import ThemeToggle from "./ThemeToggle.jsx";
import NotificationBell from "./NotificationBell.jsx";
import "../styles/navbar.css";

export default function Navbar() {
  const { user, logout, viewMode, toggleViewMode } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const isAdmin = user?.role === "admin";
  const canToggleView = isAdmin && !!user?.faculty_id;

  const [mobileOpen, setMobileOpen] = useState(false);

  // Close mobile drawer on route change
  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  // Prevent body scroll while drawer is open
  useEffect(() => {
    if (!mobileOpen) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, [mobileOpen]);

  // Close on Escape
  useEffect(() => {
    if (!mobileOpen) return;
    function onKey(e) {
      if (e.key === "Escape") setMobileOpen(false);
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [mobileOpen]);

  function handleToggleView() {
    const next = viewMode === "faculty" ? "admin" : "faculty";
    toggleViewMode(next);

    const path = window.location.pathname;
    const ADMIN_ONLY_PAGES = ["/users", "/admin/registrations", "/register"];
    const FACULTY_ONLY_PAGES = ["/profile"];

    const isAdminOnly = ADMIN_ONLY_PAGES.some(
      (p) => path === p || path.startsWith(p + "/"),
    );
    const isFacultyOnly = FACULTY_ONLY_PAGES.some(
      (p) => path === p || path.startsWith(p + "/"),
    );

    if (next === "faculty" && isAdminOnly) {
      navigate("/dashboard");
      setTimeout(() => navigate(0), 50);
      return;
    }
    if (next === "admin" && isFacultyOnly) {
      navigate("/dashboard");
      setTimeout(() => navigate(0), 50);
      return;
    }
    setTimeout(() => navigate(0), 50);
  }

  // Nav tabs shown in the menu
  const navLinks = (
    <>
      <NavLink to="/dashboard" label="Dashboard" />
      <NavLink to="/faculty" label="Faculty" />
      <NavLink to="/papers" label="Papers" />
      {isAdmin && viewMode !== "faculty" && (
        <>
          <NavLink to="/admin/registrations" label="Registrations" />
          <NavLink to="/users" label="Users" />
          <NavLink to="/admin/notifications" label="Notifications Admin" />
        </>
      )}
      {(!isAdmin || viewMode === "faculty") && (
        <NavLink to="/profile" label="My Profile" />
      )}
    </>
  );

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        {/* Logo */}
        <Link to="/dashboard" className="navbar-logo">
          <div className="navbar-logo-mark">R</div>
          <div className="navbar-logo-text">
            <div className="navbar-logo-title">Research Atlas</div>
            <div className="navbar-logo-sub">
              Research &amp; Development Tracking
            </div>
          </div>
        </Link>

        {/* Desktop tabs */}
        <nav className="navbar-tabs hide-mobile">{navLinks}</nav>

        <div className="spacer" />

        {/* Admin actions (desktop) */}
        {isAdmin && viewMode !== "faculty" && (
          <div className="navbar-admin-actions hide-mobile">
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => (window.location.href = "/register")}
              title="Add a new user"
            >
              + Add user
            </button>
          </div>
        )}

        {/* View-mode toggle (desktop) */}
        {canToggleView && (
          <button
            className="btn btn-ghost btn-sm navbar-toggle hide-mobile"
            onClick={handleToggleView}
            title={
              viewMode === "faculty"
                ? "Currently in faculty view — click to switch to admin view"
                : "Currently in admin view — click to switch to my faculty view"
            }
            data-active={viewMode === "faculty"}
          >
            🔀 {viewMode === "faculty" ? "Faculty View" : "Admin View"}
          </button>
        )}

        {/* Reports (desktop) */}
        {isAdmin && viewMode !== "faculty" && (
          <div className="hide-mobile">
            <ReportsDropdown />
          </div>
        )}

        {/* Theme toggle + bell (desktop) */}
        <div className="hide-mobile">
          <NotificationBell />
        </div>
        <div className="hide-mobile">
          <ThemeToggle />
        </div>

        {/* User menu (desktop) */}
        <div className="hide-mobile">
          <UserMenu user={user} onLogout={logout} />
        </div>

        {/* Hamburger (mobile) */}
        <button
          className="navbar-hamburger show-mobile"
          onClick={() => setMobileOpen(true)}
          aria-label="Open menu"
          aria-expanded={mobileOpen}
        >
          <span />
          <span />
          <span />
        </button>
      </div>

      {/* Mobile drawer */}
      {mobileOpen && (
        <>
          <div
            className="navbar-drawer-backdrop"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="navbar-drawer" role="dialog" aria-modal="true">
            <header className="navbar-drawer-header">
              <div className="navbar-logo">
                <div className="navbar-logo-mark">R</div>
                <div className="navbar-logo-text">
                  <div className="navbar-logo-title">Research Atlas</div>
                </div>
              </div>
              <button
                className="navbar-drawer-close"
                onClick={() => setMobileOpen(false)}
                aria-label="Close menu"
              >
                ×
              </button>
            </header>

            <nav className="navbar-drawer-nav">{navLinks}</nav>

            {/* Toggle view (mobile) */}
            {canToggleView && (
              <button
                className="btn btn-secondary navbar-drawer-toggle"
                onClick={() => {
                  setMobileOpen(false);
                  handleToggleView();
                }}
              >
                🔀 Switch to {viewMode === "faculty" ? "Admin" : "Faculty"} View
              </button>
            )}

            {/* Admin actions (mobile) */}
        {isAdmin && viewMode !== "faculty" && (
          <div className="navbar-drawer-admin">
            <button
              className="btn btn-secondary"
              onClick={() => {
                setMobileOpen(false);
                window.location.href = "/register";
              }}
            >
              + Add user
            </button>
          </div>
        )}

            {/* Notifications (mobile) */}
            <NotificationBell variant="mobile" />

            {/* Theme toggle (mobile) */}
            <ThemeToggle />

            {/* User section (mobile) */}
            <div className="navbar-drawer-user">
              <div className="navbar-drawer-user-info">
                <div className="navbar-drawer-user-name">{user?.name}</div>
                <div className="navbar-drawer-user-role">{user?.role}</div>
              </div>
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => {
                  setMobileOpen(false);
                  logout();
                }}
              >
                🚪 Logout
              </button>
            </div>
          </aside>
        </>
      )}
    </header>
  );
}

// ============================================================================
function NavLink({ to, label }) {
  const { pathname } = useLocation();
  const active = pathname === to || pathname.startsWith(to + "/");

  return (
    <Link to={to} className={`navbar-link ${active ? "is-active" : ""}`}>
      {label}
    </Link>
  );
}

// ============================================================================
function UserMenu({ user, onLogout }) {
  const [open, setOpen] = useState(false);
  const [showChangePwd, setShowChangePwd] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    function onDocClick(e) {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    }
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  useEffect(() => {
    function handleOpen() {
      setShowChangePwd(true);
    }
    window.addEventListener("openChangePassword", handleOpen);
    return () => window.removeEventListener("openChangePassword", handleOpen);
  }, []);

  return (
    <div className="navbar-user" ref={ref}>
      <button
        className="navbar-user-trigger"
        onClick={() => setOpen((v) => !v)}
      >
        <div style={{ textAlign: "right" }}>
          <div className="navbar-user-name">{user?.name}</div>
          <div className="navbar-user-role">{user?.role}</div>
        </div>
        <span className="navbar-user-caret">▾</span>
      </button>

      {open && (
        <div className="navbar-user-menu">
          <button
            className="navbar-user-menu-item"
            onClick={() => {
              setOpen(false);
              setShowChangePwd(true);
            }}
          >
            🔒 Change Password
          </button>
          <div className="navbar-user-menu-divider" />
          <button className="navbar-user-menu-item" onClick={onLogout}>
            🚪 Logout
          </button>
        </div>
      )}

      {showChangePwd && (
        <ChangePasswordModal onClose={() => setShowChangePwd(false)} />
      )}
    </div>
  );
}
