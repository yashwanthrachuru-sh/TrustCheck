import { useState } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../App.jsx";
import {
  AlertIcon,
  CheckIcon,
  EyeIcon,
  EyeOffIcon,
  LockIcon,
  ShieldIcon,
} from "../components/Icons.jsx";

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$/;

export default function Auth({ mode }) {
  const isRegister = mode === "register";
  const { user, setUser } = useAuth();
  const location = useLocation();
  const redirectTo = location.state?.from || "/chat";
  const successTarget = isRegister ? "/privacy" : redirectTo;

  const [form, setForm] = useState({ email: "", display_name: "", password: "" });
  const [fieldErrors, setFieldErrors] = useState({});
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [authenticated, setAuthenticated] = useState(false);

  const update = (field) => (event) => {
    setForm({ ...form, [field]: event.target.value });
    if (fieldErrors[field]) {
      setFieldErrors((current) => ({ ...current, [field]: "" }));
    }
  };

  const validate = () => {
    const errors = {};
    if (!EMAIL_RE.test(form.email.trim())) {
      errors.email = "Enter a valid email address, for example name@example.com.";
    }
    if (isRegister && form.display_name.trim().length < 2) {
      errors.display_name = "Display name must be at least 2 characters.";
    }
    if (form.password.length < 8) {
      errors.password = "Password must be at least 8 characters.";
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (!validate()) return;

    setBusy(true);
    try {
      const path = isRegister ? "/api/auth/register" : "/api/auth/login";
      const body = isRegister
        ? {
            email: form.email.trim(),
            display_name: form.display_name.trim(),
            password: form.password,
          }
        : { email: form.email.trim(), password: form.password };

      const account = await api(path, { method: "POST", body: JSON.stringify(body) });
      setSuccess(isRegister ? "Account created. Choose your privacy settings next." : "Signed in. Opening your workspace…");
      setUser(account);
      setAuthenticated(true);
    } catch (problem) {
      setError(problem.message);
    } finally {
      setBusy(false);
    }
  };

  if (authenticated && user) {
    return <Navigate to={successTarget} replace state={isRegister ? { justRegistered: true } : undefined} />;
  }

  if (user && !authenticated) {
    return (
      <div className="auth-page">
        <div className="auth-card card">
          <span className="auth-icon">
            <CheckIcon size={22} />
          </span>
          <h1>You are already signed in</h1>
          <p className="muted">Continue as {user.display_name}.</p>
          <Link className="btn btn-primary btn-block" to="/chat">
            Go to chat
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="auth-page">
      <div className="auth-shell">
        <aside className="auth-aside">
          <Link to="/" className="brand brand-inverse">
            <span className="brand-mark brand-mark-light">
              <ShieldIcon size={20} />
            </span>
            <span className="brand-text">
              <strong>TrustCheck</strong>
              <small>Trust-calibrated health information</small>
            </span>
          </Link>
          <h2>Health information that respects how you read it.</h2>
          <ul className="auth-points">
            <li>
              <CheckIcon size={16} /> Safety checks run before every answer
            </li>
            <li>
              <CheckIcon size={16} /> Interaction profiles are explained, never treated as diagnoses
            </li>
            <li>
              <CheckIcon size={16} /> Your history and consent stay in your control
            </li>
          </ul>
          <div className="auth-aside-note">
            <LockIcon size={16} />
            <span>No real patient records. Only synthetic evaluation data.</span>
          </div>
        </aside>

        <div className="auth-panel">
          <div className="auth-panel-head">
            <h1>{isRegister ? "Create your account" : "Welcome back"}</h1>
            <p className="muted">
              {isRegister
                ? "You will choose your privacy settings on the next screen."
                : "Sign in to continue your conversations."}
            </p>
          </div>

          <form onSubmit={submit} className="form" noValidate>
            {isRegister && (
              <label className="field">
                <span>Display name</span>
                <input
                  value={form.display_name}
                  onChange={update("display_name")}
                  autoComplete="name"
                  aria-invalid={Boolean(fieldErrors.display_name)}
                  placeholder="How should we address you?"
                />
                {fieldErrors.display_name && (
                  <small className="field-error">{fieldErrors.display_name}</small>
                )}
              </label>
            )}

            <label className="field">
              <span>Email</span>
              <input
                type="email"
                value={form.email}
                onChange={update("email")}
                autoComplete="email"
                aria-invalid={Boolean(fieldErrors.email)}
                placeholder="name@example.com"
              />
              {fieldErrors.email && <small className="field-error">{fieldErrors.email}</small>}
            </label>

            <label className="field">
              <span>Password</span>
              <span className="password-wrap">
                <input
                  type={showPassword ? "text" : "password"}
                  value={form.password}
                  onChange={update("password")}
                  autoComplete={isRegister ? "new-password" : "current-password"}
                  aria-invalid={Boolean(fieldErrors.password)}
                  placeholder={isRegister ? "At least 8 characters" : "Your password"}
                />
                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowPassword((visible) => !visible)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  title={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOffIcon size={18} /> : <EyeIcon size={18} />}
                </button>
              </span>
              {fieldErrors.password && <small className="field-error">{fieldErrors.password}</small>}
            </label>

            {error && (
              <div className="alert alert-error" role="alert">
                <AlertIcon size={17} />
                <span>{error}</span>
              </div>
            )}
            {success && (
              <div className="alert alert-success" role="status">
                <CheckIcon size={17} />
                <span>{success}</span>
              </div>
            )}

            <button className="btn btn-primary btn-block btn-lg" disabled={busy}>
              {busy && <span className="spinner spinner-light" aria-hidden="true" />}
              {busy ? "Please wait…" : isRegister ? "Create account" : "Sign in"}
            </button>
          </form>

          <p className="auth-switch">
            {isRegister ? (
              <>
                Already have an account? <Link to="/signin">Sign in</Link>
              </>
            ) : (
              <>
                New here? <Link to="/register">Create an account</Link>
              </>
            )}
          </p>
          <p className="fine-print auth-fine-print">
            By continuing you agree that TrustCheck provides general health information only and is
            not a substitute for a doctor.
          </p>
        </div>
      </div>
    </div>
  );
}
