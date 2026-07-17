import { useState } from "react";
import client from "../api/client";
import Layout from "../components/Layout";
import { PageHeader } from "./Dashboard";

const CATEGORIES = ["coding", "meetings", "learning", "writing", "admin", "design"];

export default function Predictions() {
  const [form, setForm] = useState({
    start_hour: 10, duration_hours: 2, task_category: "coding",
    planned_tasks: 3, self_reported_focus: 7, interruptions: 1, mood: 6,
  });
  const [result, setResult] = useState(null);
  const [retrainInfo, setRetrainInfo] = useState(null);
  const [busy, setBusy] = useState(false);
  const [retraining, setRetraining] = useState(false);

  const set = (key) => (e) => {
    const val = e.target.type === "number" ? Number(e.target.value) : e.target.value;
    setForm((f) => ({ ...f, [key]: val }));
  };

  const predict = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await client.post("/api/predictions/predict", form);
      setResult(res.data);
    } finally {
      setBusy(false);
    }
  };

  const retrain = async () => {
    setRetraining(true);
    try {
      const res = await client.post("/api/predictions/retrain");
      setRetrainInfo(res.data);
    } finally {
      setRetraining(false);
    }
  };

  const maxImpact = result ? Math.max(...result.top_features.map((f) => Math.abs(f.impact)), 1) : 1;

  return (
    <Layout>
      <PageHeader title="Predictions" subtitle="Simulate a session before you work it, and see exactly why the model expects what it does." />

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
        <form onSubmit={predict} className="panel">
          <div className="panel-title">Describe a planned session</div>
          <div className="field-row">
            <div className="field">
              <label>Start time</label>
              <input type="number" step="0.5" value={form.start_hour} onChange={set("start_hour")} />
            </div>
            <div className="field">
              <label>Duration (hrs)</label>
              <input type="number" step="0.25" value={form.duration_hours} onChange={set("duration_hours")} />
            </div>
          </div>
          <div className="field">
            <label>Task category</label>
            <select value={form.task_category} onChange={set("task_category")}>
              {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div className="field-row">
            <div className="field">
              <label>Expected focus (1-10)</label>
              <input type="number" min="1" max="10" value={form.self_reported_focus} onChange={set("self_reported_focus")} />
            </div>
            <div className="field">
              <label>Expected interruptions</label>
              <input type="number" min="0" value={form.interruptions} onChange={set("interruptions")} />
            </div>
          </div>
          <button className="btn btn-primary" disabled={busy}>{busy ? "Predicting…" : "Predict productivity"}</button>
        </form>

        <div className="panel">
          <div className="panel-title">Model prediction</div>
          {!result && <div style={{ color: "var(--text-faint)", padding: "30px 0" }}>Run a prediction to see results here.</div>}
          {result && (
            <>
              <div style={{ display: "flex", alignItems: "baseline", gap: 10, marginBottom: 6 }}>
                <div className="stat-number" style={{ color: "var(--twin)" }}>{result.predicted_score}</div>
                <div style={{ color: "var(--text-muted)" }}>/ 100 predicted productivity</div>
              </div>
              <div style={{ fontSize: 12, color: "var(--text-faint)", marginBottom: 20 }}>
                Confidence {Math.round(result.confidence * 100)}% · model: <span className="mono">{result.model_version}</span>
              </div>

              <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 10, textTransform: "uppercase", letterSpacing: "0.04em" }}>
                Why (SHAP feature impact)
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {result.top_features.map((f) => (
                  <div key={f.feature}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5, marginBottom: 4 }}>
                      <span style={{ color: "var(--text-muted)" }}>{f.feature}</span>
                      <span className="mono" style={{ color: f.impact >= 0 ? "var(--good)" : "var(--danger)" }}>
                        {f.impact >= 0 ? "+" : ""}{f.impact}
                      </span>
                    </div>
                    <div style={{ height: 6, background: "var(--bg-inset)", borderRadius: 4, overflow: "hidden" }}>
                      <div
                        style={{
                          height: "100%",
                          width: `${(Math.abs(f.impact) / maxImpact) * 100}%`,
                          background: f.impact >= 0 ? "var(--good)" : "var(--danger)",
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>

      <div className="panel" style={{ marginTop: 20 }}>
        <div className="panel-title">Model training</div>
        <p style={{ fontSize: 13, color: "var(--text-muted)", maxWidth: 560 }}>
          The model bootstraps on a synthetic dataset so predictions work from day one, then
          blends in your real logged sessions as they accumulate — and leans on them fully once
          you've logged enough. Retrain any time after logging new sessions.
        </p>
        <button className="btn" onClick={retrain} disabled={retraining}>
          {retraining ? "Retraining…" : "Retrain on my data"}
        </button>
        {retrainInfo && (
          <div style={{ marginTop: 16, fontSize: 13 }}>
            <div style={{ color: "var(--text-muted)", marginBottom: 6 }}>{retrainInfo.note}</div>
            <div style={{ display: "flex", gap: 20 }} className="mono">
              <span>RMSE {retrainInfo.cross_validation_metrics.rmse_mean.toFixed(2)}</span>
              <span>MAE {retrainInfo.cross_validation_metrics.mae_mean.toFixed(2)}</span>
              {retrainInfo.cross_validation_metrics.r2_mean !== null && (
                <span>R² {retrainInfo.cross_validation_metrics.r2_mean.toFixed(2)}</span>
              )}
            </div>
          </div>
        )}
      </div>
    </Layout>
  );
}
