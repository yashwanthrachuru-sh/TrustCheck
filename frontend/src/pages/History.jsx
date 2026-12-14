import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";

const formatDate = (value) => new Date(value).toLocaleString();

export default function History() {
  const [conversations, setConversations] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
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
    try {
      await api(`/api/conversations/${id}`, { method: "DELETE" });
      setConversations((current) => current.filter((row) => row.id !== id));
    } catch (problem) {
      setError(problem.message);
    }
  };

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1>Your conversations</h1>
          <p className="muted">Only your own conversations are shown.</p>
        </div>
        <Link className="btn btn-primary" to="/chat">
          New conversation
        </Link>
      </header>

      {error && <div className="alert alert-error">{error}</div>}

      {loading ? (
        <p className="muted">Loading…</p>
      ) : conversations.length === 0 ? (
        <div className="card empty-state">
          <h2>No saved conversations yet</h2>
          <p className="muted">
            Start a conversation and it will appear here. If you turned history saving off, nothing
            is stored.
          </p>
          <Link className="btn btn-primary" to="/chat">
            Start now
          </Link>
        </div>
      ) : (
        <div className="conversation-list">
          {conversations.map((row) => (
            <article className="card conversation-row" key={row.id}>
              <div>
                <h3>{row.title}</h3>
                <p className="muted small">
                  {row.message_count} messages · last update {formatDate(row.updated_at)}
                </p>
              </div>
              <div className="row-actions">
                <Link className="btn btn-outline" to={`/chat/${row.id}`}>
                  Open
                </Link>
                <button className="btn btn-danger" onClick={() => remove(row.id)}>
                  Delete
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
