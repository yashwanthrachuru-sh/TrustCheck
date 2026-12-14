import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { PROFILE_LABELS, SEVERITY_LABELS, api } from "../api.js";
import ProfilePanel from "../components/ProfilePanel.jsx";

const EMPTY_NUMBERS = { confidence_1_10: null, sources_checked: null, asks_for_source: "" };

export default function Chat() {
  const { conversationId: routeId } = useParams();
  const navigate = useNavigate();

  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(routeId ? Number(routeId) : null);
  const [input, setInput] = useState("");
  const [numbers, setNumbers] = useState(EMPTY_NUMBERS);
  const [profile, setProfile] = useState(null);
  const [ml, setMl] = useState(null);
  const [safety, setSafety] = useState(null);
  const [consent, setConsent] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [showContext, setShowContext] = useState(false);
  const bottomRef = useRef(null);
  const messagesRef = useRef(null);
  // Set when we create a conversation ourselves, so the load effect does not
  // run again and replace the live reasons with the saved summary.
  const skipReloadFor = useRef(null);

  // Load consent and, when the URL has an id, the earlier conversation.
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const consentData = await api("/api/consent");
        if (active) setConsent(consentData);

        if (routeId && Number(routeId) !== skipReloadFor.current) {
          const conversation = await api(`/api/conversations/${routeId}`);
          if (!active) return;
          setConversationId(conversation.id);
          setMessages(
            conversation.messages.map((message) => ({
              role: message.role,
              content: message.content,
              severity: message.safety_severity,
              profile: message.profile,
              style: message.style_name,
            }))
          );

          // Rebuild the panel from the saved estimate, so an old conversation
          // does not look like a new one.
          const lastSnapshot = conversation.profiles?.[conversation.profiles.length - 1];
          if (lastSnapshot) {
            const lastAssistant = [...conversation.messages]
              .reverse()
              .find((message) => message.role === "assistant" && message.signals?.length);
            setProfile({
              profile: lastSnapshot.profile,
              evidence: lastSnapshot.evidence,
              scores: {
                over_trusting: lastSnapshot.over_score,
                under_trusting: lastSnapshot.under_score,
              },
              signals: lastAssistant?.signals || [],
              reasons: [
                "Saved estimate for the last reply in this conversation. New reasons appear when you send a new message.",
              ],
              method: "Rule-based hand-written scoring. Not a trained model and not a clinical test.",
              disclaimer:
                "This is an estimate of how the conversation reads. It is not a diagnosis or a measure of any mental health condition.",
            });
          }

          const lastSeverity = [...conversation.messages]
            .reverse()
            .find((message) => message.role === "assistant")?.safety_severity;
          if (lastSeverity && lastSeverity !== "routine") {
            setSafety({ severity: lastSeverity, matched: [] });
          }
        }
      } catch (problem) {
        if (active) setError(problem.message);
      }
    })();
    return () => {
      active = false;
    };
  }, [routeId]);

  // Scroll only the message list, so the page header stays where it is.
  useEffect(() => {
    const container = messagesRef.current;
    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }, [messages, busy]);

  const send = async (event) => {
    event.preventDefault();
    const text = input.trim();
    if (!text || busy) return;

    setBusy(true);
    setError("");
    setInput("");
    setMessages((current) => [...current, { role: "user", content: text }]);

    const payloadNumbers = {};
    if (numbers.confidence_1_10 !== null) payloadNumbers.confidence_1_10 = numbers.confidence_1_10;
    if (numbers.sources_checked !== null) payloadNumbers.sources_checked = numbers.sources_checked;
    if (numbers.asks_for_source) payloadNumbers.asks_for_source = numbers.asks_for_source;

    try {
      const data = await api("/api/chat", {
        method: "POST",
        body: JSON.stringify({
          message: text,
          conversation_id: conversationId,
          numbers: Object.keys(payloadNumbers).length ? payloadNumbers : null,
        }),
      });

      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: data.reply,
          severity: data.safety.severity,
          profile: data.profile.profile,
          style: data.style_name,
        },
      ]);
      setProfile(data.profile);
      setMl(data.ml);
      setSafety(data.safety);

      if (data.conversation_id && data.conversation_id !== conversationId) {
        skipReloadFor.current = data.conversation_id;
        setConversationId(data.conversation_id);
        navigate(`/chat/${data.conversation_id}`, { replace: true });
      }
      if (!data.history_saved) {
        setError("History saving is off, so this conversation will not be stored.");
      }
    } catch (problem) {
      setError(problem.message);
      setMessages((current) => current.slice(0, -1));
      setInput(text);
    } finally {
      setBusy(false);
    }
  };

  const termsMissing = consent && !consent.accept_terms;

  return (
    <div className="chat-layout">
      <section className="chat-main card">
        <header className="chat-header">
          <div>
            <h1>Health conversation</h1>
            <p className="muted">
              General information only. Safety is checked before every answer.
            </p>
          </div>
          <button className="btn btn-ghost" onClick={() => setShowContext((value) => !value)}>
            {showContext ? "Hide context" : "Add context"}
          </button>
        </header>

        {showContext && (
          <div className="context-panel">
            <p className="muted small">
              Optional. These numbers make the profile estimate better. Leave them empty if you
              do not want to share them.
            </p>
            <label>
              How sure are you of your own guess? {numbers.confidence_1_10 ?? "—"}
              <input
                type="range"
                min="1"
                max="10"
                value={numbers.confidence_1_10 ?? 5}
                onChange={(event) =>
                  setNumbers({ ...numbers, confidence_1_10: Number(event.target.value) })
                }
              />
            </label>
            <label>
              How many other sources would you check?
              <input
                type="number"
                min="0"
                max="10"
                value={numbers.sources_checked ?? ""}
                placeholder="0"
                onChange={(event) =>
                  setNumbers({
                    ...numbers,
                    sources_checked: event.target.value === "" ? null : Number(event.target.value),
                  })
                }
              />
            </label>
            <label>
              Do you ask for a source or study?
              <select
                value={numbers.asks_for_source}
                onChange={(event) => setNumbers({ ...numbers, asks_for_source: event.target.value })}
              >
                <option value="">Not given</option>
                <option value="yes">Yes</option>
                <option value="no">No</option>
              </select>
            </label>
            <button className="btn btn-outline small" onClick={() => setNumbers(EMPTY_NUMBERS)}>
              Clear context
            </button>
          </div>
        )}

        {termsMissing && (
          <div className="alert alert-warning">
            Please read and accept the privacy and safety notice before chatting.{" "}
            <Link to="/privacy">Open privacy settings</Link>
          </div>
        )}

        {safety && safety.severity !== "routine" && (
          <div className={`alert alert-${safety.severity === "urgent" ? "error" : "warning"}`}>
            <strong>{SEVERITY_LABELS[safety.severity]}</strong>
            {safety.matched?.length > 0 && (
              <span className="small"> · matched: {safety.matched.join(", ")}</span>
            )}
          </div>
        )}

        <div className="messages" ref={messagesRef}>
          {messages.length === 0 && (
            <div className="empty-state">
              <h2>Describe what you feel</h2>
              <p className="muted">
                For example: "I have had a mild headache for two days. What could it be?"
              </p>
              <p className="muted small">
                TrustCheck gives general information. It cannot examine you and it does not
                diagnose.
              </p>
            </div>
          )}

          {messages.map((message, index) => (
            <article key={index} className={`message ${message.role}`}>
              <div className="message-meta">
                {message.role === "user" ? "You" : "TrustCheck"}
                {message.role === "assistant" && message.severity && (
                  <span className={`tag tag-${message.severity}`}>{SEVERITY_LABELS[message.severity]}</span>
                )}
              </div>
              <div className="message-body">{message.content}</div>
            </article>
          ))}

          {busy && <div className="message assistant"><div className="message-body typing">Checking safety, then building the answer…</div></div>}
          <div ref={bottomRef} />
        </div>

        {error && <div className="alert alert-info">{error}</div>}

        <form className="composer" onSubmit={send}>
          <textarea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Type your symptom and question…"
            rows={3}
            maxLength={2000}
            disabled={busy || termsMissing}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                send(event);
              }
            }}
          />
          <div className="composer-actions">
            <span className="muted small">{input.length}/2000</span>
            <button className="btn btn-primary" disabled={busy || !input.trim() || termsMissing}>
              Send
            </button>
          </div>
        </form>
      </section>

      <ProfilePanel profile={profile} ml={ml} />
    </div>
  );
}
