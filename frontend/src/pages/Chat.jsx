import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { PROFILE_LABELS, SEVERITY_LABELS, api } from "../api.js";
import {
  AlertIcon,
  CheckIcon,
  ClockIcon,
  HistoryIcon,
  InfoIcon,
  MessageIcon,
  PlusIcon,
  SendIcon,
  ShieldIcon,
  SlidersIcon,
} from "../components/Icons.jsx";
import ProfilePanel from "../components/ProfilePanel.jsx";

const EMPTY_NUMBERS = { confidence_1_10: null, sources_checked: null, asks_for_source: "" };

const SUGGESTIONS = [
  "I have had a mild headache for two days. What could it be?",
  "I have a sore throat and a blocked nose since Monday.",
  "My chest feels tight and I am short of breath.",
];

const formatTime = (value) => {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const today = new Date();
  const sameDay =
    date.getDate() === today.getDate() &&
    date.getMonth() === today.getMonth() &&
    date.getFullYear() === today.getFullYear();
  return sameDay
    ? date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    : date.toLocaleString([], {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
};

/** Render the plain-text reply with clear safety lines and simple bullet lists. */
function MessageContent({ content }) {
  const lines = String(content || "").split("\n");
  const blocks = [];
  let bullets = [];

  const flushBullets = () => {
    if (bullets.length) {
      blocks.push({ type: "list", items: bullets });
      bullets = [];
    }
  };

  lines.forEach((rawLine) => {
    const line = rawLine.trim();
    if (!line) {
      flushBullets();
      return;
    }
    if (line.startsWith("- ") || line.startsWith("• ")) {
      bullets.push(line.slice(2));
      return;
    }
    flushBullets();
    if (/^SAFETY (ALERT|NOTE):/i.test(line)) {
      blocks.push({ type: "safety", text: line });
    } else {
      blocks.push({ type: "paragraph", text: line });
    }
  });
  flushBullets();

  return (
    <div className="message-body">
      {blocks.map((block, index) => {
        if (block.type === "list") {
          return (
            <ul className="message-list" key={index}>
              {block.items.map((item, itemIndex) => (
                <li key={itemIndex}>{item}</li>
              ))}
            </ul>
          );
        }
        if (block.type === "safety") {
          return (
            <p className="message-safety-line" key={index}>
              <ShieldIcon size={15} />
              <span>{block.text}</span>
            </p>
          );
        }
        return (
          <p className="message-paragraph" key={index}>
            {block.text}
          </p>
        );
      })}
    </div>
  );
}

function Avatar({ role }) {
  return (
    <span className={`avatar ${role === "user" ? "avatar-user" : "avatar-ai"}`} aria-hidden="true">
      {role === "user" ? "You" : <MessageIcon size={17} />}
    </span>
  );
}

export default function Chat() {
  const { conversationId: routeId } = useParams();
  const navigate = useNavigate();

  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(routeId ? Number(routeId) : null);
  const [conversations, setConversations] = useState([]);
  const [input, setInput] = useState("");
  const [numbers, setNumbers] = useState(EMPTY_NUMBERS);
  const [profile, setProfile] = useState(null);
  const [ml, setMl] = useState(null);
  const [safety, setSafety] = useState(null);
  const [consent, setConsent] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [lastFailed, setLastFailed] = useState("");
  const [busy, setBusy] = useState(false);
  const [loadingConversation, setLoadingConversation] = useState(Boolean(routeId));
  const [showContext, setShowContext] = useState(false);
  const messagesRef = useRef(null);
  const inputRef = useRef(null);
  // Set when we create a conversation ourselves, so the load effect does not
  // run again and replace the live reasons with the saved summary.
  const skipReloadFor = useRef(null);

  const loadConversations = async () => {
    try {
      setConversations(await api("/api/conversations"));
    } catch {
      // The chat still works if the history list cannot load.
    }
  };

  // Load consent and the recent-conversation list once.
  useEffect(() => {
    let active = true;
    api("/api/consent")
      .then((data) => {
        if (active) setConsent(data);
      })
      .catch((problem) => {
        if (active) setError(problem.message);
      });
    loadConversations();
    return () => {
      active = false;
    };
  }, []);

  // Load the conversation in the URL, or clear the page for a new chat.
  useEffect(() => {
    let active = true;
    if (!routeId) {
      setMessages([]);
      setConversationId(null);
      setProfile(null);
      setMl(null);
      setSafety(null);
      setError("");
      setNotice("");
      setLastFailed("");
      setLoadingConversation(false);
      return;
    }
    if (Number(routeId) === skipReloadFor.current) {
      skipReloadFor.current = null;
      setLoadingConversation(false);
      return;
    }

    setLoadingConversation(true);
    setError("");
    (async () => {
      try {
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
            created_at: message.created_at,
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
        } else {
          setSafety(null);
        }
      } catch (problem) {
        if (active) setError(problem.message);
      } finally {
        if (active) setLoadingConversation(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [routeId]);

  // Scroll only the message list, so the page header stays where it is.
  // On an empty chat, keep the top visible so the heading is not hidden.
  useEffect(() => {
    const container = messagesRef.current;
    if (!container) return;
    if (messages.length === 0 && !busy) {
      container.scrollTop = 0;
      return;
    }
    container.scrollTo({ top: container.scrollHeight, behavior: "smooth" });
  }, [messages, busy]);

  const sendText = async (rawText) => {
    const text = rawText.trim();
    if (!text || busy) return;

    setBusy(true);
    setError("");
    setNotice("");
    setLastFailed("");
    setInput("");
    const optimistic = { role: "user", content: text, created_at: new Date().toISOString() };
    setMessages((current) => [...current, optimistic]);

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
          created_at: new Date().toISOString(),
        },
      ]);
      setProfile(data.profile);
      setMl(data.ml);
      setSafety(data.safety);

      if (data.conversation_id && data.conversation_id !== conversationId) {
        skipReloadFor.current = data.conversation_id;
        setConversationId(data.conversation_id);
        navigate(`/chat/${data.conversation_id}`, { replace: true });
        loadConversations();
      }
      if (!data.history_saved) {
        setNotice(
          "History saving is off in your privacy settings, so this conversation will not be stored."
        );
      }
    } catch (problem) {
      setError(problem.message);
      setLastFailed(text);
      setMessages((current) => current.slice(0, -1));
      setInput(text);
    } finally {
      setBusy(false);
    }
  };

  const send = (event) => {
    event.preventDefault();
    sendText(input);
  };

  const startNewConversation = () => {
    setMessages([]);
    setConversationId(null);
    setInput("");
    setProfile(null);
    setMl(null);
    setSafety(null);
    setError("");
    setNotice("");
    setLastFailed("");
    navigate("/chat");
    setTimeout(() => inputRef.current?.focus(), 0);
  };

  const useSuggestion = (text) => {
    setInput(text);
    inputRef.current?.focus();
  };

  const termsMissing = consent && !consent.accept_terms;
  const activeConversation = conversationId;

  return (
    <div className="chat-layout">
      <aside className="chat-history card" aria-label="Conversation history">
        <div className="chat-history-head">
          <div className="card-head">
            <span className="card-icon">
              <HistoryIcon size={17} />
            </span>
            <h2>Chat history</h2>
          </div>
          <button type="button" className="btn btn-primary btn-block btn-sm" onClick={startNewConversation}>
            <PlusIcon size={16} />
            New conversation
          </button>
        </div>
        {conversations.length === 0 ? (
          <p className="muted small chat-history-empty">
            Saved conversations will appear here. If history saving is off, nothing is stored.
          </p>
        ) : (
          <nav className="chat-history-list">
            {conversations.slice(0, 15).map((row) => (
              <Link
                key={row.id}
                to={`/chat/${row.id}`}
                className={`chat-history-item ${row.id === activeConversation ? "active" : ""}`}
              >
                <span className="chat-history-title">{row.title}</span>
                <span className="chat-history-meta">
                  {row.message_count} messages · {formatTime(row.updated_at)}
                </span>
              </Link>
            ))}
            <Link to="/history" className="chat-history-all">
              View all conversations
            </Link>
          </nav>
        )}
      </aside>

      <section className="chat-main card">
        <header className="chat-header">
          <div className="chat-title">
            <span className="chat-title-icon">
              <ShieldIcon size={20} />
            </span>
            <div>
              <h1>Health conversation</h1>
              <p className="muted small">
                General information only. Safety is checked before every answer.
              </p>
            </div>
          </div>
          <div className="chat-header-actions">
            <button
              type="button"
              className={`btn btn-outline btn-sm ${showContext ? "is-active" : ""}`}
              onClick={() => setShowContext((value) => !value)}
              aria-expanded={showContext}
            >
              <SlidersIcon size={16} />
              {showContext ? "Hide context" : "Add context"}
            </button>
          </div>
        </header>

        {showContext && (
          <div className="context-panel">
            <p className="muted small context-note">
              Optional. These numbers make the profile estimate better. Leave them empty if you do
              not want to share them.
            </p>
            <div className="context-grid">
              <label className="field">
                <span>
                  How sure are you of your own guess?{" "}
                  <strong>{numbers.confidence_1_10 ?? "—"}/10</strong>
                </span>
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
              <label className="field">
                <span>How many other sources would you check?</span>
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
              <label className="field">
                <span>Do you ask for a source or study?</span>
                <select
                  value={numbers.asks_for_source}
                  onChange={(event) => setNumbers({ ...numbers, asks_for_source: event.target.value })}
                >
                  <option value="">Not given</option>
                  <option value="yes">Yes</option>
                  <option value="no">No</option>
                </select>
              </label>
              <div className="context-clear">
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={() => setNumbers(EMPTY_NUMBERS)}
                >
                  Clear context
                </button>
              </div>
            </div>
          </div>
        )}

        {termsMissing && (
          <div className="alert alert-warning" role="alert">
            <AlertIcon size={17} />
            <span>
              Please read and accept the privacy and safety notice before chatting.{" "}
              <Link to="/privacy">Open privacy settings</Link>
            </span>
          </div>
        )}

        {safety && safety.severity !== "routine" && (
          <div
            className={`safety-banner safety-${safety.severity}`}
            role={safety.severity === "urgent" ? "alert" : "status"}
          >
            <span className="safety-banner-icon">
              <AlertIcon size={22} />
            </span>
            <div>
              <strong>{SEVERITY_LABELS[safety.severity]}</strong>
              <p>
                {safety.severity === "urgent"
                  ? "This is a safety instruction and overrides the normal explanation style. Get urgent help now."
                  : "This is an important safety note. Please read it before the general information below."}
              </p>
              {safety.matched?.length > 0 && (
                <span className="safety-matched">Matched: {safety.matched.join(", ")}</span>
              )}
            </div>
          </div>
        )}

        <div
          className={`messages ${messages.length === 0 && !loadingConversation ? "messages-empty" : ""}`}
          ref={messagesRef}
          aria-live="polite"
        >
          {loadingConversation && (
            <div className="empty-state">
              <span className="spinner" aria-hidden="true" />
              <p className="muted">Loading conversation…</p>
            </div>
          )}

          {!loadingConversation && messages.length === 0 && (
            <div className="empty-state chat-empty">
              <span className="empty-icon">
                <MessageIcon size={26} />
              </span>
              <h2>Describe what you feel</h2>
              <p className="muted">
                Write in your own words. TrustCheck checks safety first, then explains general
                information in a style that fits how the conversation reads.
              </p>
              <p className="muted small">
                TrustCheck gives general information. It cannot examine you and it does not
                diagnose.
              </p>
              <div className="suggestion-list">
                {SUGGESTIONS.map((text) => (
                  <button
                    type="button"
                    key={text}
                    className="suggestion"
                    onClick={() => useSuggestion(text)}
                  >
                    {text}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, index) => {
            const isAssistant = message.role === "assistant";
            const safetySeverity = isAssistant && message.severity && message.severity !== "routine";
            return (
              <article
                key={index}
                className={`message ${message.role} ${safetySeverity ? `message-${message.severity}` : ""}`}
              >
                <Avatar role={message.role} />
                <div className="message-content">
                  <div className="message-meta">
                    <strong>{message.role === "user" ? "You" : "TrustCheck"}</strong>
                    {isAssistant && message.severity && (
                      <span className={`tag tag-${message.severity}`}>
                        {SEVERITY_LABELS[message.severity]}
                      </span>
                    )}
                    {message.created_at && (
                      <span className="message-time">
                        <ClockIcon size={12} /> {formatTime(message.created_at)}
                      </span>
                    )}
                  </div>
                  <div className={`message-bubble ${safetySeverity ? "bubble-safety" : ""}`}>
                    <MessageContent content={message.content} />
                  </div>
                  {isAssistant && message.style && (
                    <p className="message-style">Explanation style: {message.style}</p>
                  )}
                </div>
              </article>
            );
          })}

          {busy && (
            <article className="message assistant">
              <Avatar role="assistant" />
              <div className="message-content">
                <div className="message-meta">
                  <strong>TrustCheck</strong>
                </div>
                <div className="message-bubble typing-bubble" role="status">
                  <span className="typing-dots" aria-hidden="true">
                    <i />
                    <i />
                    <i />
                  </span>
                  <span>Checking safety, then building the answer…</span>
                </div>
              </div>
            </article>
          )}
        </div>

        {error && (
          <div className="alert alert-error" role="alert">
            <AlertIcon size={17} />
            <span>
              {error}
              {lastFailed && (
                <button
                  type="button"
                  className="link-button"
                  onClick={() => sendText(lastFailed)}
                  disabled={busy}
                >
                  Try again
                </button>
              )}
            </span>
          </div>
        )}
        {notice && (
          <div className="alert alert-info">
            <InfoIcon size={17} />
            <span>{notice}</span>
          </div>
        )}

        <form className="composer" onSubmit={send}>
          <div className="composer-box">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder={
                termsMissing
                  ? "Accept the privacy notice to start chatting…"
                  : "Type your symptom and question… (Shift + Enter for a new line)"
              }
              rows={2}
              maxLength={2000}
              disabled={busy || termsMissing}
              aria-label="Your message"
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  sendText(input);
                }
              }}
            />
            <button
              type="submit"
              className="btn btn-primary send-button"
              disabled={busy || !input.trim() || termsMissing}
              aria-label="Send message"
            >
              {busy ? <span className="spinner spinner-light" aria-hidden="true" /> : <SendIcon size={17} />}
              <span>{busy ? "Sending" : "Send"}</span>
            </button>
          </div>
          <div className="composer-meta">
            <span className="muted small">
              <ShieldIcon size={13} /> Safety check runs on every message.
            </span>
            <span className="muted small">{input.length}/2000</span>
          </div>
        </form>
      </section>

      <ProfilePanel profile={profile} ml={ml} />
    </div>
  );
}
