import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../App.jsx";
import { SkeletonPage } from "../components/Skeleton.jsx";
import { useToast } from "../components/Toast.jsx";
import {
  AlertIcon,
  CheckIcon,
  ClockIcon,
  InfoIcon,
  LockIcon,
  ShieldIcon,
  TrashIcon,
} from "../components/Icons.jsx";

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

const DATA_ITEMS = [
  {
    title: "Account details",
    text: "Your email address and display name. Used only to sign you in and show your own data.",
  },
  {
    title: "Conversation messages",
    text: "Only when history saving is on. Used to show your history and to let the profile read earlier turns.",
  },
  {
    title: "Optional interaction numbers",
    text: "Only if you enter them and profile analysis is on. Confidence, sources checked, and source request.",
  },
  {
    title: "Safety events",
    text: "When history is on, the severity of a safety notice is recorded so the dashboard can show counts. Safety checks always run.",
  },
];

const formatDate = (value) =>
  new Date(value).toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

export default function Consent() {
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const toast = useToast();
  const [consent, setConsent] = useState(null);
  const [conversations, setConversations] = useState([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [loadError, setLoadError] = useState("");

  const loadConversations = async () => {
    try {
      setConversations(await api("/api/conversations"));
    } catch (problem) {
      setLoadError(problem.message);
    }
  };

  useEffect(() => {
    let active = true;
    api("/api/consent")
      .then((data) => {
        if (active) setConsent(data);
      })
      .catch((problem) => {
        if (active) setLoadError(problem.message);
      });
    loadConversations();
    return () => {
      active = false;
    };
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
      setMessage("Your privacy settings were saved.");
      toast?.push("Privacy settings saved.", "success");
    } catch (problem) {
      setError(problem.message);
      toast?.push(problem.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const removeConversation = async (id) => {
    if (!window.confirm("Delete this conversation? This cannot be undone.")) return;
    setDeletingId(id);
    setError("");
    setMessage("");
    try {
      await api(`/api/conversations/${id}`, { method: "DELETE" });
      setConversations((current) => current.filter((row) => row.id !== id));
      setMessage("Conversation deleted.");
      toast?.push("Conversation deleted.", "success");
    } catch (problem) {
      setError(problem.message);
    } finally {
      setDeletingId(null);
    }
  };

  const clearHistory = async () => {
    if (!window.confirm("Delete every saved conversation? This cannot be undone.")) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const result = await api("/api/conversations", { method: "DELETE" });
      setConversations([]);
      setMessage(result.detail);
    } catch (problem) {
      setError(problem.message);
    } finally {
      setBusy(false);
    }
  };

  const deleteAccount = async () => {
    const answer = window.prompt("This deletes your account and all data. Type DELETE to confirm.");
    if (answer !== "DELETE") return;
    setBusy(true);
    setError("");
    try {
      await api("/api/auth/account", { method: "DELETE" });
      setUser(null);
      navigate("/");
    } catch (problem) {
      setError(problem.message);
      setBusy(false);
    }
  };

  if (!consent && loadError) {
    return (
      <div className="alert alert-error" role="alert">
        <AlertIcon size={17} />
        <span>{loadError}</span>
      </div>
    );
  }
  if (!consent) {
    return <SkeletonPage cards={3} label="Loading your privacy settings…" />;
  }

  return (
    <div className="page narrow">
      <header className="page-head">
        <div>
          <span className="eyebrow">Privacy</span>
          <h1>Privacy and consent</h1>
          <p className="muted">
            You choose what TrustCheck keeps. You can change this at any time.
          </p>
        </div>
        <Link className="btn btn-outline btn-sm" to="/chat">
          Back to chat
        </Link>
      </header>

      {location.state?.justRegistered && !message && (
        <div className="alert alert-success" role="status">
          <CheckIcon size={17} />
          <span>
            Your account is ready. Accept the safety notice below to start chatting.
          </span>
        </div>
      )}
      {error && (
        <div className="alert alert-error" role="alert">
          <AlertIcon size={17} />
          <span>{error}</span>
        </div>
      )}
      {message && (
        <div className="alert alert-success" role="status">
          <CheckIcon size={17} />
          <span>{message}</span>
        </div>
      )}

      <section className="card consent-card">
        <div className="card-head">
          <span className="card-icon card-icon-amber">
            <ShieldIcon size={17} />
          </span>
          <h2>Required before chatting</h2>
        </div>
        <label className="check">
          <input
            type="checkbox"
            checked={consent.accept_terms}
            onChange={(event) => setConsent({ ...consent, accept_terms: event.target.checked })}
          />
          <span>
            I understand that TrustCheck gives general health information only. It does not
            diagnose, it is not a doctor, and in an emergency I must call my local emergency
            number.
          </span>
        </label>
        <p className="fine-print">
          Safety checks run on every message, even when the optional analysis below is off. They
          exist to protect you, not to profile you.
        </p>
      </section>

      <section className="card">
        <div className="card-head">
          <span className="card-icon">
            <LockIcon size={17} />
          </span>
          <h2>Optional analysis and storage</h2>
        </div>
        {FIELDS.map((field) => (
          <label className="check check-toggle" key={field.key}>
            <input
              type="checkbox"
              checked={Boolean(consent[field.key])}
              onChange={(event) => setConsent({ ...consent, [field.key]: event.target.checked })}
            />
            <span>
              <strong>{field.title}</strong>
              <span className="check-text">{field.text}</span>
            </span>
          </label>
        ))}
        <div className="card-actions">
          <button type="button" className="btn btn-primary" onClick={save} disabled={busy}>
            {busy && <span className="spinner spinner-light" aria-hidden="true" />}
            {busy ? "Saving…" : "Save settings"}
          </button>
          {!consent.accept_terms && (
            <span className="muted small">Accept the required notice to start chatting.</span>
          )}
        </div>
      </section>

      <section className="card">
        <div className="card-head">
          <span className="card-icon card-icon-violet">
            <InfoIcon size={17} />
          </span>
          <h2>What we collect and why</h2>
        </div>
        <ul className="data-list">
          {DATA_ITEMS.map((item) => (
            <li key={item.title}>
              <strong>{item.title}</strong>
              <p className="muted small">{item.text}</p>
            </li>
          ))}
        </ul>
        <p className="fine-print">
          No real medical records are stored. There is no advertising and no third-party tracking.
          We do not ask for your exact age, address, or any health record.
        </p>
      </section>

      <section className="card">
        <div className="card-head">
          <span className="card-icon card-icon-amber">
            <ClockIcon size={17} />
          </span>
          <h2>Conversation data</h2>
        </div>
        {loadError && <div className="alert alert-info">{loadError}</div>}
        {conversations.length === 0 ? (
          <p className="muted small">No saved conversations. Nothing to delete.</p>
        ) : (
          <>
            <ul className="privacy-conversation-list">
              {conversations.map((row) => (
                <li key={row.id}>
                  <div>
                    <strong>{row.title}</strong>
                    <span className="muted small">
                      {row.message_count} messages · {formatDate(row.updated_at)}
                    </span>
                  </div>
                  <button
                    type="button"
                    className="btn btn-danger btn-sm"
                    onClick={() => removeConversation(row.id)}
                    disabled={deletingId === row.id || busy}
                  >
                    <TrashIcon size={14} />
                    {deletingId === row.id ? "Deleting…" : "Delete"}
                  </button>
                </li>
              ))}
            </ul>
            <div className="card-actions">
              <button type="button" className="btn btn-outline" onClick={clearHistory} disabled={busy}>
                Delete all conversations
              </button>
            </div>
          </>
        )}
      </section>

      <section className="card danger-card">
        <div className="card-head">
          <span className="card-icon card-icon-danger">
            <AlertIcon size={17} />
          </span>
          <h2>Delete my account</h2>
        </div>
        <p className="muted small">
          This removes your account, consent record, conversations, messages, profile snapshots
          and safety events. It cannot be undone.
        </p>
        <button type="button" className="btn btn-danger" onClick={deleteAccount} disabled={busy}>
          <TrashIcon size={15} />
          Delete my account
        </button>
      </section>
    </div>
  );
}
