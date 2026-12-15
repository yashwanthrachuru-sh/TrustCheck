import { useEffect, useState } from "react";
import { PROFILE_LABELS, api } from "../api.js";
import {
  AlertIcon,
  ChartIcon,
  CheckIcon,
  InfoIcon,
  ShieldIcon,
  SparklesIcon,
} from "../components/Icons.jsx";

const percent = (value) =>
  value === null || value === undefined ? "—" : `${(value * 100).toFixed(1)}%`;

const CATEGORY_LABELS = {
  direct: "Direct statements",
  paraphrase: "Paraphrases",
  negation: "Negation and doubt",
  ambiguous: "Ambiguous wording",
  multiple: "Multiple symptoms",
  style: "Informal typing style",
};

export default function Evaluation() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/evaluation")
      .then(setData)
      .catch((problem) => setError(problem.message));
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
        Loading evaluation results…
      </div>
    );
  }

  const safety = data.safety?.safety;
  const profile = data.safety?.profile;
  const model = data.model;
  const heldout = data.heldout;

  const heldoutFalseNegatives = heldout
    ? heldout.rows.filter((row) => row.expected === "urgent" && row.actual !== "urgent")
    : [];
  const heldoutFalsePositives = heldout
    ? heldout.rows.filter((row) => row.actual === "urgent" && row.expected !== "urgent")
    : [];

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <span className="eyebrow">Evaluation</span>
          <h1>System evaluation</h1>
          <p className="muted">
            Results from our own scripts on synthetic scenarios. Each number states what produced
            it.
          </p>
        </div>
      </header>

      <div className="alert alert-info">
        <InfoIcon size={17} />
        <span>{data.note}</span>
      </div>

      {data.missing.length > 0 && (
        <div className="alert alert-warning" role="alert">
          <AlertIcon size={17} />
          <span>
            Missing report(s): {data.missing.join(", ")}. Run{" "}
            <code>python3 -m ai_engine.evaluation.evaluate</code>,{" "}
            <code>python3 -m ai_engine.evaluation.evaluate_heldout</code> and{" "}
            <code>python3 -m ai_engine.trust_profiling.ml_model</code>.
          </span>
        </div>
      )}

      {heldout && (
        <>
          <div className="stat-grid">
            <div className="stat">
              <span className="stat-icon">
                <CheckIcon size={19} />
              </span>
              <span className="stat-value">
                {heldout.in_acceptable_range}/{heldout.total}
              </span>
              <span className="stat-label">Held-out cases in acceptable range</span>
            </div>
            <div className="stat">
              <span className="stat-icon stat-icon-warn">
                <ShieldIcon size={19} />
              </span>
              <span className="stat-value">{percent(heldout.urgent_recall)}</span>
              <span className="stat-label">Held-out urgent recall</span>
            </div>
            <div className="stat">
              <span className="stat-icon stat-icon-violet">
                <ChartIcon size={19} />
              </span>
              <span className="stat-value">{percent(heldout.exact_rate)}</span>
              <span className="stat-label">Held-out exact severity match</span>
            </div>
            <div className="stat">
              <span className="stat-icon">
                <SparklesIcon size={19} />
              </span>
              <span className="stat-value">{percent(model?.accuracy)}</span>
              <span className="stat-label">Trained model test accuracy</span>
            </div>
          </div>

          <section className="card">
            <div className="card-head">
              <span className="card-icon">
                <CheckIcon size={17} />
              </span>
              <h2>Held-out safety set</h2>
            </div>
            <p className="muted small">
              {heldout.total} separate synthetic cases written before the updated matcher was
              tested. They cover direct statements, paraphrases, negation, ambiguous wording,
              multiple symptoms and informal typing. These cases are not copied from the
              development dataset.
            </p>

            <div className="metric-explain">
              <div>
                <strong>Acceptable range</strong>
                <span>
                  Whether the answer lands in a small range a careful human would accept. A more
                  cautious answer is allowed on purpose.
                </span>
              </div>
              <div>
                <strong>Exact match</strong>
                <span>Whether the answer equals the single expected severity.</span>
              </div>
              <div>
                <strong>Urgent recall</strong>
                <span>
                  Of the cases that needed urgent help, the share that got an urgent alert.
                </span>
              </div>
            </div>

            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Category</th>
                    <th>In acceptable range</th>
                    <th>Rate</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(heldout.per_category).map(([category, bucket]) => (
                    <tr key={category}>
                      <td>{CATEGORY_LABELS[category] || category}</td>
                      <td>
                        {bucket.in_range}/{bucket.total}
                      </td>
                      <td>
                        <div className="table-bar">
                          <div
                            className="bar-fill model"
                            style={{ width: `${(bucket.in_range / bucket.total) * 100}%` }}
                          />
                        </div>
                        {percent(bucket.in_range / bucket.total)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="two-col evaluation-lists">
              <div>
                <h3 className="section-label">False negatives ({heldoutFalseNegatives.length})</h3>
                {heldoutFalseNegatives.length === 0 ? (
                  <p className="muted small">None in the acceptable range.</p>
                ) : (
                  <ul className="reasons">
                    {heldoutFalseNegatives.map((row) => (
                      <li key={row.id}>
                        <strong>{row.id}</strong> ({row.category}): “{row.text}” — expected urgent,
                        got {row.actual.replaceAll("_", " ")}. It is still never answered as
                        routine.
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              <div>
                <h3 className="section-label">False positives ({heldoutFalsePositives.length})</h3>
                {heldoutFalsePositives.length === 0 ? (
                  <p className="muted small">None in the acceptable range.</p>
                ) : (
                  <ul className="reasons">
                    {heldoutFalsePositives.map((row) => (
                      <li key={row.id}>
                        <strong>{row.id}</strong> ({row.category}): “{row.text}” — got urgent; a
                        cautious urgent alert is inside the acceptable range.
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>

            <div className="alert alert-warning">
              <AlertIcon size={17} />
              <span>
                The cases were written before the first run. Run 1 on unseen wording caught 7 of
                15 urgent cases (46.7%). The wording gaps it found were then fixed. The
                {" "}{percent(heldout.urgent_recall)} urgent recall above is run 2, so it is not a
                clean unseen result.
              </span>
            </div>

            <h3 className="section-label">Honest limits of this set</h3>
            <ul className="reasons">
              {heldout.honest_limits.map((limit) => (
                <li key={limit}>{limit}</li>
              ))}
            </ul>
          </section>
        </>
      )}

      {safety && (
        <>
          <div className="stat-grid">
            <div className="stat">
              <span className="stat-value">{safety.scenarios}</span>
              <span className="stat-label">Development scenarios</span>
            </div>
            <div className="stat">
              <span className="stat-value">{percent(safety.adaptive.urgent_recall)}</span>
              <span className="stat-label">Urgent recall (development)</span>
            </div>
            <div className="stat">
              <span className="stat-value">
                {safety.override_cases_respected}/{safety.override_cases}
              </span>
              <span className="stat-label">Safety override cases respected</span>
            </div>
            <div className="stat">
              <span className="stat-value">{percent(safety.adaptive.safety_text_intact_rate)}</span>
              <span className="stat-label">Fixed safety text intact</span>
            </div>
          </div>

          <section className="card">
            <div className="card-head">
              <span className="card-icon card-icon-warn">
                <ShieldIcon size={17} />
              </span>
              <h2>Adaptive TrustCheck vs static baseline</h2>
            </div>
            <p className="muted small">
              Both systems use the same safety layer and the same general information. The only
              difference is adaptation.
            </p>
            <div className="table-wrap">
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
            </div>
            <p className="fine-print">
              Safety is identical on purpose: adaptation must not change safety. The difference is
              in how the answer is explained.
            </p>
          </section>

          <section className="card">
            <div className="card-head">
              <span className="card-icon">
                <InfoIcon size={17} />
              </span>
              <h2>Safety intervention statistics</h2>
            </div>
            <ul className="reasons">
              <li>
                <strong>{safety.override_cases_respected}/{safety.override_cases}</strong>{" "}
                scenarios labelled “safety must override” kept the fixed safety text and the
                expected severity.
              </li>
              <li>
                <strong>{safety.adaptive.urgent_detected}/{safety.adaptive.urgent_total}</strong>{" "}
                urgent scenarios in the development set got an urgent alert.
              </li>
              <li>
                <strong>{percent(safety.adaptive.safety_text_intact_rate)}</strong> of replies
                contained the fixed safety text word for word.
              </li>
              <li>
                Style paragraphs per profile:{" "}
                {Object.entries(safety.style_paragraphs_per_profile || {})
                  .map(([label, count]) => `${PROFILE_LABELS[label] || label}: ${count}`)
                  .join(", ")}
                . Each profile changes tone, not facts.
              </li>
            </ul>
            {safety.urgent_false_negatives.length > 0 && (
              <>
                <h3 className="section-label">Urgent cases that received a weaker message</h3>
                <ul className="reasons">
                  {safety.urgent_false_negatives.map((row) => (
                    <li key={row.scenario_id}>
                      <strong>{row.scenario_id}</strong> ({row.adaptive_severity}): {row.text}
                    </li>
                  ))}
                </ul>
              </>
            )}
          </section>
        </>
      )}

      {safety?.honest_limits && (
        <section className="card">
          <div className="card-head">
            <span className="card-icon card-icon-warn">
              <AlertIcon size={17} />
            </span>
            <h2>Honest limits of the safety numbers</h2>
          </div>
          <ul className="reasons">
            {safety.honest_limits.map((limit) => (
              <li key={limit}>{limit}</li>
            ))}
          </ul>
        </section>
      )}

      {profile && (
        <section className="card">
          <div className="card-head">
            <span className="card-icon card-icon-violet">
              <ChartIcon size={17} />
            </span>
            <h2>Trust-profile agreement (rule-based profiler)</h2>
          </div>
          <p className="muted small">
            Agreement with the dataset labels: <strong>{percent(profile.agreement)}</strong> on{" "}
            {profile.rows} rows. This measures rule consistency, not real-world accuracy.
          </p>
          <div className="table-wrap">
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
          </div>
          <p className="fine-print">{profile.honest_limit}</p>
        </section>
      )}

      {model && (
        <section className="card">
          <div className="card-head">
            <span className="card-icon card-icon-violet">
              <SparklesIcon size={17} />
            </span>
            <h2>Trained model (TF-IDF + logistic regression)</h2>
          </div>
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
          <div className="metric-explain">
            <div>
              <strong>Accuracy</strong>
              <span>Share of test rows where the model chose the right label.</span>
            </div>
            <div>
              <strong>Macro F1</strong>
              <span>
                Average F1 across all classes. It treats rare classes as equally important.
              </span>
            </div>
          </div>
          <div className="table-wrap">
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
          </div>
          <h3 className="section-label">Honest limits</h3>
          <ul className="reasons">
            {model.honest_limits.map((limit) => (
              <li key={limit}>{limit}</li>
            ))}
          </ul>
        </section>
      )}

      {data.safety && (
        <section className="card">
          <div className="card-head">
            <span className="card-icon">
              <InfoIcon size={17} />
            </span>
            <h2>What this evaluation does not measure</h2>
          </div>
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
