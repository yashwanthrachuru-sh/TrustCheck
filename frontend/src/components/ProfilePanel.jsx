import { PROFILE_LABELS } from "../api.js";
import { ActivityIcon, InfoIcon, ShieldIcon, SparklesIcon } from "./Icons.jsx";

const scoreWidth = (value) => `${Math.min(100, Math.max(0, value) * 8)}%`;

/**
 * The right-hand panel: the current estimate, the signals behind it, and the
 * trained-model comparison shown separately and clearly labelled.
 */
export default function ProfilePanel({ profile, ml }) {
  const label = profile ? PROFILE_LABELS[profile.profile] || profile.profile : "";
  const uncertain = profile && (profile.profile === "uncertain" || profile.evidence === "low");

  return (
    <aside className="chat-side" aria-label="Interaction profile">
      <div className="card profile-card-panel">
        <div className="card-head">
          <span className="card-icon">
            <ActivityIcon size={18} />
          </span>
          <h2>Tentative communication profile</h2>
        </div>

        {!profile ? (
          <div className="empty-mini">
            <p className="muted small">
              The estimate appears after your first message. It describes how the conversation
              reads, not who you are.
            </p>
          </div>
        ) : (
          <>
            <div className={`profile-pill profile-${profile.profile}`}>
              <span className="profile-dot" aria-hidden="true" />
              <span>{label}</span>
              <span className="evidence">{profile.evidence} evidence</span>
            </div>
            {typeof profile.confidence === "number" && (
              <p className="fine-print profile-confidence">
                Rule confidence: {Math.round(profile.confidence * 100)}%
                {profile.trajectory === "changing" ? " · pattern is changing between turns" : ""}
                {" "}· a tentative preference estimate, not a fixed label.
              </p>
            )}

            {uncertain && (
              <div className="alert alert-info compact">
                <InfoIcon size={16} />
                <span>
                  Not enough evidence to choose a pattern. This is the honest “uncertain” answer.
                </span>
              </div>
            )}

            <div className="score-block">
              <p className="fine-print">
                Rule scores. A negative score means the signals point away from that pattern.
              </p>
              <div className="score-row">
                <span>Over-trusting</span>
                <div className="bar" aria-hidden="true">
                  <div className="bar-fill over" style={{ width: scoreWidth(profile.scores.over_trusting) }} />
                </div>
                <strong>{profile.scores.over_trusting}</strong>
              </div>
              <div className="score-row">
                <span>Under-trusting</span>
                <div className="bar" aria-hidden="true">
                  <div className="bar-fill under" style={{ width: scoreWidth(profile.scores.under_trusting) }} />
                </div>
                <strong>{profile.scores.under_trusting}</strong>
              </div>
            </div>

            {profile.signals.length > 0 && (
              <>
                <h3 className="section-label">Signals found</h3>
                <ul className="signal-list">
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
              </>
            )}

            <h3 className="section-label">Why this estimate</h3>
            <ul className="reasons">
              {profile.reasons.map((reason, index) => (
                <li key={index}>{reason}</li>
              ))}
            </ul>

            <div className="disclaimer-box">
              <ShieldIcon size={15} />
              <div>
                <p className="fine-print">{profile.method}</p>
                <p className="fine-print">{profile.disclaimer}</p>
              </div>
            </div>
          </>
        )}
      </div>

      <div className="card profile-card-panel">
        <div className="card-head">
          <span className="card-icon card-icon-violet">
            <SparklesIcon size={18} />
          </span>
          <h2>Trained model comparison</h2>
        </div>
        {!ml ? (
          <p className="muted small">
            This appears when the model is available and profile analysis is enabled.
          </p>
        ) : (
          <>
            <p className="model-guess">
              Model guess: <strong>{PROFILE_LABELS[ml.profile] || ml.profile}</strong>{" "}
              <span className="muted small">(top score {Math.round(ml.confidence * 100)}%)</span>
            </p>
            <ul className="probabilities">
              {Object.entries(ml.probabilities).map(([label, value]) => (
                <li key={label}>
                  <span>{PROFILE_LABELS[label] || label}</span>
                  <div className="bar" aria-hidden="true">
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
