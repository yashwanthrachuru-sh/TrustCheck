import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { PROFILE_LABELS, SEVERITY_LABELS, api } from "../api.js";

const SEVERITY_ORDER = ["urgent", "see_doctor_soon", "routine"];

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/insights")
      .then(setData)
      .catch((problem) => setError(problem.message));
  }, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!data) return <p className="page-loading">Loading your insights…</p>;

  const totalProfiles = Object.values(data.profile_counts).reduce((sum, value) => sum + value, 0);

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1>Your dashboard</h1>
          <p className="muted">
            Statistics from your own conversations. The profile counts are behaviour labels, not
            clinical results.
          </p>
        </div>
        <Link className="btn btn-outline" to="/evaluation">
          System evaluation
        </Link>
      </header>

      <div className="stat-grid">
        <div className="stat">
          <span className="stat-value">{data.conversations}</span>
          <span className="stat-label">Conversations</span>
        </div>
        <div className="stat">
          <span className="stat-value">{data.messages}</span>
          <span className="stat-label">Messages</span>
        </div>
        <div className="stat">
          <span className="stat-value">{data.safety_events}</span>
          <span className="stat-label">Safety notices raised</span>
        </div>
        <div className="stat">
          <span className="stat-value">{totalProfiles}</span>
          <span className="stat-label">Profile estimates</span>
        </div>
      </div>

      <div className="two-col">
        <section className="card">
          <h2>Profile estimates</h2>
          {totalProfiles === 0 ? (
            <p className="muted small">No estimates yet. Start a conversation to see them.</p>
          ) : (
            <ul className="distribution">
              {Object.entries(data.profile_counts).map(([label, count]) => (
                <li key={label}>
                  <span>{PROFILE_LABELS[label] || label}</span>
                  <div className="bar">
                    <div className="bar-fill model" style={{ width: `${(count / totalProfiles) * 100}%` }} />
                  </div>
                  <strong>{count}</strong>
                </li>
              ))}
            </ul>
          )}

          <h2>Safety notices</h2>
          {Object.keys(data.safety_by_severity).length === 0 ? (
            <p className="muted small">No safety notice has fired yet.</p>
          ) : (
            <ul className="distribution">
              {SEVERITY_ORDER.filter((severity) => data.safety_by_severity[severity]).map((severity) => (
                <li key={severity}>
                  <span>{SEVERITY_LABELS[severity]}</span>
                  <strong>{data.safety_by_severity[severity]}</strong>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <h2>Most frequent signals</h2>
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
      </div>

      <section className="card">
        <h2>Recent profile history</h2>
        {data.recent_profiles.length === 0 ? (
          <p className="muted small">Nothing yet.</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>When</th>
                <th>Profile</th>
                <th>Evidence</th>
                <th>Over score</th>
                <th>Under score</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_profiles.map((row) => (
                <tr key={row.id}>
                  <td>{new Date(row.created_at).toLocaleString()}</td>
                  <td>{PROFILE_LABELS[row.profile] || row.profile}</td>
                  <td>{row.evidence}</td>
                  <td>{row.over_score}</td>
                  <td>{row.under_score}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
