import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../App.jsx";

const FIELDS = [
  {
    key: "allow_history",
    title: "Save my conversation history",
    text: "When on, your messages and replies are stored so you can read them again. When off, nothing is saved.",
  },
  {
    key: "allow_profile_analysis",
    title: "Analyse my interaction pattern",
    text: "When on, TrustCheck looks at wording and the optional numbers to estimate an interaction profile. This is a behaviour label, not a psychology test.",
  },
  {
    key: "allow_research_use",
    title: "Allow anonymised use for research",
    text: "Off by default. Even when on, we never share your account details. This project uses synthetic data, so nothing is required here.",
  },
];

export default function Consent() {
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [consent, setConsent] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api("/api/consent")
      .then(setConsent)
      .catch((problem) => setError(problem.message));
  }, []);

  const save = async () => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const updated = await api("/api/consent", {
        method: "PUT",
        body: JSON.stringify({
          accept_terms: consent.accept_terms,
          allow_history: consent.allow_history,
          allow_profile_analysis: consent.allow_profile_analysis,
          allow_research_use: consent.allow_research_use,
        }),
      });
      setConsent(updated);
      setMessage("Your settings were saved.");
    } catch (problem) {
      setError(problem.message);
    } finally {
      setBusy(false);
    }
  };

  const clearHistory = async () => {
    if (!window.confirm("Delete every saved conversation? This cannot be undone.")) return;
    try {
      const result = await api("/api/conversations", { method: "DELETE" });
      setMessage(result.detail);
    } catch (problem) {
      setError(problem.message);
    }
  };

  const deleteAccount = async () => {
    const answer = window.prompt('This deletes your account and all data. Type DELETE to confirm.');
    if (answer !== "DELETE") return;
    try {
      await api("/api/auth/account", { method: "DELETE" });
      setUser(null);
      navigate("/");
    } catch (problem) {
      setError(problem.message);
    }
  };

  if (!consent) return <p className="page-loading">Loading your privacy settings…</p>;

  return (
    <div className="page narrow">
      <header className="page-head">
        <div>
          <h1>Privacy and consent</h1>
          <p className="muted">You choose what TrustCheck keeps. You can change this at any time.</p>
        </div>
      </header>

      {error && <div className="alert alert-error">{error}</div>}
      {message && <div className="alert alert-info">{message}</div>}

      <section className="card">
        <h2>Required before chatting</h2>
        <label className="check">
          <input
            type="checkbox"
            checked={consent.accept_terms}
            onChange={(event) => setConsent({ ...consent, accept_terms: event.target.checked })}
          />
          <span>
            I understand that TrustCheck gives general health information only. It does not
            diagnose, it is not a doctor, and in an emergency I must call my local emergency number.
          </span>
        </label>
        <p className="fine-print">
          Safety checks run on every message, even when the optional analysis below is off. They
          exist to protect you, not to profile you.
        </p>
      </section>

      <section className="card">
        <h2>Optional analysis</h2>
        {FIELDS.map((field) => (
          <label className="check" key={field.key}>
            <input
              type="checkbox"
              checked={Boolean(consent[field.key])}
              onChange={(event) => setConsent({ ...consent, [field.key]: event.target.checked })}
            />
            <span>
              <strong>{field.title}</strong>
              <br />
              {field.text}
            </span>
          </label>
        ))}
        <button className="btn btn-primary" onClick={save} disabled={busy}>
          {busy ? "Saving…" : "Save settings"}
        </button>
      </section>

      <section className="card">
        <h2>Your data</h2>
        <p className="muted small">
          No real medical records are stored. There is no advertising and no third-party tracking.
        </p>
        <div className="row-actions">
          <button className="btn btn-outline" onClick={clearHistory}>
            Delete all conversations
          </button>
          <button className="btn btn-danger" onClick={deleteAccount}>
            Delete my account
          </button>
        </div>
      </section>
    </div>
  );
}
