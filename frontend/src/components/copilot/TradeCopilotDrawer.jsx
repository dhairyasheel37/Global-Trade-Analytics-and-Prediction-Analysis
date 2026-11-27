import React, { useState, useRef, useEffect } from "react";
import api from "../../api/client";
import {
  Bot,
  Send,
  X,
  Sparkles,
  Database,
  MessageSquare,
  ChevronRight,
} from "lucide-react";

const SAMPLE_PROMPTS = [
  "Simulate a 25% tariff on USA imports from China in HS 85",
  "Forecast India exports for the next 3 years",
  "What is USA trade concentration risk and anomaly history?",
  "Compare India vs China macro trade balance",
  "Show HS 30 pharmaceutical trade summary for India",
];

function formatFormattedLine(text, key) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return (
    <div key={key} style={{ marginBottom: 4, lineHeight: 1.55 }}>
      {parts.map((part, idx) => {
        if (part.startsWith("**") && part.endsWith("**")) {
          return (
            <strong key={idx} style={{ color: "#f8fafc" }}>
              {part.slice(2, -2)}
            </strong>
          );
        }
        if (part.startsWith("`") && part.endsWith("`")) {
          return (
            <code
              key={idx}
              style={{
                backgroundColor: "rgba(56,189,248,0.12)",
                color: "#38bdf8",
                padding: "1px 5px",
                borderRadius: 4,
                fontSize: "0.85em",
              }}
            >
              {part.slice(1, -1)}
            </code>
          );
        }
        return <span key={idx}>{part}</span>;
      })}
    </div>
  );
}

export const TradeCopilotDrawer = () => {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Ask me about global trade volumes, HS-2 commodity trends, tariff shock simulations, country concentration risks, or ML forecasts. Every figure is queried live from verified engines.",
      citations: [],
      followups: SAMPLE_PROMPTS.slice(0, 3),
    },
  ]);

  const endRef = useRef(null);

  useEffect(() => {
    if (open && endRef.current) {
      endRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, open]);

  const submitQuestion = async (questionText) => {
    const q = (questionText || input).trim();
    if (!q || loading) return;

    setMessages((prev) => [...prev, { role: "user", text: q }]);
    if (!questionText) setInput("");
    setLoading(true);

    try {
      const historyPayload = messages.slice(-6).map((m) => ({
        role: m.role,
        text: m.text,
      }));
      const res = await api.post("/copilot/ask", {
        question: q,
        history: historyPayload,
      });
      const data = res.data;
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          intent: data.detected_intent,
          text: data.answer_markdown,
          citations: data.citations || [],
          followups: data.suggested_followups || [],
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: err?.response?.data?.detail || "Unable to query trade analytics engines right now.",
          citations: [],
          followups: [],
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {/* Floating Launcher Pill */}
      {!open && (
        <button
          type="button"
          onClick={() => setOpen(true)}
          style={styles.launcherBtn}
          title="Open Grounded AI Trade Copilot"
        >
          <Sparkles size={16} />
          <span>AI Trade Copilot</span>
        </button>
      )}

      {/* Slide-Over Chat Drawer */}
      {open && (
        <div style={styles.drawer}>
          <div style={styles.drawerHeader}>
            <div style={styles.headerTitleGroup}>
              <div style={styles.botBadge}>
                <Bot size={18} color="#38bdf8" />
              </div>
              <div>
                <div style={styles.drawerTitle}>TradeCopilot AI</div>
                <div style={styles.drawerSubtitle}>Grounded in Pipeline A/B, ML & Armington</div>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              style={styles.closeBtn}
              title="Close Assistant"
            >
              <X size={18} />
            </button>
          </div>

          <div style={styles.messagesArea}>
            {messages.map((msg, idx) => (
              <div
                key={idx}
                style={msg.role === "user" ? styles.userBubble : styles.assistantBubble}
              >
                {msg.intent && (
                  <div style={styles.intentChip}>
                    <MessageSquare size={11} />
                    <span>{msg.intent}</span>
                  </div>
                )}
                <div style={styles.msgBody}>
                  {msg.text.split("\n").map((line, lIdx) => {
                    if (line.startsWith("### ")) {
                      return (
                        <div
                          key={lIdx}
                          style={{
                            fontWeight: 700,
                            color: "#38bdf8",
                            marginBottom: 6,
                            fontSize: "13.5px",
                          }}
                        >
                          {line.slice(4)}
                        </div>
                      );
                    }
                    return formatFormattedLine(line, lIdx);
                  })}
                </div>

                {msg.citations && msg.citations.length > 0 && (
                  <div style={styles.citationsBox}>
                    {msg.citations.map((cit, cIdx) => (
                      <div key={cIdx} style={styles.citationRow}>
                        <Database size={11} color="#10b981" style={{ flexShrink: 0 }} />
                        <span>
                          <strong>{cit.source_engine}</strong> ({cit.pipeline}) &bull; {cit.data_provenance}
                        </span>
                      </div>
                    ))}
                  </div>
                )}

                {msg.followups && msg.followups.length > 0 && (
                  <div style={styles.followupList}>
                    {msg.followups.map((f, fIdx) => (
                      <button
                        key={fIdx}
                        type="button"
                        onClick={() => submitQuestion(f)}
                        style={styles.followupBtn}
                      >
                        <span>{f}</span>
                        <ChevronRight size={12} />
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div style={styles.assistantBubble}>
                <span style={{ color: "#94a3b8", fontSize: "12.5px" }}>
                  Querying verified SQL, ML, and policy engines...
                </span>
              </div>
            )}
            <div ref={endRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              submitQuestion();
            }}
            style={styles.inputBar}
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about tariffs, forecasts, countries, HS-2..."
              style={styles.textInput}
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              style={styles.sendBtn}
              title="Send"
            >
              <Send size={15} />
            </button>
          </form>
        </div>
      )}
    </>
  );
};

const styles = {
  launcherBtn: {
    position: "fixed",
    right: 24,
    bottom: 24,
    zIndex: 90,
    display: "flex",
    alignItems: "center",
    gap: 8,
    padding: "11px 18px",
    borderRadius: 999,
    border: "1px solid rgba(56,189,248,0.45)",
    background: "linear-gradient(135deg, #0284c7, #2563eb)",
    color: "#ffffff",
    fontWeight: 700,
    fontSize: "13px",
    cursor: "pointer",
    boxShadow: "0 10px 25px rgba(2,132,199,0.4)",
  },
  drawer: {
    position: "fixed",
    right: 20,
    bottom: 20,
    width: 420,
    maxWidth: "calc(100vw - 32px)",
    height: 600,
    maxHeight: "calc(100vh - 40px)",
    zIndex: 100,
    backgroundColor: "#0f172a",
    border: "1px solid #334155",
    borderRadius: 16,
    boxShadow: "0 20px 50px rgba(0,0,0,0.65)",
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
  },
  drawerHeader: {
    padding: "14px 16px",
    backgroundColor: "#1e293b",
    borderBottom: "1px solid #334155",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
  },
  headerTitleGroup: {
    display: "flex",
    alignItems: "center",
    gap: 10,
  },
  botBadge: {
    width: 34,
    height: 34,
    borderRadius: 10,
    backgroundColor: "rgba(56,189,248,0.15)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
  },
  drawerTitle: {
    color: "#f8fafc",
    fontWeight: 700,
    fontSize: "14px",
  },
  drawerSubtitle: {
    color: "#94a3b8",
    fontSize: "11px",
  },
  closeBtn: {
    background: "none",
    border: "none",
    color: "#94a3b8",
    cursor: "pointer",
    padding: 4,
  },
  messagesArea: {
    flex: 1,
    overflowY: "auto",
    padding: 14,
    display: "flex",
    flexDirection: "column",
    gap: 12,
  },
  userBubble: {
    alignSelf: "flex-end",
    maxWidth: "85%",
    backgroundColor: "#2563eb",
    color: "#ffffff",
    padding: "10px 14px",
    borderRadius: "12px 12px 2px 12px",
    fontSize: "13px",
  },
  assistantBubble: {
    alignSelf: "flex-start",
    maxWidth: "94%",
    backgroundColor: "#1e293b",
    border: "1px solid #334155",
    color: "#cbd5e1",
    padding: "12px 14px",
    borderRadius: "12px 12px 12px 2px",
    fontSize: "12.5px",
  },
  intentChip: {
    display: "inline-flex",
    alignItems: "center",
    gap: 5,
    fontSize: "10px",
    fontWeight: 700,
    color: "#a855f7",
    backgroundColor: "rgba(168,85,247,0.15)",
    padding: "2px 7px",
    borderRadius: 999,
    marginBottom: 6,
  },
  msgBody: {
    fontSize: "12.5px",
  },
  citationsBox: {
    marginTop: 8,
    paddingTop: 8,
    borderTop: "1px solid #334155",
    display: "flex",
    flexDirection: "column",
    gap: 4,
  },
  citationRow: {
    display: "flex",
    alignItems: "center",
    gap: 6,
    fontSize: "10.5px",
    color: "#94a3b8",
  },
  followupList: {
    marginTop: 10,
    display: "flex",
    flexDirection: "column",
    gap: 5,
  },
  followupBtn: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    textAlign: "left",
    padding: "6px 10px",
    borderRadius: 8,
    border: "1px solid #334155",
    backgroundColor: "#0f172a",
    color: "#38bdf8",
    fontSize: "11.5px",
    cursor: "pointer",
  },
  inputBar: {
    padding: 12,
    borderTop: "1px solid #334155",
    backgroundColor: "#1e293b",
    display: "flex",
    gap: 8,
  },
  textInput: {
    flex: 1,
    padding: "9px 12px",
    borderRadius: 8,
    border: "1px solid #334155",
    backgroundColor: "#0f172a",
    color: "#f8fafc",
    fontSize: "13px",
    outline: "none",
  },
  sendBtn: {
    padding: "9px 14px",
    borderRadius: 8,
    border: "none",
    backgroundColor: "#0284c7",
    color: "#ffffff",
    cursor: "pointer",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
  },
};
