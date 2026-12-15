import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { PROFILE_LABELS, SEVERITY_LABELS, api } from "../api.js";
import { useAuth } from "../App.jsx";
import {
  ActivityIcon,
  AlertIcon,
  ArrowRightIcon,
  ChartIcon,
  HistoryIcon,
  MessageIcon,
  PlusIcon,
  ShieldIcon,
  UserIcon,
} from "../components/Icons.jsx";

const SEVERITY_ORDER = ["urgent", "see_doctor_soon", "routine"];

const formatDate = (value) =>
  new Date(value).toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [conversations, setConversations] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([api("/api/insights"), api("/api/conversations")])
      .then(([insights, conversationRows]) => {
        if (!active) return;
        setData(insights);
        setConversations(conversationRows);
      })
      .catch((problem) => {
        if (active) setError(problem.message);
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) {
    return (
      <div className="alert alert-error" role="alert">
        <AlertIcon size={17} />
        <span>{error}</span>
      </div>
    );
  }
  if (!data) {
    return (
      <div className="page-loading" role="status">
        <span className="spinner" aria-hidden="true" />
        Loading your insights…
      </div>
    );
  }

  const totalProfiles = Object.values(data.profile_counts).reduce((sum, value) => sum + value, 0);
  const firstName = (user?.display_name || "there").split(" ")[0];
  const routineCount = data.safety_by_severity?.routine || 0;

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <span className="eyebrow">Overview</span>
          <h1>Welcome back, {firstName}</h1>
          <p className="muted">
            Statistics from your own conversations. Profile counts are behaviour labels, not
            clinical results.
          </p>
        </div>
        <div className="page-actions">
          <Link className="btn btn-primary" to="/chat">
            <PlusIcon size={16} />
            New conversation
          </Link>
          <Link className="btn btn-outline" to="/profile">
            <UserIcon size={16} />
            Trust profile
          </Link>
        </div>
      </header>

      <div className="stat-grid">
        <div className="stat">
          <span className="stat-icon">
            <MessageIcon size={19} />
          </span>
          <span className="stat-value">{data.conversations}</span>
          <span className="stat-label">Conversations</span>
        </div>
        <div className="stat">
          <span className="stat-icon">
            <ActivityIcon size={19} />
          </span>
          <span className="stat-value">{data.messages}</span>
          <span className="stat-label">Messages</span>
        </div>
        <div className="stat">
          <span className="stat-icon stat-icon-warn">
            <ShieldIcon size={19} />
          </span>
          <span className="stat-value">{data.safety_events}</span>
          <span className="stat-label">Safety notices raised</span>
        </div>
        <div className="stat">
          <span className="stat-icon stat-icon-violet">
            <ChartIcon size={19} />
          </span>
          <span className="stat-value">{totalProfiles}</span>
          <span className="stat-label">Profile estimates</span>
        </div>
      </div>

      <div className="quick-actions">
        <Link className="quick-action" to="/chat">
          <span className="quick-action-icon">
            <MessageIcon size={20} />
          </span>
          <div>
            <strong>Start a conversation</strong>
            <span>Describe a symptom in your own words.</span>
          </div>
          <ArrowRightIcon size={18} />
        </Link>
        <Link className="quick-action" to="/history">
          <span className="quick-action-icon quick-action-icon-violet">
            <HistoryIcon size={20} />
          </span>
          <div>
            <strong>Open history</strong>
            <span>Read or delete saved conversations.</span>
          </div>
          <ArrowRightIcon size={18} />
        </Link>
        <Link className="quick-action" to="/evaluation">
          <span className="quick-action-icon quick-action-icon-amber">
            <ChartIcon size={20} />
          </span>
          <div>
            <strong>System evaluation</strong>
            <span>See safety and model results with limits.</span>
          </div>
          <ArrowRightIcon size={18} />
        </Link>
      </div>

      <div className="two-col">
        <section className="card">
          <div className="card-head">
            <span className="card-icon">
              <HistoryIcon size={17} />
            </span>
            <h2>Recent conversations</h2>
          </div>
          {conversations.length === 0 ? (
            <div className="empty-mini">
              <p className="muted small">
                No saved conversations yet. Start one and it will appear here.
              </p>
              <Link className="btn btn-outline btn-sm" to="/chat">
                Start now
              </Link>
            </div>
          ) : (
            <ul className="recent-list">
              {conversations.slice(0, 5).map((row) => (
                <li key={row.id}>
                  <Link to={`/chat/${row.id}`} className="recent-item">
                    <span className="recent-item-title">{row.title}</span>
                    <span className="recent-item-meta">
                      {row.message_count} messages · {formatDate(row.updated_at)}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
          {conversations.length > 5 && (
            <Link to="/history" className="text-link">
              View all conversations <ArrowRightIcon size={14} />
            </Link>
          )}
        </section>

        <section className="card">
          <div className="card-head">
            <span className="card-icon card-icon-violet">
              <ActivityIcon size={17} />
            </span>
            <h2>Trust interaction summary</h2>
          </div>
          {totalProfiles === 0 ? (
            <p className="muted small">
              No estimates yet. Enable profile analysis in privacy settings and start a
              conversation.
            </p>
          ) : (
            <ul className="distribution">
              {Object.entries(data.profile_counts).map(([label, count]) => (
                <li key={label}>
                  <span>{PROFILE_LABELS[label] || label}</span>
                  <div className="bar" aria-hidden="true">
                    <div
                      className="bar-fill model"
                      style={{ width: `${(count / totalProfiles) * 100}%` }}
                    />
                  </div>
                  <strong>{count}</strong>
                </li>
              ))}
            </ul>
          )}

          <h3 className="section-label">Safety notices</h3>
          {Object.keys(data.safety_by_severity).filter((key) => key !== "routine").length === 0 &&
          routineCount === 0 ? (
            <p className="muted small">No safety notice has been raised yet.</p>
          ) : (
            <ul className="distribution">
              {SEVERITY_ORDER.filter((severity) => data.safety_by_severity[severity]).map(
                (severity) => (
                  <li key={severity}>
                    <span>{SEVERITY_LABELS[severity]}</span>
                    <strong>{data.safety_by_severity[severity]}</strong>
                  </li>
                )
              )}
            </ul>
          )}
        </section>
      </div>

      <div className="two-col">
        <section className="card">
          <div className="card-head">
            <span className="card-icon card-icon-amber">
              <ShieldIcon size={17} />
            </span>
            <h2>Most frequent signals</h2>
          </div>
          {data.top_signals.length === 0 ? (
            <p className="muted small">No signals recorded yet.</p>
          ) : (
            <ul className="distribution">
              {data.top_signals.map((signal) => (
                <li key={signal.name}>
                  <span>{signal.name.replaceAll("_", " ")}</span>
                  <strong>{signal.count}</strong>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <div className="card-head">
            <span className="card-icon card-icon-violet">
              <ChartIcon size={17} />
            </span>
            <h2>Recent profile history</h2>
          </div>
          {data.recent_profiles.length === 0 ? (
            <p className="muted small">Nothing yet.</p>
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>When</th>
                    <th>Profile</th>
                    <th>Evidence</th>
                    <th>Over</th>
                    <th>Under</th>
                  </tr>
                </thead>
                <tbody>
                  {data.recent_profiles.slice(0, 6).map((row) => (
                    <tr key={row.id}>
                      <td>{formatDate(row.created_at)}</td>
                      <td>{PROFILE_LABELS[row.profile] || row.profile}</td>
                      <td>{row.evidence}</td>
                      <td>{row.over_score}</td>
                      <td>{row.under_score}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
