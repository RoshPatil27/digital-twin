import { useState } from "react";
import client from "../api/client";
import Layout from "../components/Layout";
import { PageHeader } from "./Dashboard";

const CATEGORIES = ["coding", "meetings", "learning", "writing", "admin", "design"];

const initial = {
  start_hour: 9,
  duration_hours: 2,
  task_category: "coding",
  planned_tasks: 3,
  completed_tasks: 3,
  self_reported_focus: 6,
  interruptions: 1,
  mood: 6,
  notes: "",
  productivity_score: 70,
};

export default function LogSession() {
  const [form, setForm] = useState(initial);
  const [status, setStatus] = useState(null);
  const [busy, setBusy] = useState(false);

  const set = (key) => (e) => {
    const val = e.target.type === "number" ? Number(e.target.value) : e.target.value;
    setForm((f) => ({ ...f, [key]: val }));
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setStatus(null);
    try {
      await client.post("/api/sessions", form);
      setStatus({ ok: true, msg: "Session logged. Your twin just got a little more accurate." });
      setForm(initial);
    } catch (err) {
      setStatus({ ok: false, msg: err?.response?.data?.detail || "Something went wrong." });
    } finally {
      setBusy(false);
    }
  };

  return (
    <Layout>
      <PageHeader title="Log a session" subtitle="Takes under a minute. This is the only data your twin ever learns from." />

      {status && (
        <div className={status.ok ? "panel" : "error-banner"} style={status.ok ? { borderColor: "var(--good)", marginBottom: 20, padding: 14, color: "var(--good)" } : {}}>
          {status.msg}
        </div>
      )}

      <form onSubmit={submit} className="panel" style={{ maxWidth: 640 }}>
        <div className="field-row">
          <div className="field">
            <label>Start time (24h, e.g. 9.5 = 9:30am)</label>
            <input type="number" step="0.5" min="0" max="24" value={form.start_hour} onChange={set("start_hour")} required />
          </div>
          <div className="field">
            <label>Duration (hours)</label>
            <input type="number" step="0.25" min="0.25" max="16" value={form.duration_hours} onChange={set("duration_hours")} required />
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
            <label>Tasks planned</label>
            <input type="number" min="0" value={form.planned_tasks} onChange={set("planned_tasks")} />
          </div>
          <div className="field">
            <label>Tasks completed</label>
            <input type="number" min="0" value={form.completed_tasks} onChange={set("completed_tasks")} />
          </div>
        </div>

        <div className="field-row">
          <div className="field">
            <label>Focus (1-10)</label>
            <input type="number" min="1" max="10" value={form.self_reported_focus} onChange={set("self_reported_focus")} required />
          </div>
          <div className="field">
            <label>Interruptions</label>
            <input type="number" min="0" value={form.interruptions} onChange={set("interruptions")} />
          </div>
        </div>

        <div className="field-row">
          <div className="field">
            <label>Mood (1-10, optional)</label>
            <input type="number" min="1" max="10" value={form.mood} onChange={set("mood")} />
          </div>
          <div className="field">
            <label>Your own productivity rating (0-100)</label>
            <input type="number" min="0" max="100" value={form.productivity_score} onChange={set("productivity_score")} required />
          </div>
        </div>

        <div className="field">
          <label>Notes (optional — feeds the assistant &amp; communication analyzer)</label>
          <textarea rows={3} value={form.notes} onChange={set("notes")} />
        </div>

        <button className="btn btn-you" disabled={busy}>{busy ? "Saving…" : "Save session"}</button>
      </form>
    </Layout>
  );
}
