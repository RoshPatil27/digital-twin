import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: "◈" },
  { to: "/log", label: "Log a session", icon: "＋" },
  { to: "/predictions", label: "Predictions", icon: "◇" },
  { to: "/communication", label: "Communication", icon: "✉" },
  { to: "/recommendations", label: "Recommendations", icon: "↗" },
  { to: "/assistant", label: "Ask your twin", icon: "◎" },
];

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <aside
        style={{
          width: 240,
          flexShrink: 0,
          borderRight: "1px solid var(--border-soft)",
          padding: "28px 18px",
          display: "flex",
          flexDirection: "column",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "0 8px 32px 8px" }}>
          <div
            style={{
              width: 30, height: 30, borderRadius: 8,
              background: "linear-gradient(135deg, var(--you), var(--twin))",
            }}
          />
          <div>
            <div style={{ fontFamily: "var(--font-display)", fontWeight: 700, fontSize: 15 }}>
              Digital Twin
            </div>
            <div style={{ fontSize: 10, color: "var(--text-faint)" }}>personal build</div>
          </div>
        </div>

        <nav style={{ display: "flex", flexDirection: "column", gap: 2, flex: 1 }}>
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              style={({ isActive }) => ({
                display: "flex",
                alignItems: "center",
                gap: 10,
                padding: "10px 12px",
                borderRadius: 8,
                fontSize: 14,
                fontWeight: 500,
                textDecoration: "none",
                color: isActive ? "var(--text)" : "var(--text-muted)",
                background: isActive ? "var(--bg-panel-raised)" : "transparent",
                borderLeft: isActive ? "2px solid var(--twin)" : "2px solid transparent",
              })}
            >
              <span style={{ width: 16, textAlign: "center", opacity: 0.8 }}>{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div style={{ borderTop: "1px solid var(--border-soft)", paddingTop: 16, marginTop: 16 }}>
          <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8, padding: "0 8px" }}>
            {user?.full_name || user?.email}
          </div>
          <button
            className="btn"
            style={{ width: "100%", justifyContent: "center", fontSize: 13 }}
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            Sign out
          </button>
        </div>
      </aside>

      <main style={{ flex: 1, padding: "32px 40px", maxWidth: 1200 }}>{children}</main>
    </div>
  );
}
