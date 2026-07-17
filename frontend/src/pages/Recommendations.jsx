import { useState } from "react";
import client from "../api/client";
import Layout from "../components/Layout";
import { PageHeader } from "./Dashboard";

export default function Recommendations() {
  const [recs, setRecs] = useState(null);
  const [busy, setBusy] = useState(false);

  const generate = async () => {
    setBusy(true);
    try {
      const res = await client.get("/api/recommendations/generate");
      setRecs(res.data);
    } finally {
      setBusy(false);
    }
  };

  const feedback = async (id, accepted) => {
    await client.post(`/api/recommendations/${id}/feedback?accepted=${accepted}`);
    setRecs((rs) => rs.map((r) => (r.id === id ? { ...r, accepted } : r)));
  };

  return (
    <Layout>
      <PageHeader title="Recommendations" subtitle="Derived from statistical patterns in your own logged sessions — never guessed." />

      <button className="btn btn-primary" onClick={generate} disabled={busy} style={{ marginBottom: 20 }}>
        {busy ? "Analyzing your history…" : "Generate recommendations"}
      </button>

      {recs && (
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {recs.map((r) => (
            <div key={r.id} className="panel" style={{ padding: 18 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 16 }}>
                <div>
                  <span className="tag" style={{ marginBottom: 8, display: "inline-block" }}>{r.category.replace("_", " ")}</span>
                  <div style={{ fontSize: 15, marginBottom: 6 }}>{r.text}</div>
                  <div style={{ fontSize: 12.5, color: "var(--text-faint)" }}>{r.reason}</div>
                </div>
                <div style={{ display: "flex", gap: 6, flexShrink: 0 }}>
                  <button
                    className="btn"
                    style={{ padding: "6px 10px", borderColor: r.accepted === true ? "var(--good)" : "var(--border)" }}
                    onClick={() => feedback(r.id, true)}
                  >
                    ✓
                  </button>
                  <button
                    className="btn"
                    style={{ padding: "6px 10px", borderColor: r.accepted === false ? "var(--danger)" : "var(--border)" }}
                    onClick={() => feedback(r.id, false)}
                  >
                    ✕
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </Layout>
  );
}
