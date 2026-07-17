import { useState } from "react";
import client from "../api/client";
import Layout from "../components/Layout";
import { PageHeader } from "./Dashboard";

export default function Assistant() {
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);

  const ask = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;
    const q = question;
    setQuestion("");
    setMessages((m) => [...m, { role: "user", text: q }]);
    setBusy(true);
    try {
      const res = await client.post("/api/assistant/ask", { question: q });
      setMessages((m) => [...m, { role: "twin", text: res.data.answer }]);
    } catch {
      setMessages((m) => [...m, { role: "twin", text: "Something went wrong reaching the assistant." }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Layout>
      <PageHeader title="Ask your twin" subtitle="Answers strictly from your own logged sessions and notes — nothing invented." />

      <div className="panel" style={{ height: 480, display: "flex", flexDirection: "column" }}>
        <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: 14, marginBottom: 14 }}>
          {messages.length === 0 && (
            <div style={{ color: "var(--text-faint)", margin: "auto" }}>
              Try: "How productive was my coding work?" or "What's my best focus window?"
            </div>
          )}
          {messages.map((m, i) => (
            <div
              key={i}
              style={{
                alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                maxWidth: "75%",
                background: m.role === "user" ? "var(--you-dim)" : "var(--twin-dim)",
                border: `1px solid ${m.role === "user" ? "var(--you)" : "var(--twin)"}33`,
                borderRadius: 12,
                padding: "10px 14px",
                fontSize: 14,
                whiteSpace: "pre-wrap",
              }}
            >
              {m.text}
            </div>
          ))}
          {busy && <div style={{ color: "var(--text-faint)", fontSize: 13 }}>Your twin is thinking…</div>}
        </div>

        <form onSubmit={ask} style={{ display: "flex", gap: 10 }}>
          <input
            style={{
              flex: 1, background: "var(--bg-inset)", border: "1px solid var(--border)",
              borderRadius: 8, padding: "10px 14px", color: "var(--text)",
            }}
            placeholder="Ask about your own work history…"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button className="btn btn-primary" disabled={busy}>Send</button>
        </form>
      </div>
    </Layout>
  );
}
