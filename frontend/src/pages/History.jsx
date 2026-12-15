import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { SkeletonPage } from "../components/Skeleton.jsx";
import { useToast } from "../components/Toast.jsx";
import {
  AlertIcon,
  ArrowRightIcon,
  ClockIcon,
  HistoryIcon,
  MessageIcon,
  PlusIcon,
  TrashIcon,
} from "../components/Icons.jsx";

const formatDate = (value) =>
  new Date(value).toLocaleString([], {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

export default function History() {
  const [conversations, setConversations] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState(null);
  const toast = useToast();

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setConversations(await api("/api/conversations"));
    } catch (problem) {
      setError(problem.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const remove = async (id) => {
    if (!window.confirm("Delete this conversation? This cannot be undone.")) return;
    setDeletingId(id);
    setError("");
    try {
      await api(`/api/conversations/${id}`, { method: "DELETE" });
      setConversations((current) => current.filter((row) => row.id !== id));
      toast?.push("Conversation deleted.", "success");
    } catch (problem) {
      setError(problem.message);
      toast?.push(problem.message, "error");
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <span className="eyebrow">Conversations</span>
          <h1>Your conversation history</h1>
          <p className="muted">
            Only your own conversations are shown. Delete any conversation at any time.
          </p>
        </div>
        <div className="page-actions">
          <Link className="btn btn-primary" to="/chat">
            <PlusIcon size={16} />
            New conversation
          </Link>
        </div>
      </header>

      {error && (
        <div className="alert alert-error" role="alert">
          <AlertIcon size={17} />
          <span>
            {error}{" "}
            <button type="button" className="link-button" onClick={load}>
              Try again
            </button>
          </span>
        </div>
      )}

      {loading ? (
        <SkeletonPage cards={2} label="Loading conversations…" />
      ) : conversations.length === 0 ? (
        <div className="card empty-state">
          <span className="empty-icon">
            <HistoryIcon size={26} />
          </span>
          <h2>No saved conversations yet</h2>
          <p className="muted">
            Start a conversation and it will appear here. If you turned history saving off in
            privacy settings, nothing is stored.
          </p>
          <Link className="btn btn-primary" to="/chat">
            Start a conversation
          </Link>
        </div>
      ) : (
        <>
          <p className="muted small list-count">
            {conversations.length} saved conversation{conversations.length === 1 ? "" : "s"}
          </p>
          <div className="conversation-list">
            {conversations.map((row) => (
              <article className="card conversation-row" key={row.id}>
                <span className="conversation-icon">
                  <MessageIcon size={20} />
                </span>
                <div className="conversation-copy">
                  <h3>{row.title}</h3>
                  <p className="muted small conversation-meta">
                    <span>
                      <ClockIcon size={13} /> {formatDate(row.updated_at)}
                    </span>
                    <span>{row.message_count} messages</span>
                  </p>
                </div>
                <div className="row-actions">
                  <Link className="btn btn-outline btn-sm" to={`/chat/${row.id}`}>
                    Open
                    <ArrowRightIcon size={14} />
                  </Link>
                  <button
                    type="button"
                    className="btn btn-danger btn-sm"
                    onClick={() => remove(row.id)}
                    disabled={deletingId === row.id}
                  >
                    <TrashIcon size={14} />
                    {deletingId === row.id ? "Deleting…" : "Delete"}
                  </button>
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
