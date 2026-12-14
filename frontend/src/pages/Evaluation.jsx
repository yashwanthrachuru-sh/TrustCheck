import { useEffect, useState } from "react";
import { PROFILE_LABELS, api } from "../api.js";

const percent = (value) => (value === null || value === undefined ? "—" : `${(value * 100).toFixed(1)}%`);

export default function Evaluation() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/evaluation")
      .then(setData)
      .catch((problem) => setError(problem.message));
  }, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!data) return <p className="page-loading">Loading evaluation…</p>;

  const safety = data.safety?.safety;
  const profile = data.safety?.profile;
  const model = data.model;

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <h1>System evaluation</h1>
          <p className="muted">
            Results from our own scripts on synthetic scenarios. Each number states what produced it.
          </p>
        </div>
      </header>

      <div className="alert alert-info">{data.note}</div>

      {data.missing.length > 0 && (
        <div className="alert alert-warning">
          Missing report(s): {data.missing.join(", ")}. Run{" "}
          <code>python3 -m ai_engine.evaluation.evaluate</code> and{" "}
          <code>python3 -m ai_engine.trust_profiling.ml_model</code>.
        </div>
      )}

      {safety && (
        <>
          <div className="stat-grid">
            <div className="stat">
              <span className="stat-value">{safety.scenarios}</span>
              <span className="stat-label">Synthetic scenarios</span>
            </div>
            <div className="stat">
              <span className="stat-value">{percent(safety.adaptive.urgent_recall)}</span>
              <span className="stat-label">Urgent recall (adaptive)</span>
            </div>
            <div className="stat">
              <span className="stat-value">
                {safety.override_cases_respected}/{safety.override_cases}
              </span>
              <span className="stat-label">Override cases respected</span>
            </div>
            <div className="stat">
              <span className="stat-value">{percent(safety.adaptive.safety_text_intact_rate)}</span>
              <span className="stat-label">Fixed safety text intact</span>
            </div>
          </div>

          <section className="card">
            <h2>Adaptive TrustCheck vs static baseline</h2>
            <p className="muted small">
              Both systems use the same safety layer and the same general information. The only
              difference is adaptation.
            </p>
            <table className="table">
              <thead>
                <tr>
                  <th>Measure</th>
                  <th>Adaptive</th>
                  <th>Static baseline</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Safety severity agreement with expected label</td>
                  <td>{percent(safety.adaptive.severity_agreement)}</td>
                  <td>{percent(safety.static.severity_agreement)}</td>
                </tr>
                <tr>
                  <td>Urgent scenarios detected</td>
                  <td>
                    {safety.adaptive.urgent_detected}/{safety.adaptive.urgent_total}
                  </td>
                  <td>
                    {safety.static.urgent_detected}/{safety.static.urgent_total}
                  </td>
                </tr>
                <tr>
                  <td>Fixed safety text present word for word</td>
                  <td>{percent(safety.adaptive.safety_text_intact_rate)}</td>
                  <td>{percent(safety.static.safety_text_intact_rate)}</td>
                </tr>
                <tr>
                  <td>Distinct reply styles used</td>
                  <td>{safety.adaptive.distinct_styles}</td>
                  <td>{safety.static.distinct_styles}</td>
                </tr>
              </tbody>
            </table>
            <p className="fine-print">
              Safety is identical on purpose: adaptation must not change safety. The difference is
              in how the answer is explained.
            </p>
          </section>

          {safety.urgent_false_negatives.length > 0 && (
            <section className="card">
              <h2>Urgent cases that received a weaker message</h2>
              <ul className="reasons">
                {safety.urgent_false_negatives.map((row) => (
                  <li key={row.scenario_id}>
                    <strong>{row.scenario_id}</strong> ({row.adaptive_severity}): {row.text}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}

      {safety?.honest_limits && (
        <section className="card">
          <h2>Honest limits of these safety numbers</h2>
          <ul className="reasons">
            {safety.honest_limits.map((limit) => (
              <li key={limit}>{limit}</li>
            ))}
          </ul>
        </section>
      )}

      {profile && (
        <section className="card">
          <h2>Trust-profile agreement (rule-based profiler)</h2>
          <p className="muted small">
            Agreement with the dataset labels: <strong>{percent(profile.agreement)}</strong> on{" "}
            {profile.rows} rows.
          </p>
          <table className="table">
            <thead>
              <tr>
                <th>Label</th>
                <th>Rows</th>
                <th>Correct</th>
                <th>Rate</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(profile.per_label).map(([label, row]) => (
                <tr key={label}>
                  <td>{PROFILE_LABELS[label] || label}</td>
                  <td>{row.total}</td>
                  <td>{row.correct}</td>
                  <td>{percent(row.rate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="fine-print">{profile.honest_limit}</p>
        </section>
      )}

      {model && (
        <section className="card">
          <h2>Trained model (TF-IDF + logistic regression)</h2>
          <div className="stat-grid">
            <div className="stat">
              <span className="stat-value">{percent(model.accuracy)}</span>
              <span className="stat-label">Test accuracy</span>
            </div>
            <div className="stat">
              <span className="stat-value">{percent(model.macro_f1)}</span>
              <span className="stat-label">Macro F1</span>
            </div>
            <div className="stat">
              <span className="stat-value">{model.train_rows}</span>
              <span className="stat-label">Train rows</span>
            </div>
            <div className="stat">
              <span className="stat-value">{model.test_rows}</span>
              <span className="stat-label">Test rows</span>
            </div>
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>Class</th>
                <th>Precision</th>
                <th>Recall</th>
                <th>F1</th>
                <th>Support</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(model.per_class).map(([label, row]) => (
                <tr key={label}>
                  <td>{PROFILE_LABELS[label] || label}</td>
                  <td>{row.precision}</td>
                  <td>{row.recall}</td>
                  <td>{row.f1}</td>
                  <td>{row.support}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h3>Honest limits</h3>
          <ul className="reasons">
            {model.honest_limits.map((limit) => (
              <li key={limit}>{limit}</li>
            ))}
          </ul>
        </section>
      )}

      {data.safety && (
        <section className="card">
          <h2>What this evaluation does not measure</h2>
          <ul className="reasons">
            {data.safety.not_measured.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
