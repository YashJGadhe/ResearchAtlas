import { Link, useLocation, useNavigate } from "react-router-dom";
import AuthLayout from "../components/AuthLayout.jsx";

export default function RegisterSuccess() {
  const location = useLocation();
  const navigate = useNavigate();
  const email = location.state?.email;

  if (!email) {
    navigate("/register");
    return null;
  }

  return (
    <AuthLayout
      title="Registration submitted"
      subtitle="Your account is pending admin approval"
    >
      <div
        style={{
          textAlign: "center",
        }}
      >
        <div
          style={{
            width: 64,
            height: 64,
            borderRadius: 16,
            background: "var(--success-bg)",
            color: "var(--success)",
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center",
            fontSize: 32,
            marginBottom: "var(--space-5)",
          }}
        >
          ✓
        </div>

        <p
          style={{
            color: "var(--text-secondary)",
            fontSize: 14,
            marginBottom: "var(--space-5)",
            lineHeight: 1.6,
          }}
        >
          Your registration for <strong>{email}</strong> is now awaiting admin
          approval.
        </p>

        <div
          style={{
            padding: "14px 16px",
            background: "var(--bg-subtle)",
            borderRadius: "var(--radius)",
            fontSize: 13,
            textAlign: "left",
            marginBottom: "var(--space-5)",
            color: "var(--text-secondary)",
            lineHeight: 1.6,
          }}
        >
          <strong style={{ color: "var(--text-primary)" }}>
            What happens next?
          </strong>
          <br />
          1. The department admin will review your registration.
          <br />
          2. Once approved, you'll receive an <strong>Atlas ID</strong>.
          <br />
          3. You can then log in with your email and password.
        </div>

        <Link
          to="/login"
          className="btn btn-primary"
          style={{ display: "inline-block" }}
        >
          Go to Login
        </Link>
      </div>
    </AuthLayout>
  );
}