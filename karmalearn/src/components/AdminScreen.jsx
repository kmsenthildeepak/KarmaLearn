import React, { useState, useEffect } from "react";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { Users, BarChart3, Target, Settings, Info } from "lucide-react";
import { COLORS, FONT_HEAD, FONT_BODY, ScreenHeader, GhostButton } from "./common";
import { authApi } from "../api/authApi";

const ADMIN_GAPS = [
  { name: "Data Visualization", value: 41 },
  { name: "Python", value: 35 },
  { name: "Data Analytics", value: 28 },
  { name: "Digital Governance", value: 19 },
];

export default function AdminScreen() {
  const [liveOverview, setLiveOverview] = useState(null);

  useEffect(() => {
    authApi.getAdminOverview()
      .then((res) => setLiveOverview(res))
      .catch((err) => console.warn("Admin overview fetch skipped/failed:", err.message));
  }, []);

  return (
    <div>
      <ScreenHeader
        eyebrow="Administrator"
        title="Admin Overview"
        subtitle="Organization-wide competency and learning analytics across statistical cadres."
      />

      <div style={{
        background: "#FFF9E6", border: `1px solid ${COLORS.saffron}50`, borderRadius: 8,
        padding: "12px 16px", display: "flex", alignItems: "center", gap: 10, marginBottom: 22,
      }}>
        <Info size={16} color={COLORS.saffron} />
        <span style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.ink }}>
          <strong>Prototype analytics:</strong> Database counts reflect live TiDB/Spring Boot records; cadre-level distribution charts shown below are demonstration values for SIH26101 prototype review.
        </span>
      </div>

      <div style={{ display: "flex", gap: 14, marginBottom: 26, flexWrap: "wrap" }}>
        {[
          { label: "Total Learners (Live DB)", value: liveOverview ? String(liveOverview.total_learners) : "—", icon: Users },
          { label: "Completed / Active Assessments", value: liveOverview ? String(liveOverview.total_assessments) : "—", icon: BarChart3 },
          { label: "Quizzes & AI Cycles", value: liveOverview ? `${liveOverview.total_quizzes} / ${liveOverview.total_learning_cycles}` : "—", icon: Target },
        ].map((s) => (
          <div key={s.label} style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 18, flex: "1 1 200px" }}>
            <s.icon size={16} color={COLORS.navy} style={{ marginBottom: 8 }} />
            <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.muted }}>{s.label}</div>
            <div style={{ fontFamily: FONT_HEAD, fontSize: 20, color: COLORS.ink }}>{s.value}</div>
          </div>
        ))}
      </div>

      <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 18, marginBottom: 22 }}>
        <div style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 12 }}>
          Sample competency gap distribution across cadres (Prototype Aggregate)
        </div>
        <div style={{ width: "100%", height: 220, minWidth: 0 }}>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={ADMIN_GAPS} margin={{ left: -20, right: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={COLORS.line} vertical={false} />
              <XAxis dataKey="name" interval={0} tick={{ fontFamily: FONT_BODY, fontSize: 11, fill: COLORS.muted }} />
              <YAxis tick={{ fontFamily: FONT_BODY, fontSize: 11, fill: COLORS.muted }} />
              <Tooltip />
              <Bar isAnimationActive={false} dataKey="value" radius={[5, 5, 0, 0]}>
                {ADMIN_GAPS.map((_, i) => <Cell key={i} fill={COLORS.navy} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
        {["Manage Competencies", "Manage Learning Resources", "View Learner Progress", "View Skill Gap Analytics"].map((b) => (
          <GhostButton key={b} icon={Settings} onClick={() => {}}>{b}</GhostButton>
        ))}
      </div>
    </div>
  );
}
