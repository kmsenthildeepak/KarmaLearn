import React from "react";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from "recharts";
import { RefreshCw, TrendingUp } from "lucide-react";
import {
  COLORS, FONT_HEAD, FONT_BODY, ScreenHeader, PrimaryButton, GhostButton,
} from "./common";

export default function ProfileScreen({
  baselineCompetencies = [],
  competencies = [],
  onRefresh,
}) {
  const currentList = Array.isArray(competencies) ? competencies : [];
  const baseMap = {};
  if (Array.isArray(baselineCompetencies)) {
    baselineCompetencies.forEach((b) => {
      baseMap[b.competency || b.name] = Number(b.score ?? b.value) || 0;
    });
  }

  // Build comparison rows
  const rows = currentList.map((c) => {
    const name = c.competency || c.name;
    const current = Math.round(Number(c.score ?? c.value) || 0);
    const baseline = Math.round(baseMap[name] ?? current);
    return {
      name,
      baseline,
      current,
      diff: current - baseline,
    };
  });

  const overallBaseline = rows.length > 0
    ? Math.round(rows.reduce((s, r) => s + r.baseline, 0) / rows.length)
    : 0;
  const overallCurrent = rows.length > 0
    ? Math.round(rows.reduce((s, r) => s + r.current, 0) / rows.length)
    : 0;

  return (
    <div>
      <ScreenHeader
        eyebrow="Step 8 of the loop"
        title="Updated Competency Profile"
        subtitle="Your competency profile has been updated based on your latest assessment and learning verification."
      />

      <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, overflow: "hidden", marginBottom: 22 }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontFamily: FONT_BODY, fontSize: 13.5 }}>
          <thead>
            <tr style={{ background: COLORS.paper, textAlign: "left" }}>
              {["Competency", "Baseline", "Current", "Change"].map((h) => (
                <th key={h} style={{ padding: "10px 16px", color: COLORS.muted, fontWeight: 600, fontSize: 12 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.name} style={{ borderTop: `1px solid ${COLORS.line}` }}>
                <td style={{ padding: "11px 16px", color: COLORS.ink, fontWeight: 500 }}>{r.name}</td>
                <td style={{ padding: "11px 16px", color: COLORS.muted }}>{r.baseline}%</td>
                <td style={{ padding: "11px 16px", fontWeight: 700, color: r.diff > 0 ? COLORS.teal : COLORS.ink }}>
                  {r.current}%
                </td>
                <td style={{ padding: "11px 16px" }}>
                  {r.diff > 0 ? (
                    <span style={{ fontSize: 12, fontWeight: 700, color: COLORS.teal }}>+{r.diff}%</span>
                  ) : r.diff < 0 ? (
                    <span style={{ fontSize: 12, fontWeight: 700, color: COLORS.rose }}>{r.diff}%</span>
                  ) : (
                    <span style={{ fontSize: 12, color: COLORS.muted }}>0%</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Comparison Cards */}
      <div style={{ display: "flex", gap: 14, marginBottom: 24, flexWrap: "wrap" }}>
        <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 18, flex: "1 1 200px" }}>
          <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.muted }}>Overall — Baseline</div>
          <div style={{ fontFamily: FONT_HEAD, fontSize: 26, color: COLORS.ink, fontWeight: 600, marginTop: 4 }}>
            {overallBaseline}%
          </div>
        </div>
        <div style={{ background: COLORS.navy, borderRadius: 10, padding: 18, flex: "1 1 200px", color: "#fff" }}>
          <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: "#B9C0CE" }}>Overall — Current</div>
          <div style={{ fontFamily: FONT_HEAD, fontSize: 26, fontWeight: 600, marginTop: 4 }}>
            {overallCurrent}%
          </div>
        </div>
        <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 18, flex: "1 1 200px" }}>
          <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.muted }}>Net Cadre Progress</div>
          <div style={{ fontFamily: FONT_HEAD, fontSize: 26, color: overallCurrent - overallBaseline >= 0 ? COLORS.teal : COLORS.rose, fontWeight: 600, marginTop: 4 }}>
            {overallCurrent - overallBaseline >= 0 ? `+${overallCurrent - overallBaseline}%` : `${overallCurrent - overallBaseline}%`}
          </div>
        </div>
      </div>

      {/* Recharts Grouped Comparison Chart */}
      <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 20, marginBottom: 24 }}>
        <div style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 14 }}>
          Competency Progression: Baseline vs Current Assessed Levels
        </div>
        {rows.length === 0 ? (
          <div style={{ fontFamily: FONT_BODY, fontSize: 13, color: COLORS.muted, padding: "24px 0" }}>
            No competency profile records available to chart.
          </div>
        ) : (
          <div style={{ width: "100%", height: 290, minWidth: 0 }}>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={rows} margin={{ top: 10, right: 16, left: -10, bottom: 25 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={COLORS.line} vertical={false} />
                <XAxis
                  dataKey="name"
                  interval={0}
                  angle={-15}
                  textAnchor="end"
                  height={55}
                  tick={{ fontFamily: FONT_BODY, fontSize: 11, fill: COLORS.muted }}
                />
                <YAxis domain={[0, 100]} tick={{ fontFamily: FONT_BODY, fontSize: 11, fill: COLORS.muted }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontFamily: FONT_BODY, fontSize: 12 }} />
                <Bar isAnimationActive={false} dataKey="baseline" name="Baseline Score" fill="#B9C0CE" radius={[4, 4, 0, 0]} />
                <Bar isAnimationActive={false} dataKey="current" name="Current Score" fill={COLORS.teal} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {onRefresh && (
        <GhostButton icon={RefreshCw} onClick={onRefresh}>
          Refresh Competency Data from Database
        </GhostButton>
      )}
    </div>
  );
}
