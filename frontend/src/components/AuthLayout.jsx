/**
 * AuthLayout — shared shell for Login / Register / RegisterSuccess.
 *
 * Desktop:  split screen — brand panel on the left, form on the right.
 * Mobile:   single column — brand header on top, form below.
 *
 * Usage:
 *   <AuthLayout
 *     title="Welcome back"
 *     subtitle="Sign in to Research Atlas"
 *     footer={<>Don't have an account? <Link to="/register">Register</Link></>}
 *   >
 *     <form>...</form>
 *   </AuthLayout>
 */

export default function AuthLayout({
  title,
  subtitle,
  children,
  footer,
  wide = false,
}) {
  return (
    <div className="auth-shell">
      {/* ---------- Brand panel (desktop only) ---------- */}
      <aside className="auth-brand-panel hide-mobile">
        <div className="auth-brand-inner">
          <div className="auth-logo">R</div>
          <h1 className="auth-brand-title">Research Atlas</h1>
          <p className="auth-brand-subtitle">
            Automated Research &amp; Development Tracking
          </p>

          <ul className="auth-brand-points">
            <li>
              <span className="auth-brand-bullet">✓</span>
              Track citations across Google Scholar, Scopus &amp; Web of Science
            </li>
            <li>
              <span className="auth-brand-bullet">✓</span>
              Faculty research metrics in one dashboard
            </li>
            <li>
              <span className="auth-brand-bullet">✓</span>
              Export publication records for accreditation
            </li>
          </ul>

          <div className="auth-brand-footer">
            © 2026 G H Raisoni College of Engineering
          </div>
        </div>
      </aside>

      {/* ---------- Form panel ---------- */}
      <main className="auth-form-panel">
        <div
          className="auth-form-inner"
          style={{ maxWidth: wide ? 520 : 400 }}
        >
          {/* Mobile logo (hidden on desktop) */}
          <div className="auth-mobile-header show-mobile">
            <div className="auth-logo">R</div>
            <div className="auth-mobile-brand">Research Atlas</div>
          </div>

          {/* Heading */}
          {(title || subtitle) && (
            <header className="auth-heading">
              {title && <h1>{title}</h1>}
              {subtitle && <p>{subtitle}</p>}
            </header>
          )}

          {/* Content */}
          <div className="auth-body">{children}</div>

          {/* Footer link */}
          {footer && <footer className="auth-footer">{footer}</footer>}
        </div>
      </main>
    </div>
  );
}