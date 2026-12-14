import { Link } from "react-router-dom";

const STEPS = [
  {
    title: "1. Describe what you feel",
    text: "Type the symptom in your own words. Simple, everyday language is enough.",
  },
  {
    title: "2. Safety check runs first",
    text: "A fixed rule set looks for warning signs. If it finds one, it says so before anything else.",
  },
  {
    title: "3. Style adapts, facts do not",
    text: "The assistant estimates how you are using it — certain, balanced, or skeptical — and changes how it explains.",
  },
  {
    title: "4. You stay in control",
    text: "Turn profile analysis or history off at any time. Delete your data in one click.",
  },
];

const PROFILES = [
  { name: "Over-trusting", text: "Calm, bounded answers that state limits clearly and avoid repeated reassurance." },
  { name: "Balanced", text: "Normal, informative answers with a source and a next step." },
  { name: "Under-trusting", text: "Visible reasoning, stated weak points, and what evidence would change the answer." },
];

export default function Landing() {
  return (
    <div className="landing">
      <section className="hero">
        <div className="hero-copy">
          <span className="pill">Non-diagnostic · Safety first · Explainable</span>
          <h1>Health answers that fit how you read them.</h1>
          <p className="lead">
            TrustCheck gives general health information about your symptoms. It adapts how it
            explains, based on your interaction pattern, so you neither over-trust nor ignore
            the answer. It never diagnoses, and safety always comes first.
          </p>
          <div className="hero-actions">
            <Link className="btn btn-primary btn-lg" to="/register">
              Start a conversation
            </Link>
            <Link className="btn btn-outline btn-lg" to="/about">
              Read about safety
            </Link>
          </div>
          <p className="hero-note">
            No real patient data. Profile estimates are rule-based behaviour labels, not clinical results.
          </p>
        </div>

        <div className="hero-card">
          <div className="chat-preview">
            <div className="bubble user">i have a mild headache for two days. i checked 4 sites and i do not trust them.</div>
            <div className="bubble safety">
              SAFETY NOTE: general information, not a diagnosis.
            </div>
            <div className="bubble bot">
              <strong>Interaction pattern: under-trusting · moderate evidence</strong>
              <br />
              Signals: repeated checking (4 sources), skepticism, evidence request.
              <br />
              General causes include dehydration, poor sleep, and screen tension. Here is how this
              answer was built, so you can check it…
            </div>
          </div>
        </div>
      </section>

      <section className="section">
        <h2>Why the style matters</h2>
        <p className="section-lead">
          A fixed answer does not work for everyone. The same sentence can make one person calm
          and another person anxious.
        </p>
        <div className="grid-3">
          {PROFILES.map((profile) => (
            <article className="card" key={profile.name}>
              <h3>{profile.name}</h3>
              <p>{profile.text}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="section">
        <h2>How one message is handled</h2>
        <div className="steps">
          {STEPS.map((step) => (
            <article className="step" key={step.title}>
              <h3>{step.title}</h3>
              <p>{step.text}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="section safety-band">
        <div>
          <h2>The safety layer cannot be turned off</h2>
          <p>
            Safety is not a setting. A separate rule-based engine checks every message for
            warning signs, and its words are placed first in the reply. The profile and the
            optional language model may never remove or soften them. When safety fires, style is
            paused completely.
          </p>
        </div>
        <Link className="btn btn-light" to="/about">
          How it works
        </Link>
      </section>
    </div>
  );
}
