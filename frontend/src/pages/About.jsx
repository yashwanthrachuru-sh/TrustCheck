import { Link } from "react-router-dom";

export default function About() {
  return (
    <div className="page narrow">
      <header className="page-head">
        <div>
          <h1>About TrustCheck</h1>
          <p className="muted">
            A final-year B.Tech project on trust-calibrated, non-diagnostic health information.
          </p>
        </div>
      </header>

      <section className="card">
        <h2>The problem</h2>
        <p>
          Most symptom checkers answer in the same style for every user. Some people accept the
          answer as a verdict and become more anxious. This is cyberchondria: anxiety from health
          searching that grows with trust in the tool. Other people distrust everything and ignore a
          useful warning. Both reactions are risky.
        </p>
      </section>

      <section className="card">
        <h2>What TrustCheck does differently</h2>
        <ul className="reasons">
          <li>It estimates an interaction pattern from wording and optional numbers, and shows the signals it used.</li>
          <li>It changes how it explains: calm and bounded, normal, or transparent with reasoning.</li>
          <li>The health information and the safety guidance stay the same for everyone.</li>
          <li>It can say "not enough evidence" instead of guessing.</li>
        </ul>
      </section>

      <section className="card">
        <h2>The safety layer</h2>
        <p>
          A separate rule-based engine checks every message for warning signs and selects one of
          three messages: urgent, see a doctor soon, or general information. The text is fixed in
          code. The profile and any language model cannot change it. When the urgent rule fires,
          the style is paused and no general list of causes is given, because a calm list can look
          like reassurance in an emergency.
        </p>
        <p className="fine-print">
          The rule set is conservative and has known limits: it can miss unusual wording (false
          negative) and it can fire on a phrase used in another meaning (false positive). It is not
          a triage tool and not a medical device.
        </p>
      </section>

      <section className="card">
        <h2>What it is not</h2>
        <ul className="reasons">
          <li>Not a diagnosis, and not a medical device.</li>
          <li>Not a test for anxiety, cyberchondria, or any mental health condition. Interaction profiles are behaviour labels.</li>
          <li>Not a replacement for a doctor. It has no examination, no tests, and no medical history.</li>
          <li>Not trained on real patient records. Development and testing use synthetic scenarios.</li>
        </ul>
      </section>

      <section className="card">
        <h2>Data and consent</h2>
        <p>
          You can turn off history storage and profile analysis. You can delete all conversations,
          or your whole account, at any time. No real medical records are stored, and there is no
          third-party tracking. Safety checks run even when analysis is off, because they protect
          you.
        </p>
        <Link className="btn btn-outline" to="/privacy">
          Open privacy settings
        </Link>
      </section>

      <section className="card">
        <h2>Contact</h2>
        <p>
          This is an academic project. For questions, feedback, or a data deletion request, contact
          the project author through the project repository.
        </p>
        <p className="fine-print">
          If you need medical help now, do not wait for this website. Call your local emergency
          number.
        </p>
      </section>
    </div>
  );
}
