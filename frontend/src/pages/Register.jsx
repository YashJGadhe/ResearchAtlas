/**
 * Register page — faculty self-registration.
 * Split-screen auth layout, password strength meter, live validation.
 */

import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { authApi } from "../api/authApi.js";
import AuthLayout from "../components/AuthLayout.jsx";
import FormField from "../components/FormField.jsx";
import LoadingButton from "../components/LoadingButton.jsx";

const ALLOWED_DOMAIN = "raisoni.net";
const SALUTATIONS = ["Prof.", "Dr.", "Mr.", "Ms.", "Mrs."];
const GENDERS = [
  { value: "male", label: "Male" },
  { value: "female", label: "Female" },
  { value: "other", label: "Other" },
];

// ---------- Password strength ----------
function passwordStrength(pwd) {
  if (!pwd) return { level: 0, label: "" };
  let score = 0;
  if (pwd.length >= 6) score++;
  if (pwd.length >= 10) score++;
  if (/[A-Z]/.test(pwd)) score++;
  if (/[0-9]/.test(pwd)) score++;
  if (/[^A-Za-z0-9]/.test(pwd)) score++;

  if (score <= 1) return { level: 1, label: "Weak" };
  if (score <= 3) return { level: 2, label: "Fair" };
  return { level: 3, label: "Strong" };
}

export default function Register() {
  const navigate = useNavigate();

  const [salutation, setSalutation] = useState("Dr.");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [gender, setGender] = useState("male");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [showPwd, setShowPwd] = useState(false);
  const [error, setError] = useState("");

  const emailError = email && !email.trim().toLowerCase().endsWith(`@${ALLOWED_DOMAIN}`)
    ? `Email must end with @${ALLOWED_DOMAIN}`
    : "";

  const confirmError =
    confirm && password && confirm !== password ? "Passwords do not match" : "";

  const strength = passwordStrength(password);

  function validate() {
    if (!firstName.trim()) return "First name is required.";
    if (!lastName.trim()) return "Last name is required.";
    const cleanEmail = email.trim().toLowerCase();
    if (!cleanEmail) return "Email is required.";
    if (!cleanEmail.endsWith(`@${ALLOWED_DOMAIN}`)) {
      return `Email must end with @${ALLOWED_DOMAIN}`;
    }
    if (password.length < 6) return "Password must be at least 6 characters.";
    if (password !== confirm) return "Passwords do not match.";
    return "";
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    const err = validate();
    if (err) {
      setError(err);
      return;
    }

    try {
      const res = await authApi.register({
        salutation,
        first_name: firstName.trim(),
        last_name: lastName.trim(),
        gender,
        email: email.trim().toLowerCase(),
        password,
      });
      navigate("/register-success", {
        state: { email: res.email || email.trim().toLowerCase() },
      });
    } catch (err2) {
      const msg =
        err2?.response?.data?.detail ||
        err2?.message ||
        "Registration failed.";
      setError(typeof msg === "string" ? msg : "Registration failed.");
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Register as a Research Atlas faculty member"
      footer={
        <>
          Already have an account? <Link to="/login">Sign in</Link>
        </>
      }
      wide
    >
      <form onSubmit={handleSubmit} className="stack" noValidate>
        {/* Salutation */}
        <FormField label="Salutation">
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {SALUTATIONS.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setSalutation(s)}
                className={
                  salutation === s ? "btn btn-primary btn-sm" : "btn btn-secondary btn-sm"
                }
              >
                {s}
              </button>
            ))}
          </div>
        </FormField>

        {/* Name row — stacks on mobile */}
        <div className="row stack-mobile" style={{ gap: 12 }}>
          <div style={{ flex: 1 }}>
            <FormField label="First name" htmlFor="first_name">
              <input
                id="first_name"
                className="input"
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                autoComplete="given-name"
                autoFocus
                placeholder="First name"
                required
              />
            </FormField>
          </div>
          <div style={{ flex: 1 }}>
            <FormField label="Last name" htmlFor="last_name">
              <input
                id="last_name"
                className="input"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                autoComplete="family-name"
                placeholder="Last name"
                required
              />
            </FormField>
          </div>
        </div>

        {/* Gender */}
        <FormField label="Gender">
          <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
            {GENDERS.map((g) => (
              <label
                key={g.value}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 6,
                  fontSize: 13,
                  cursor: "pointer",
                }}
              >
                <input
                  type="radio"
                  name="gender"
                  value={g.value}
                  checked={gender === g.value}
                  onChange={(e) => setGender(e.target.value)}
                />
                {g.label}
              </label>
            ))}
          </div>
        </FormField>

        {/* Email */}
        <FormField
          label="College Email"
          htmlFor="email"
          error={emailError}
          hint={!emailError && `Must end with @${ALLOWED_DOMAIN}`}
        >
          <input
            id="email"
            type="email"
            className="input"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            placeholder="you@raisoni.net"
            aria-invalid={!!emailError}
            required
          />
        </FormField>

        {/* Password */}
        <FormField label="Create password" htmlFor="password">
          <div className="auth-password-row">
            <input
              id="password"
              type={showPwd ? "text" : "password"}
              className="input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="new-password"
              placeholder="At least 6 characters"
              style={{ paddingRight: 56 }}
              minLength={6}
              required
            />
            <button
              type="button"
              className="auth-password-toggle"
              onClick={() => setShowPwd((v) => !v)}
              aria-label={showPwd ? "Hide password" : "Show password"}
            >
              {showPwd ? "Hide" : "Show"}
            </button>
          </div>

          {password && (
            <>
              <div className="pwd-strength">
                <div
                  className={`pwd-strength-segment ${
                    strength.level >= 1 ? `is-${strength.label.toLowerCase()}` : ""
                  }`}
                />
                <div
                  className={`pwd-strength-segment ${
                    strength.level >= 2 ? `is-${strength.label.toLowerCase()}` : ""
                  }`}
                />
                <div
                  className={`pwd-strength-segment ${
                    strength.level >= 3 ? `is-${strength.label.toLowerCase()}` : ""
                  }`}
                />
              </div>
              <div className="pwd-strength-label">Strength: {strength.label}</div>
            </>
          )}
        </FormField>

        {/* Confirm password */}
        <FormField
          label="Confirm password"
          htmlFor="confirm"
          error={confirmError}
        >
          <input
            id="confirm"
            type={showPwd ? "text" : "password"}
            className="input"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            autoComplete="new-password"
            placeholder="Re-enter password"
            aria-invalid={!!confirmError}
            minLength={6}
            required
          />
        </FormField>

        {/* Approval note */}
        <div
          style={{
            padding: "10px 12px",
            background: "var(--bg-subtle)",
            borderRadius: "var(--radius)",
            fontSize: 12,
            color: "var(--text-secondary)",
            lineHeight: 1.5,
          }}
        >
          ℹ After registering, an admin will review and approve your account.
          You'll be able to log in once approved.
        </div>

        {error && (
          <div className="auth-error-banner" role="alert">
            <span className="auth-error-banner-icon" aria-hidden="true">⚠</span>
            <span>{error}</span>
          </div>
        )}

        <LoadingButton
          type="submit"
          className="btn btn-primary"
          style={{ padding: "10px 14px", marginTop: "var(--space-2)" }}
          loadingText="Creating account…"
        >
          Create account
        </LoadingButton>
      </form>
    </AuthLayout>
  );
}