import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { PROFILE_LABELS, api } from "../api.js";
import {
  ActivityIcon,
  AlertIcon,
  ArrowRightIcon,
  InfoIcon,
  ShieldIcon,
  UserIcon,
} from "../components/Icons.jsx";

const formatDate = (value) =>
  new Date(value).toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

export default function Profile() {
  const [profile, setProfile] = useState(null);
  const [insights, setInsights] = useState(null);
  const [consent, setConsent] = useState(null);
  const [conversationTitle, setConversationTitle] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [insightData, conversations, consentData] = await Promise.all([
          api("/api/insights"),
          api("/api/conversations"),
          api("/api/consent"),
        ]);
        if (!active) return;
        setInsights(insightData);
        setConsent(consentData);

        if (conversations.length > 0) {
          const latest = conversations[0];
          setConversationTitle(latest.title);
          const detail = await api(`/api/conversations/${latest.id}`);
          if (!active) return;

          const snapshot = detail.profiles?.[detail.profiles.length - 1];
          const lastAssistant = [...detail.messages]
            .reverse()
            .find((message) => message.role === "assistant" && message.signals?.length);

          if (snapshot) {
            const signalTotal = (lastAssistant?.signals || []).reduce(
              (sum, signal) => sum + (signal.count || 0),
              0
            );
            setProfile({
              profile: snapshot.profile,
              evidence: snapshot.evidence,
              scores: {
                over_trusting: snapshot.over_score,
                under_trusting: snapshot.under_score,
              },
              signals: lastAssistant?.signals || [],
              reasons: [
                `Over-trusting rule score: ${snapshot.over_score}. Under-trusting rule score: ${snapshot.under_score}.`,
                signalTotal > 0
                  ? `${signalTotal} interaction signal(s) were found in the latest message list.`
                  : "No strong interaction signal was found in the latest message, so evidence is limited.",
                `Evidence level recorded for this estimate: ${snapshot.evidence}.`,
                "New messages in this conversation change the estimate.",
              ],
              method: "Rule-based hand-written scoring on wording and optional numbers. Not a trained model and not a clinical test.",
              disclaimer:
                "This is an estimate of how the conversation reads. It is not a diagnosis or a measure of any mental health condition.",
            });
          }
        }
      } catch (problem) {
        if (active) setError(problem.message);
      } finally {
        if (active) setLoading(false);
      }
    })();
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
  if (loading) {
    return (
      <div className="page-loading" role="status">
        <span className="spinner" aria-hidden="true" />
        Loading your trust profile…
      </div>
    );
  }

  const analysisOff = consent && !consent.allow_profile_analysis;

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <span className="eyebrow">Interaction profile</span>
          <h1>Trust profile dashboard</h1>
          <p className="muted">
            How your latest conversation reads, the signals behind it, and how much evidence there
            is. This is a behaviour label, not a psychological or medical diagnosis.
          </p>
        </div>
        <div className="page-actions">
          <Link className="btn btn-primary" to="/chat">
            Continue in chat
            <ArrowRightIcon size={16} />
          </Link>
        </div>
      </header>

      {analysisOff && (
        <div className="alert alert-info">
          <InfoIcon size={17} />
          <span>
            Profile analysis is turned off in your privacy settings. Turn it on in{" "}
            <Link to="/privacy">Privacy</Link> to see a new estimate.
          </span>
        </div>
      )}

      {!profile ? (
        <div className="card empty-state">
          <span className="empty-icon">
            <UserIcon size={26} />
          </span>
          <h2>No profile estimate yet</h2>
          <p className="muted">
            Send a message in a conversation with profile analysis enabled. TrustCheck will show
            the pattern, the signals it used, and whether the evidence is strong enough to choose
            one.
          </p>
          <Link className="btn btn-primary" to="/chat">
            Start a conversation
          </Link>
        </div>
      ) : (
        <div className="profile-layout-single">
          <div className="profile-layout-main">
            <section className="card">
              <div className="card-head">
                <span className="card-icon">
                  <ActivityIcon size={17} />
                </span>
                <h2>Latest estimate</h2>
              </div>
              <p className="muted small">
                From your most recent conversation
                {conversationTitle ? (
                  <>
                    : <strong>{conversationTitle}</strong>
                  </>
                ) : null}
                .
              </p>
              <div className="profile-summary">
                <div className={`profile-pill profile-${profile.profile}`}>
                  <span className="profile-dot" aria-hidden="true" />
                  <span>{PROFILE_LABELS[profile.profile] || profile.profile}</span>
                  <span className="evidence">{profile.evidence} evidence</span>
                </div>
              </div>
              <div className="score-block">
                <div className="score-row">
                  <span>Over-trusting score</span>
                  <div className="bar" aria-hidden="true">
                    <div
                      className="bar-fill over"
                      style={{
                        width: `${Math.min(100, Math.max(0, profile.scores.over_trusting) * 8)}%`,
                      }}
                    />
                  </div>
                  <strong>{profile.scores.over_trusting}</strong>
                </div>
                <div className="score-row">
                  <span>Under-trusting score</span>
                  <div className="bar" aria-hidden="true">
                    <div
                      className="bar-fill under"
                      style={{
                        width: `${Math.min(100, Math.max(0, profile.scores.under_trusting) * 8)}%`,
                      }}
                    />
                  </div>
                  <strong>{profile.scores.under_trusting}</strong>
                </div>
              </div>
            </section>

            <section className="card">
              <div className="card-head">
                <span className="card-icon card-icon-violet">
                  <ShieldIcon size={17} />
                </span>
                <h2>How the signals contributed</h2>
              </div>
              {profile.signals.length === 0 ? (
                <p className="muted small">
                  No interaction signal was strong enough in the latest message. When evidence is
                  insufficient, TrustCheck chooses “uncertain” instead of guessing.
                </p>
              ) : (
                <ul className="signal-list signal-list-detail">
                  {profile.signals.map((signal) => (
                    <li key={signal.name}>
                      <div className="signal-head">
                        <strong>{signal.name.replaceAll("_", " ")}</strong>
                        <span className="count">×{signal.count}</span>
                      </div>
                      <p className="muted small">{signal.description}</p>
                      <p className="small signal-matched">
                        matched: {signal.matched.map((word) => `“${word}”`).join(", ")}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
              <h3 className="section-label">Why this estimate</h3>
              <ul className="reasons">
                {profile.reasons.map((reason, index) => (
                  <li key={index}>{reason}</li>
                ))}
              </ul>
              <div className="disclaimer-box">
                <InfoIcon size={15} />
                <div>
                  <p className="fine-print">{profile.method}</p>
                  <p className="fine-print">{profile.disclaimer}</p>
                </div>
              </div>
            </section>

            <section className="card">
              <div className="card-head">
                <span className="card-icon card-icon-amber">
                  <InfoIcon size={17} />
                </span>
                <h2>When evidence is uncertain</h2>
              </div>
              <ul className="reasons">
                <li>
                  The estimate is based only on limited wording and optional numbers. A single
                  short message is weak evidence.
                </li>
                <li>
                  When the signals do not clearly point to a pattern, the system answers
                  “uncertain” and asks for a little more detail.
                </li>
                <li>
                  A low evidence label means “do not rely on this label yet”, not “you are this
                  type of person”.
                </li>
                <li>
                  No profile result changes the safety rules or the general health facts.
                </li>
              </ul>
            </section>
          </div>

        </div>
      )}

      <section className="card">
        <div className="card-head">
          <span className="card-icon">
            <ActivityIcon size={17} />
          </span>
          <h2>Recent profile history</h2>
        </div>
        {!insights || insights.recent_profiles.length === 0 ? (
          <p className="muted small">No saved profile snapshots yet.</p>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>When</th>
                  <th>Profile</th>
                  <th>Evidence</th>
                  <th>Over-trusting score</th>
                  <th>Under-trusting score</th>
                </tr>
              </thead>
              <tbody>
                {insights.recent_profiles.map((row) => (
                  <tr key={row.id}>
                    <td>{formatDate(row.created_at)}</td>
                    <td>
                      <span className={`tag tag-profile-${row.profile}`}>
                        {PROFILE_LABELS[row.profile] || row.profile}
                      </span>
                    </td>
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
  );
}
