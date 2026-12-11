import React, { useState, useEffect } from "react";
import { Sparkles, ArrowRight, Info, AlertTriangle } from "lucide-react";
import { competencyApi } from "../api/competencyApi";
import { learnerApi } from "../api/learnerApi";
import {
  COLORS, FONT_HEAD, FONT_BODY, gapColor, priorityBadgeStyle,
  ScreenHeader, PrimaryButton, GhostButton, AILoadingLine, ErrorAlert,
} from "./common";

export default function GapAnalysisScreen({ learnerId = "LEARNER-ARUN-001", learner, setScreen, onGapsAnalyzed }) {
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState(null);
  const [data, setData] = useState(null);

  useEffect(() => {
    runAnalysis();
  }, [learnerId]);

  const runAnalysis = async () => {
    setAnalyzing(true);
    setError(null);
    try {
      // Fetch latest persisted competencies directly from backend database (source of truth)
      let currentScoresMap = null;
      try {
        const compList = await learnerApi.getCompetencies(learnerId);
        if (compList && Array.isArray(compList) && compList.length > 0) {
          currentScoresMap = {};
          compList.forEach((c) => {
            currentScoresMap[c.competency] = c.score;
          });
        }
      } catch (fetchErr) {
        console.warn("Could not pre-fetch current competencies from DB:", fetchErr);
      }

      const roleToUse = learner?.role || null;
      const res = await competencyApi.analyzeCompetencies(learnerId, roleToUse, currentScoresMap);
      setData(res);
      if (onGapsAnalyzed) {
        onGapsAnalyzed(res);
      }
    } catch (err) {
      setError(err.message || "Failed to analyze competencies from backend.");
    } finally {
      setAnalyzing(false);
    }
  };

  const gaps = data?.gaps || [];
  const prioritySummary = data?.priority_summary || {};
  const aiSummary = data?.ai_summary;

  return (
    <div>
      <ScreenHeader
        eyebrow="Step 3 of the loop"
        title="AI Competency Analysis"
        subtitle={`Required competency levels for ${data?.role || learner?.role || "Assigned Role"}, compared against assessed database levels.`}
      />

      {data?.disclaimer && (
        <div style={{
          background: "#FFF9E6", border: `1px solid ${COLORS.saffron}50`, borderRadius: 8,
          padding: "12px 16px", display: "flex", alignItems: "flex-start", gap: 10, marginBottom: 20,
        }}>
          <Info size={16} color={COLORS.saffron} style={{ marginTop: 2, flexShrink: 0 }} />
          <span style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.ink, lineHeight: 1.4 }}>
            {data.disclaimer}
          </span>
        </div>
      )}

      {error && <ErrorAlert message={error} onRetry={runAnalysis} />}
      {analyzing && <AILoadingLine text="AI is analyzing the learner profile and assessment results..." />}

      {data && !analyzing && (
        <>
          <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, overflow: "hidden", marginBottom: 22 }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontFamily: FONT_BODY, fontSize: 13.5 }}>
              <thead>
                <tr style={{ background: COLORS.paper, textAlign: "left" }}>
                  {["Competency", "Required", "Current", "Gap", "Priority"].map((h) => (
                    <th key={h} style={{ padding: "10px 16px", color: COLORS.muted, fontWeight: 600, fontSize: 12 }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {gaps.map((r) => {
                  const pStyle = priorityBadgeStyle(r.priority);
                  return (
                    <tr key={r.competency} style={{ borderTop: `1px solid ${COLORS.line}` }}>
                      <td style={{ padding: "11px 16px", color: COLORS.ink, fontWeight: 500 }}>{r.competency}</td>
                      <td style={{ padding: "11px 16px", color: COLORS.muted }}>{Math.round(r.required_score)}%</td>
                      <td style={{ padding: "11px 16px", color: COLORS.muted }}>{Math.round(r.current_score)}%</td>
                      <td style={{ padding: "11px 16px", fontWeight: 700, color: gapColor(r.gap) }}>
                        {r.gap > 0
                          ? `+${Math.round(r.gap)}%`
                          : r.gap < 0
                            ? `${Math.round(r.gap)}% (above target)`
                            : "0% (on target)"}
                      </td>
                      <td style={{ padding: "11px 16px" }}>
                        <span style={{
                          fontSize: 11, fontWeight: 700, padding: "3px 9px", borderRadius: 99,
                          ...pStyle,
                        }}>
                          {r.priority}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {/* AI Identified Priority Gaps */}
          <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 18, marginBottom: 22 }}>
            <div style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 12 }}>
              AI Identified Priority Gaps
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {gaps.filter((g) => g.priority === "HIGH" || g.priority === "MEDIUM").length === 0 ? (
                <div style={{ fontFamily: FONT_BODY, fontSize: 13, color: COLORS.teal }}>
                  No deficiency gaps detected — all competencies meet or exceed role baseline targets.
                </div>
              ) : gaps.filter((g) => g.priority === "HIGH" || g.priority === "MEDIUM").map((g, i) => {
                const pStyle = priorityBadgeStyle(g.priority);
                return (
                  <div key={g.competency} style={{ display: "flex", alignItems: "center", gap: 10, fontFamily: FONT_BODY, fontSize: 13.5 }}>
                    <span style={{
                      width: 22, height: 22, borderRadius: 6, background: COLORS.paper,
                      display: "flex", alignItems: "center", justifyContent: "center",
                      fontSize: 11, fontWeight: 700, color: COLORS.navy,
                    }}>
                      {i + 1}
                    </span>
                    <span style={{ color: COLORS.ink, fontWeight: 500 }}>{g.competency}</span>
                    <span style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.muted }}>
                      (Gap: {Math.round(g.gap)}%)
                    </span>
                    <span style={{
                      marginLeft: "auto", fontSize: 11, fontWeight: 700, padding: "3px 9px", borderRadius: 99,
                      ...pStyle,
                    }}>
                      {g.priority} PRIORITY
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* AI Narrative Explanation */}
          {aiSummary && (
            <div style={{
              background: COLORS.paper, borderRadius: 10, padding: 18, marginBottom: 24,
              borderLeft: `3px solid ${COLORS.saffron}`,
            }}>
              <div style={{ fontFamily: FONT_BODY, fontSize: 12, fontWeight: 700, color: COLORS.ink, marginBottom: 6, letterSpacing: 0.5 }}>
                AI COMPETENCY DIAGNOSIS
              </div>
              <div style={{ fontFamily: FONT_BODY, fontSize: 13.5, color: COLORS.ink, lineHeight: 1.5 }}>
                {aiSummary}
              </div>
            </div>
          )}

          <div style={{ display: "flex", gap: 12 }}>
            <PrimaryButton icon={ArrowRight} onClick={() => setScreen("learning")}>
              Generate Personalized Learning Path
            </PrimaryButton>
            <GhostButton icon={Sparkles} onClick={runAnalysis}>
              Re-analyze Gaps
            </GhostButton>
          </div>
        </>
      )}
    </div>
  );
}
