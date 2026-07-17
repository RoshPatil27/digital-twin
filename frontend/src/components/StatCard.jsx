export default function StatCard({ label, value, unit, accent = "you" }) {
  return (
    <div className="panel" style={{ padding: 20 }}>
      <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>{label}</div>
      <div className="stat-number" style={{ color: `var(--${accent})` }}>
        {value}
        {unit && <span style={{ fontSize: 15, color: "var(--text-muted)", marginLeft: 4 }}>{unit}</span>}
      </div>
    </div>
  );
}
