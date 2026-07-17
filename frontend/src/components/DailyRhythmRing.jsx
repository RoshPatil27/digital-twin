import { useMemo } from "react";

/**
 * The "Daily Rhythm" ring — the one signature visual of the app.
 * A full 24-hour clock face where each 2-hour wedge's radius encodes
 * average logged productivity in that window. It's meant to read like
 * a chronobiology chart — literally showing the shape of a person's day.
 *
 * data: { "8": 82.0, "10": 75.4, ... }  (hour-bucket -> avg score 0-100)
 */
export default function DailyRhythmRing({ data = {}, size = 280 }) {
  const buckets = useMemo(() => Array.from({ length: 12 }, (_, i) => i * 2), []);
  const center = size / 2;
  const innerR = size * 0.16;
  const maxR = size * 0.46;

  const wedges = buckets.map((hour) => {
    const value = data[String(hour)];
    const hasData = value !== undefined && value !== null;
    const r = hasData ? innerR + (maxR - innerR) * (value / 100) : innerR + 4;

    const startAngle = (hour / 24) * 2 * Math.PI - Math.PI / 2;
    const endAngle = ((hour + 2) / 24) * 2 * Math.PI - Math.PI / 2;
    const midAngle = (startAngle + endAngle) / 2;

    const pad = 0.045; // gap between wedges, radians
    const a0 = startAngle + pad;
    const a1 = endAngle - pad;

    const x0 = center + innerR * Math.cos(a0);
    const y0 = center + innerR * Math.sin(a0);
    const x1 = center + r * Math.cos(a0);
    const y1 = center + r * Math.sin(a0);
    const x2 = center + r * Math.cos(a1);
    const y2 = center + r * Math.sin(a1);
    const x3 = center + innerR * Math.cos(a1);
    const y3 = center + innerR * Math.sin(a1);

    const path = `M ${x0} ${y0} L ${x1} ${y1} A ${r} ${r} 0 0 1 ${x2} ${y2} L ${x3} ${y3} A ${innerR} ${innerR} 0 0 0 ${x0} ${y0} Z`;

    const labelR = maxR + 16;
    const lx = center + labelR * Math.cos(midAngle);
    const ly = center + labelR * Math.sin(midAngle);

    return { hour, path, hasData, value, lx, ly };
  });

  return (
    <svg viewBox={`0 0 ${size} ${size}`} width="100%" style={{ maxWidth: size }}>
      <defs>
        <radialGradient id="ringFade" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="var(--you)" stopOpacity="0.95" />
          <stop offset="100%" stopColor="var(--you)" stopOpacity="0.55" />
        </radialGradient>
      </defs>

      {/* faint reference rings at 25/50/75/100 */}
      {[0.25, 0.5, 0.75, 1].map((f) => (
        <circle
          key={f}
          cx={center}
          cy={center}
          r={innerR + (maxR - innerR) * f}
          fill="none"
          stroke="var(--border)"
          strokeWidth="1"
          strokeDasharray="2 4"
        />
      ))}

      {wedges.map((w) => (
        <path
          key={w.hour}
          d={w.path}
          fill={w.hasData ? "url(#ringFade)" : "var(--bg-inset)"}
          stroke={w.hasData ? "var(--you)" : "var(--border)"}
          strokeWidth="1"
          style={{ transition: "d 400ms ease" }}
        />
      ))}

      {wedges.map((w) => (
        <text
          key={`label-${w.hour}`}
          x={w.lx}
          y={w.ly}
          textAnchor="middle"
          dominantBaseline="middle"
          fontSize="9"
          fontFamily="var(--font-mono)"
          fill="var(--text-faint)"
        >
          {String(w.hour).padStart(2, "0")}
        </text>
      ))}

      <circle cx={center} cy={center} r={innerR - 4} fill="var(--bg-panel)" stroke="var(--border)" />
      <text
        x={center}
        y={center - 4}
        textAnchor="middle"
        fontSize="10"
        fontFamily="var(--font-mono)"
        fill="var(--text-faint)"
      >
        RHYTHM
      </text>
      <text
        x={center}
        y={center + 12}
        textAnchor="middle"
        fontSize="10"
        fontFamily="var(--font-mono)"
        fill="var(--you)"
      >
        24H
      </text>
    </svg>
  );
}
