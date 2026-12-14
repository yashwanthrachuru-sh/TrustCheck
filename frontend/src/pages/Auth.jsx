import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../App.jsx";

/** One page for sign in and sign up. `mode` decides which form shows. */
export default function Auth({ mode }) {
  const isRegister = mode === "register";
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from || "/chat";

  const [form, setForm] = useState({ email: "", display_name: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const path = isRegister ? "/api/auth/register" : "/api/auth/login";
      const body = isRegister
        ? { email: form.email, display_name: form.display_name, password: form.password }
        : { email: form.email, password: form.password };

      const user = await api(path, { method: "POST", body: JSON.stringify(body) });
      setUser(user);
      navigate(isRegister ? "/privacy" : redirectTo, { replace: true });
    } catch (problem) {
      setError(problem.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="card auth-card">
        <h1>{isRegister ? "Create your account" : "Welcome back"}</h1>
        <p className="muted">
          {isRegister
            ? "You will choose your privacy settings on the next screen."
            : "Sign in to continue your conversations."}
        </p>

        <form onSubmit={submit} className="form">
          {isRegister && (
            <label>
              Display name
              <input value={form.display_name} onChange={update("display_name")} minLength={2} required />
            </label>
          )}
          <label>
            Email
            <input type="email" value={form.email} onChange={update("email")} required />
          </label>
          <label>
            Password
            <input
              type="password"
              value={form.password}
              onChange={update("password")}
              minLength={8}
              required
              autoComplete={isRegister ? "new-password" : "current-password"}
            />
            {isRegister && <small className="muted">At least 8 characters.</small>}
          </label>

          {error && <div className="alert alert-error">{error}</div>}

          <button className="btn btn-primary btn-block" disabled={busy}>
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
      </div>
    </div>
  );
}
