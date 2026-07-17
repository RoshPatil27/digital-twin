import { useEffect, useState } from "react";
import client from "../api/client";
import Layout from "../components/Layout";
import { PageHeader } from "./Dashboard";

export default function Communication() {
  const [text, setText] = useState("");
  const [channel, setChannel] = useState("note");
  const [result, setResult] = useState(null);
  const [profile, setProfile] = useState(null);
  const [busy, setBusy] = useState(false);

  const loadProfile = () => client.get("/api/communication/style-profile").then((r) => setProfile(r.data));

  useEffect(() => { loadProfile(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await client.post("/api/communication", { text, channel });
      setResult(res.data);
      setText("");
      loadProfile();
    } finally {
      setBusy(false);
    }
  };

  return (
    <Layout>
      <PageHeader title="Communication" subtitle="Paste in something you wrote — an email, a note, a Slack message — and see it analyzed." />

      <div style={{ display: "grid", gridTemplateColumns: "1.2fr 1fr", gap: 20 }}>
        <div className="panel">
          <form onSubmit={submit}>
            <div className="field">
              <label>Channel</label>
              <select value={channel} onChange={(e) => setChannel(e.target.value)}>
                <option value="note">Note</option>
                <option value="email">Email</option>
                <option value="chat">Chat / Slack</option>
                <option value="doc">Document</option>
              </select>
            </div>
            <div className="field">
              <label>Text</label>
              <textarea rows={8} required value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste your writing here…" />
            </div>
            <button className="btn btn-primary" disabled={busy || !text.trim()}>{busy ? "Analyzing…" : "Analyze"}</button>
          </form>

          {result && (
            <div style={{ marginTop: 20, paddingTop: 20, borderTop: "1px solid var(--border-soft)" }}>
              <Row label="Sentiment" value={`${result.sentiment_label} (${result.sentiment_compound})`} />
              <Row label="Avg. sentence length" value={`${result.avg_sentence_length} words`} />
              <Row label="Formality" value={`${Math.round(result.formality_score * 100)}%`} />
              <Row label="Keywords" value={result.top_keywords} />
            </div>
          )}
        </div>

        <div className="panel">
          <div className="panel-title">Your communication style</div>
          {!profile?.available && <div style={{ color: "var(--text-faint)" }}>Log a few notes to build your style profile.</div>}
          {profile?.available && (
            <>
              <div style={{ fontSize: 15, color: "var(--twin)", marginBottom: 16 }}>{profile.tone_summary}</div>
              <Row label="Samples analyzed" value={profile.n_samples} />
              <Row label="Avg. sentiment" value={profile.avg_sentiment} />
              <Row label="Avg. formality" value={`${Math.round(profile.avg_formality * 100)}%`} />
              <Row label="Avg. sentence length" value={`${profile.avg_sentence_length} words`} />
              <div style={{ marginTop: 12 }}>
                <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>Signature keywords</div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {profile.signature_keywords.map((k) => <span key={k} className="tag">{k}</span>)}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </Layout>
  );
}

function Row({ label, value }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", padding: "8px 0", borderBottom: "1px solid var(--border-soft)", fontSize: 13 }}>
      <span style={{ color: "var(--text-muted)" }}>{label}</span>
      <span className="mono">{value}</span>
    </div>
  );
}
