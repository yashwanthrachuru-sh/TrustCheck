import { Link } from "react-router-dom";
import {
  ActivityIcon,
  AlertIcon,
  ArrowRightIcon,
  CheckIcon,
  HeartPulseIcon,
  LockIcon,
  MessageIcon,
  ShieldIcon,
  SlidersIcon,
  SparklesIcon,
  StethoscopeIcon,
} from "../components/Icons.jsx";

const FEATURES = [
  {
    icon: ShieldIcon,
    title: "Safety rules that always run first",
    text: "A separate rule engine checks every message for warning signs before any personalisation. Its fixed text cannot be softened or removed.",
  },
  {
    icon: SlidersIcon,
    title: "Explains in the style you need",
    text: "TrustCheck estimates whether an answer is likely to be over-trusted, balanced or under-trusted, and adapts only the explanation style.",
  },
  {
    icon: HeartPulseIcon,
    title: "Non-diagnostic by design",
    text: "It shares general health information and clear next steps. It never gives a diagnosis or false reassurance.",
  },
  {
    icon: LockIcon,
    title: "Privacy under your control",
    text: "History storage and profile analysis are opt-in choices. You can delete conversations or your account at any time.",
  },
];

const STEPS = [
  {
    number: "01",
    title: "Describe what you feel",
    text: "Type the symptom in your own words. Simple, everyday language is enough.",
  },
  {
    number: "02",
    title: "Safety check runs first",
    text: "Fixed rules look for urgent warning signs. If one is found, you see a clear safety alert before anything else.",
  },
  {
    number: "03",
    title: "Style adapts, facts do not",
    text: "The assistant estimates how the conversation reads and adjusts how it explains the same general information.",
  },
  {
    number: "04",
    title: "You stay in control",
    text: "Every profile estimate shows the signals behind it. Turn analysis or history off whenever you want.",
  },
];

const PROFILES = [
  {
    name: "Over-trusting",
    text: "Calm, bounded answers that state limits clearly and avoid repeated reassurance.",
    tone: "profile-over_trusting",
  },
  {
    name: "Balanced",
    text: "Normal, informative answers with a source and a practical next step.",
    tone: "profile-balanced",
  },
  {
    name: "Under-trusting",
    text: "Visible reasoning, stated weak points, and what evidence would change the answer.",
    tone: "profile-under_trusting",
  },
];

export default function Landing() {
  return (
    <div className="landing">
      <section className="hero">
        <div className="hero-copy">
          <span className="pill">
            <SparklesIcon size={14} />
            Non-diagnostic · Safety first · Explainable
          </span>
          <h1>
            Health answers that fit <span className="hero-accent">how you read them.</span>
          </h1>
          <p className="lead">
            TrustCheck gives general health information about your symptoms. It adapts how it
            explains, based on your interaction pattern, so you neither over-trust nor ignore the
            answer. It never diagnoses, and safety always comes first.
          </p>
          <div className="hero-actions">
            <Link className="btn btn-primary btn-lg" to="/register">
              Start a conversation
              <ArrowRightIcon size={18} />
            </Link>
            <Link className="btn btn-outline btn-lg" to="/about">
              Read about safety
            </Link>
          </div>
          <ul className="hero-points">
            <li>
              <CheckIcon size={16} /> No real patient data
            </li>
            <li>
              <CheckIcon size={16} /> Fixed, testable safety rules
            </li>
            <li>
              <CheckIcon size={16} /> Profiles are behaviour labels, not diagnoses
            </li>
          </ul>
        </div>

        <div className="hero-visual" aria-label="Example TrustCheck conversation preview">
          <div className="hero-glow" aria-hidden="true" />
          <div className="preview-card">
            <div className="preview-top">
              <span className="preview-dots" aria-hidden="true">
                <i />
                <i />
                <i />
              </span>
              <span className="preview-title">
                <ShieldIcon size={15} /> TrustCheck conversation
              </span>
            </div>
            <div className="preview-messages">
              <div className="bubble user">
                i have a mild headache for two days. i checked 4 sites and i do not trust them.
              </div>
              <div className="bubble safety">
                <AlertIcon size={15} />
                SAFETY NOTE: general information, not a diagnosis.
              </div>
              <div className="bubble bot">
                <strong>Interaction profile: under-trusting · moderate evidence</strong>
                <p>
                  Signals: repeated checking (4 sources), skepticism, evidence request.
                </p>
                <p>
                  General causes include dehydration, poor sleep, and screen tension. Here is how
                  this answer was built, so you can check it…
                </p>
              </div>
            </div>
            <div className="preview-footer">
              <span className="mini-tag">
                <MessageIcon size={13} /> Safety checked
              </span>
              <span className="mini-tag">
                <ActivityIcon size={13} /> Style adapted
              </span>
            </div>
          </div>
        </div>
      </section>

      <section className="trust-strip" aria-label="TrustCheck principles">
        <div className="trust-item">
          <ShieldIcon size={20} />
          <div>
            <strong>Safety overrides everything</strong>
            <span>Profile and style can never soften a safety alert.</span>
          </div>
        </div>
        <div className="trust-item">
          <StethoscopeIcon size={20} />
          <div>
            <strong>No diagnosis, no false reassurance</strong>
            <span>General information and clear next steps only.</span>
          </div>
        </div>
        <div className="trust-item">
          <LockIcon size={20} />
          <div>
            <strong>Consent before analysis</strong>
            <span>You decide what is stored and what is analysed.</span>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <span className="eyebrow">Why TrustCheck</span>
          <h2>Built for cyberchondria-aware health information</h2>
          <p className="section-lead">
            The same sentence can make one person calm and another anxious. TrustCheck separates
            what is said (safety and general facts) from how it is said (explanation style).
          </p>
        </div>
        <div className="feature-grid">
          {FEATURES.map((feature) => {
            const Icon = feature.icon;
            return (
              <article className="feature-card" key={feature.title}>
                <span className="feature-icon">
                  <Icon size={22} />
                </span>
                <h3>{feature.title}</h3>
                <p>{feature.text}</p>
              </article>
            );
          })}
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <span className="eyebrow">How it works</span>
          <h2>One message, four clear steps</h2>
        </div>
        <div className="steps">
          {STEPS.map((step) => (
            <article className="step" key={step.number}>
              <span className="step-number">{step.number}</span>
              <h3>{step.title}</h3>
              <p>{step.text}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <span className="eyebrow">Interaction profiles</span>
          <h2>Three ways to explain the same facts</h2>
          <p className="section-lead">
            Profiles describe how a conversation reads. They are not a psychological or medical
            assessment, and the system says “uncertain” when evidence is weak.
          </p>
        </div>
        <div className="profile-grid">
          {PROFILES.map((profile) => (
            <article className={`profile-card ${profile.tone}`} key={profile.name}>
              <span className="profile-card-dot" aria-hidden="true" />
              <h3>{profile.name}</h3>
              <p>{profile.text}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="safety-band">
        <div className="safety-band-icon">
          <ShieldIcon size={28} />
        </div>
        <div>
          <h2>The safety layer cannot be turned off</h2>
          <p>
            Safety is not a setting. A separate rule-based engine checks every message for warning
            signs, and its words are placed first in the reply. The profile and the optional
            language model may never remove or soften them. When safety fires, style is paused
            completely.
          </p>
        </div>
        <Link className="btn btn-light" to="/about">
          How it works
          <ArrowRightIcon size={16} />
        </Link>
      </section>

      <section className="cta-band">
        <div>
          <h2>Ready to try a safety-first conversation?</h2>
          <p>Create an account, choose your privacy settings, and start in under a minute.</p>
        </div>
        <div className="cta-actions">
          <Link className="btn btn-primary btn-lg" to="/register">
            Create account
          </Link>
          <Link className="btn btn-outline btn-lg" to="/signin">
            Sign in
          </Link>
        </div>
      </section>
    </div>
  );
}
