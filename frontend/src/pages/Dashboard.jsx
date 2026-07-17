import { useEffect, useState } from "react";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import client from "../api/client";
import Layout from "../components/Layout";
import StatCard from "../components/StatCard";
import DailyRhythmRing from "../components/DailyRhythmRing";

export default function Dashboard() {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    client.get("/api/dashboard/profile").then((res) => {
      setProfile(res.data);
      setLoading(false);
    });
  }, []);

  if (loading) return <Layout><Empty text="Reading your history…" /></Layout>;

  if (!profile?.has_data) {
    return (
      <Layout>
        <PageHeader title="Overview" subtitle="Your digital twin profile" />
        <div className="panel" style={{ textAlign: "center", padding: "60px 30px" }}>
          <div style={{ fontSize: 15, color: "var(--text-muted)", marginBottom: 18 }}>
            No sessions logged yet. Your twin has nothing to reflect back until you give it something to learn from.
          </div>
          <a href="/log" className="btn btn-you">Log your first session</a>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <PageHeader title="Overview" subtitle={`Built from ${profile.n_sessions} logged session${profile.n_sessions === 1 ? "" : "s"}`} />

      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16, marginBottom: 24 }}>
        <StatCard label="Avg. productivity" value={profile.avg_productivity_score} unit="/100" accent="you" />
        <StatCard label="Avg. focus" value={profile.avg_focus} unit="/10" accent="you" />
        <StatCard label="Task completion" value={profile.task_completion_rate} unit="%" accent="you" />
        <StatCard label="Preferred work" value={profile.preferred_task_category} accent="twin" />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.4fr 1fr", gap: 20 }}>
        <div className="panel">
          <div className="panel-title">Productivity trend</div>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={profile.productivity_trend}>
              <CartesianGrid stroke="var(--border-soft)" vertical={false} />
              <XAxis dataKey="date" tick={{ fill: "var(--text-faint)", fontSize: 11 }} axisLine={{ stroke: "var(--border)" }} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fill: "var(--text-faint)", fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ background: "var(--bg-panel-raised)", border: "1px solid var(--border)", borderRadius: 8, fontSize: 13 }}
                labelStyle={{ color: "var(--text-muted)" }}
              />
              <Line type="monotone" dataKey="productivity_score" stroke="var(--you)" strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="panel" style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
          <div className="panel-title" style={{ alignSelf: "flex-start" }}>Daily rhythm</div>
          <DailyRhythmRing data={profile.focus_heatmap_by_hour} />
          <div style={{ fontSize: 12, color: "var(--text-faint)", textAlign: "center", marginTop: 8 }}>
            Wedge length = your average logged productivity, by time of day
          </div>
        </div>
      </div>
    </Layout>
  );
}

export function PageHeader({ title, subtitle }) {
  return (
    <div style={{ marginBottom: 28 }}>
      <h1 style={{ fontFamily: "var(--font-display)", fontSize: 26, margin: 0 }}>{title}</h1>
      {subtitle && <p style={{ color: "var(--text-muted)", margin: "6px 0 0" }}>{subtitle}</p>}
    </div>
  );
}

export function Empty({ text }) {
  return <div style={{ color: "var(--text-muted)", padding: 40 }}>{text}</div>;
}
