import React, { useState, useEffect } from "react";
import { FileUp, Sparkles, BookOpen, Clock, ChevronDown, ChevronUp, Award } from "lucide-react";
import { learningApi } from "../api/learningApi";
import {
  COLORS, FONT_HEAD, FONT_BODY, priorityBadgeStyle,
  ScreenHeader, PrimaryButton, GhostButton, AILoadingLine, ErrorAlert,
} from "./common";

export default function LearningScreen({ learnerId = "LEARNER-ARUN-001", gapsData, setScreen }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [recommendations, setRecommendations] = useState(null);
  const [expandedResource, setExpandedResource] = useState(null);

  useEffect(() => {
    loadRecommendations();
  }, [gapsData]);

  const loadRecommendations = async () => {
    setLoading(true);
    setError(null);
    try {
      // Build gaps map from gapsData if available, else {}
      const gapsMap = {};
      if (gapsData?.gaps) {
        gapsData.gaps.forEach((g) => {
          gapsMap[g.competency] = g.gap;
        });
      }

      const res = await learningApi.recommendLearning(learnerId, gapsMap);
      setRecommendations(res);
    } catch (err) {
      setError(err.message || "Failed to load personalized learning recommendations.");
    } finally {
      setLoading(false);
    }
  };

  const learningPaths = recommendations?.learning_paths || [];
  const allResources = recommendations?.all_ranked_resources || [];
  const computedHours = learningPaths.reduce((acc, p) => acc + (Number(p.estimated_learning_time_hours) || 0), 0);
  const rawTotalHours = recommendations?.total_recommended_hours;
  const totalHoursDisplay = (rawTotalHours !== null && rawTotalHours !== undefined && rawTotalHours > 0)
    ? `${rawTotalHours} hours`
    : (computedHours > 0
      ? `${Math.round(computedHours * 10) / 10} hours`
      : (learningPaths.length === 0 && allResources.length > 0 ? "Duration unavailable" : "0 hours"));
  const recommendationMode = recommendations?.recommendation_mode || "REMEDIATION";
  const recommendationNote = recommendations?.recommendation_note;

  return (
    <div>
      <ScreenHeader
        eyebrow="Step 4 of the loop"
        title="Your Personalized Learning Path"
        subtitle="Hybrid course recommendations synthesized from curated prototype catalogs modeled after iGOT Karmayogi & TPAC/NSSTA."
      />

      {error && <ErrorAlert message={error} onRetry={loadRecommendations} />}
      {loading && <AILoadingLine text="Synthesizing personalized learning recommendations from prototype course catalogs..." />}

      {recommendations && !loading && (
        <>
          {recommendationNote && (
            <div style={{
              background: "#FFF9E6", border: `1px solid ${COLORS.saffron}50`, borderRadius: 8,
              padding: "12px 16px", marginBottom: 16, fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.ink,
            }}>
              <strong style={{ marginRight: 6 }}>[{recommendationMode}]</strong>
              {recommendationNote}
            </div>
          )}

          {/* Header Summary */}
          <div style={{
            background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10,
            padding: "16px 20px", marginBottom: 22, display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12,
          }}>
            <div>
              <div style={{ fontFamily: FONT_HEAD, fontSize: 16, color: COLORS.ink, fontWeight: 600 }}>
                {recommendations.role} Track · {recommendations.department}
              </div>
              <div style={{ fontFamily: FONT_BODY, fontSize: 13, color: COLORS.muted, marginTop: 2 }}>
                Found {learningPaths.length} prioritized tracks and {allResources.length} targeted course modules
              </div>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 6, background: `${COLORS.navy}0C`, padding: "8px 14px", borderRadius: 8 }}>
              <Clock size={16} color={COLORS.navy} />
              <span style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.navy }}>
                Total: {totalHoursDisplay}
              </span>
            </div>
          </div>

          {/* Prioritized Learning Paths */}
          <div style={{ display: "flex", flexDirection: "column", gap: 16, marginBottom: 26 }}>
            {learningPaths.map((p) => {
              const pStyle = priorityBadgeStyle(p.priority);
              return (
                <div key={p.competency} style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 20 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                    <div>
                      <div style={{ fontFamily: FONT_HEAD, fontSize: 18, fontWeight: 600, color: COLORS.ink }}>
                        {p.competency}
                      </div>
                      <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.muted, marginTop: 2 }}>
                        Estimated learning time: {p.estimated_learning_time_hours} hours
                      </div>
                    </div>
                    <span style={{
                      fontSize: 11, fontWeight: 700, padding: "4px 10px", borderRadius: 99,
                      ...pStyle,
                    }}>
                      {p.priority} PRIORITY
                    </span>
                  </div>

                  {/* Modules Summary */}
                  {p.modules_summary && p.modules_summary.length > 0 && (
                    <div style={{ marginBottom: 16 }}>
                      <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, fontWeight: 600, color: COLORS.muted, marginBottom: 6 }}>
                        Recommended Curriculum Modules:
                      </div>
                      <ul style={{ margin: 0, paddingLeft: 18, fontFamily: FONT_BODY, fontSize: 13, color: COLORS.ink }}>
                        {p.modules_summary.map((m) => (
                          <li key={m} style={{ marginBottom: 3 }}>{m}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Associated Resources */}
                  {p.resources && p.resources.length > 0 && (
                    <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 12 }}>
                      {p.resources.map((r) => {
                        const isExpanded = expandedResource === r.id;
                        const isIgot = (r.source || "").toUpperCase().includes("IGOT");
                        return (
                          <div
                            key={r.id}
                            style={{
                              background: COLORS.paper,
                              borderRadius: 8,
                              padding: "12px 14px",
                              border: `1px solid ${COLORS.line}`,
                            }}
                          >
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                                <span style={{
                                  fontSize: 10.5, fontWeight: 700, padding: "2px 6px", borderRadius: 4,
                                  background: isIgot ? `${COLORS.saffron}30` : `${COLORS.teal}25`,
                                  color: isIgot ? "#8D5400" : COLORS.teal,
                                }}>
                                  {r.source}
                                </span>
                                <span style={{ fontFamily: FONT_BODY, fontSize: 13.5, fontWeight: 600, color: COLORS.ink }}>
                                  {r.title}
                                </span>
                                <span style={{ fontSize: 11, color: COLORS.muted }}>({r.id})</span>
                              </div>
                              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                                <span style={{ fontSize: 12, color: COLORS.muted }}>{r.duration_hours}h · {r.level}</span>
                                <span style={{
                                  fontSize: 11, fontWeight: 700, background: `${COLORS.navy}10`, color: COLORS.navy,
                                  padding: "2px 6px", borderRadius: 4,
                                }}>
                                  Match {Math.round(r.recommendation_score)}%
                                </span>
                                <button
                                  onClick={() => setExpandedResource(isExpanded ? null : r.id)}
                                  style={{ background: "transparent", border: "none", cursor: "pointer", padding: 2 }}
                                >
                                  {isExpanded ? <ChevronUp size={14} color={COLORS.muted} /> : <ChevronDown size={14} color={COLORS.muted} />}
                                </button>
                              </div>
                            </div>

                            <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.muted, marginTop: 6 }}>
                              {r.reason}
                            </div>

                            {isExpanded && r.score_breakdown && (
                              <div style={{
                                marginTop: 10, paddingTop: 8, borderTop: `1px dashed ${COLORS.line}`,
                                display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))", gap: 6,
                                fontSize: 11, color: COLORS.muted, fontFamily: FONT_BODY,
                              }}>
                                <div>Gap Match: {r.score_breakdown.gap_match}%</div>
                                <div>Role Relevance: {r.score_breakdown.role_relevance}%</div>
                                <div>Level Match: {r.score_breakdown.skill_level_match}%</div>
                                <div>Duration Pref: {r.score_breakdown.duration_preference}%</div>
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}

                  <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 14 }}>
                    <GhostButton onClick={() => setScreen("upload")} icon={BookOpen} style={{ fontSize: 13 }}>
                      Start Learning This Topic
                    </GhostButton>
                  </div>
                </div>
              );
            })}
          </div>

          <GhostButton icon={FileUp} onClick={() => setScreen("upload")}>
            Continue to AI Quiz Generator
          </GhostButton>
        </>
      )}
    </div>
  );
}
