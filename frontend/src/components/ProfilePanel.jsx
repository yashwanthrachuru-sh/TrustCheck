import { PROFILE_LABELS } from "../api.js";

/**
 * The right-hand panel: the current estimate, the signals behind it, and the
 * trained-model comparison shown separately and clearly labelled.
 */
export default function ProfilePanel({ profile, ml }) {
  return (
    <aside className="chat-side">
      <div className="card">
        <h2>Interaction profile</h2>
        {!profile ? (
          <p className="muted small">
            The estimate appears after your first message. It describes how the conversation
            reads, not who you are.
          </p>
        ) : (
          <>
            <div className={`profile-pill profile-${profile.profile}`}>
              {PROFILE_LABELS[profile.profile] || profile.profile}
              <span className="evidence">{profile.evidence} evidence</span>
            </div>

            <p className="fine-print">
              Raw rule scores. A negative score means the signals point away from that pattern.
            </p>
            <div className="score-row">
              <span>Over-trusting score</span>
              <div className="bar">
                <div
                  className="bar-fill over"
                  style={{ width: `${Math.min(100, Math.max(0, profile.scores.over_trusting) * 8)}%` }}
                />
              </div>
              <strong>{profile.scores.over_trusting}</strong>
            </div>
            <div className="score-row">
              <span>Under-trusting score</span>
              <div className="bar">
                <div
                  className="bar-fill under"
                  style={{ width: `${Math.min(100, Math.max(0, profile.scores.under_trusting) * 8)}%` }}
                />
              </div>
              <strong>{profile.scores.under_trusting}</strong>
            </div>

            {profile.signals.length > 0 && (
              <>
                <h3>Signals found</h3>
                <ul className="signal-list">
                  {profile.signals.map((signal) => (
                    <li key={signal.name}>
                      <strong>{signal.name.replaceAll("_", " ")}</strong>
                      <span className="count">×{signal.count}</span>
                      <p className="muted small">{signal.description}</p>
                      <p className="small">
                        matched: {signal.matched.map((word) => `“${word}”`).join(", ")}
                      </p>
                    </li>
                  ))}
                </ul>
              </>
            )}

            <h3>Why</h3>
            <ul className="reasons">
              {profile.reasons.map((reason, index) => (
                <li key={index}>{reason}</li>
              ))}
            </ul>

            <p className="fine-print">{profile.method}</p>
            <p className="fine-print">{profile.disclaimer}</p>
          </>
        )}
      </div>

      <div className="card">
        <h2>Trained model comparison</h2>
        {!ml ? (
          <p className="muted small">
            This appears when the model is available and profile analysis is enabled.
          </p>
        ) : (
          <>
            <p>
              Model guess: <strong>{PROFILE_LABELS[ml.profile] || ml.profile}</strong>{" "}
              <span className="muted small">(top score {Math.round(ml.confidence * 100)}%)</span>
            </p>
            <ul className="probabilities">
              {Object.entries(ml.probabilities).map(([label, value]) => (
                <li key={label}>
                  <span>{PROFILE_LABELS[label] || label}</span>
                  <div className="bar">
                    <div className="bar-fill model" style={{ width: `${value * 100}%` }} />
                  </div>
                  <span className="small">{Math.round(value * 100)}%</span>
                </li>
              ))}
            </ul>
            <p className="fine-print">{ml.note}</p>
          </>
        )}
      </div>
    </aside>
  );
}
