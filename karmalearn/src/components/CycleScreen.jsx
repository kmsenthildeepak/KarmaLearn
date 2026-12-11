import React, { useState } from "react";
import {
  Sparkles, CheckCircle2, Clock, ArrowRight, Check, TrendingUp, RefreshCw, Layers,
} from "lucide-react";
import { cycleApi } from "../api/cycleApi";
import {
  COLORS, FONT_HEAD, FONT_BODY, ScreenHeader, PrimaryButton, GhostButton,
  AILoadingLine, ErrorAlert, Bar1,
} from "./common";

export default function CycleScreen({
  learnerId = "LEARNER-ARUN-001",
  onCycleComplete,
}) {
  const [running, setRunning] = useState(false);
  const [error, setError] = useState(null);
  const [cycleData, setCycleData] = useState(null);

  const runFullCycle = async () => {
    setRunning(true);
    setError(null);
    setCycleData(null);
    try {
      const res = await cycleApi.runCycle({
        learnerId,
        assessmentQuestionCount: 10,
        quizQuestionCount: 5,
        demoDocument: "sample_docs/Introduction_to_Data_Visualization.pdf",
        answerStrategy: "mixed",
        quizAnswerStrategy: "perfect",
      });
      setCycleData(res);
      if (onCycleComplete) {
        onCycleComplete(res);
      }
    } catch (err) {
      setError(err.message || "Failed to execute complete AI continuous learning cycle.");
    } finally {
      setRunning(false);
    }
  };

  const stages = cycleData?.stage_records || [];
  const timings = cycleData?.timings || {};
  const totalDuration = timings.total_duration_ms ?? cycleData?.orchestration_metadata?.total_duration_ms ?? 0;
  const aiHttpDuration = timings.ai_service_http_ms ?? null;
  const passedStages = stages.filter((s) => s.status === "completed").length;

  // Extract loop transformations dynamically from cycle data
  const updateInfo = cycleData?.competency_update || {};
  const compName = updateInfo.competency || cycleData?.quiz_result?.competency || "Evaluated Competency";
  const beforeScore = updateInfo.previous_score ?? null;
  const afterScore = updateInfo.new_score ?? null;
  const gain = updateInfo.learning_gain ?? (beforeScore !== null && afterScore !== null ? afterScore - beforeScore : 0);

  const initialGaps = cycleData?.initial_competency_analysis?.gaps || [];
  const finalGaps = cycleData?.final_competency_analysis?.gaps || [];

  const initialCompGap = initialGaps.find((g) => g.competency === compName);
  const finalCompGap = finalGaps.find((g) => g.competency === compName);

  const beforeGap = initialCompGap ? Math.round(initialCompGap.gap) : null;
  const afterGap = finalCompGap ? Math.round(finalCompGap.gap) : null;
  const beforePriority = initialCompGap?.priority || "LOW";
  const afterPriority = finalCompGap?.priority || "LOW";
  const isSurplusOnly = (beforeGap !== null && beforeGap <= 0) && (afterGap !== null && afterGap <= 0);

  // Reprioritized top competency in updated path
  const newTopGap = finalGaps.filter((g) => g.competency !== compName && g.gap > 0)[0];
  const nextPromoted = newTopGap?.competency || null;

  return (
    <div>
      <ScreenHeader
        eyebrow="Continuous Learning Loop"
        title="Complete AI Learning Cycle"
        subtitle="Execute the end-to-end 12-stage autonomous continuous learning cycle across Python AI and Spring Boot."
      />

      {/* Visual Pipeline Loop Flow Diagram */}
      <div style={{
        background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10,
        padding: "16px 20px", marginBottom: 22,
      }}>
        <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, fontWeight: 600, color: COLORS.muted, marginBottom: 10 }}>
          Autonomous Continuous Learning Architecture:
        </div>
        <div style={{
          display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8,
          fontFamily: FONT_BODY, fontSize: 12, fontWeight: 700, color: COLORS.navy,
        }}>
          <span>1. ASSESS</span>
          <ArrowRight size={14} color={COLORS.muted} />
          <span>2. IDENTIFY GAP</span>
          <ArrowRight size={14} color={COLORS.muted} />
          <span>3. RECOMMEND</span>
          <ArrowRight size={14} color={COLORS.muted} />
          <span>4. RAG QUIZ</span>
          <ArrowRight size={14} color={COLORS.muted} />
          <span>5. UPDATE PROFILE</span>
          <ArrowRight size={14} color={COLORS.muted} />
          <span style={{ color: COLORS.teal }}>6. RE-RECOMMEND</span>
        </div>
      </div>

      {error && <ErrorAlert message={error} onRetry={runFullCycle} />}
      {running && (
        <AILoadingLine text="Executing 12-stage autonomous continuous learning cycle across Python AI and Spring Boot..." />
      )}

      {/* CTA Button */}
      {!running && (
        <div style={{ marginBottom: 24 }}>
          <PrimaryButton
            icon={Sparkles}
            onClick={runFullCycle}
            style={{
              background: COLORS.saffron, color: COLORS.navyDeep, fontSize: 15, padding: "13px 26px",
            }}
          >
            {cycleData ? "Re-run Complete AI Learning Cycle" : "Run Complete AI Learning Cycle"}
          </PrimaryButton>
        </div>
      )}

      {/* Results Display */}
      {cycleData && !running && (
        <>
          {/* Summary Banner */}
          <div style={{
            background: COLORS.paper, borderRadius: 10, padding: 18, marginBottom: 22,
            borderLeft: `4px solid ${cycleData.cycle_status === "completed" ? COLORS.teal : COLORS.rose}`,
          }}>
            <div style={{
              fontFamily: FONT_BODY, fontSize: 12, fontWeight: 700,
              color: cycleData.cycle_status === "completed" ? COLORS.teal : COLORS.rose,
              marginBottom: 4, letterSpacing: 0.5,
            }}>
              CYCLE {(cycleData.cycle_status || "UNKNOWN").toUpperCase()} · ID: {cycleData.cycle_id}
            </div>
            <div style={{ fontFamily: FONT_BODY, fontSize: 14, color: COLORS.ink, lineHeight: 1.5 }}>
              {cycleData.cycle_summary}
            </div>
          </div>

          {/* Loop Transformation KPI Cards */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 14, marginBottom: 24 }}>
            <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 16 }}>
              <div style={{ fontSize: 12, color: COLORS.muted, marginBottom: 4 }}>Target Competency ({compName})</div>
              <div style={{ fontFamily: FONT_HEAD, fontSize: 20, color: COLORS.ink, fontWeight: 600 }}>
                {beforeScore !== null ? `${beforeScore}%` : "—"} → {afterScore !== null ? `${afterScore}%` : "—"}
              </div>
              <div style={{ fontSize: 12, fontWeight: 700, color: gain >= 0 ? COLORS.teal : COLORS.rose, marginTop: 4 }}>
                {gain >= 0 ? `+${gain}%` : `${gain}%`} points change
              </div>
            </div>

            <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 16 }}>
              <div style={{ fontSize: 12, color: COLORS.muted, marginBottom: 4 }}>
                {isSurplusOnly ? "Gap / Baseline Status" : "Gap Reduction"}
              </div>
              <div style={{ fontFamily: FONT_HEAD, fontSize: 20, color: COLORS.ink, fontWeight: 600 }}>
                {beforeGap !== null ? `${beforeGap}%` : "—"} → {afterGap !== null ? `${afterGap}%` : "—"}
              </div>
              <div style={{ fontSize: 12, fontWeight: 700, color: COLORS.teal, marginTop: 4 }}>
                {isSurplusOnly ? "Exceeds / Meets Baseline" : `${beforePriority} → ${afterPriority} Priority`}
              </div>
            </div>

            <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 16 }}>
              <div style={{ fontSize: 12, color: COLORS.muted, marginBottom: 4 }}>Next Promoted Priority</div>
              <div style={{ fontFamily: FONT_HEAD, fontSize: 20, color: COLORS.navy, fontWeight: 600 }}>
                {nextPromoted || "All Targets Met"}
              </div>
              <div style={{ fontSize: 12, fontWeight: 700, color: nextPromoted ? COLORS.saffron : COLORS.teal, marginTop: 4 }}>
                {nextPromoted ? "Next Remediation Target" : "Optional Enrichment Track"}
              </div>
            </div>

            <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 16 }}>
              <div style={{ fontSize: 12, color: COLORS.muted, marginBottom: 4 }}>Telemetry Duration</div>
              <div style={{ fontFamily: FONT_HEAD, fontSize: 20, color: COLORS.ink, fontWeight: 600 }}>
                {Math.round(totalDuration * 100) / 100} ms
              </div>
              <div style={{ fontSize: 12, color: passedStages === stages.length ? COLORS.teal : COLORS.rose, fontWeight: 600, marginTop: 4 }}>
                {passedStages} of {stages.length} stages completed
                {aiHttpDuration !== null ? ` · AI HTTP: ${Math.round(aiHttpDuration)} ms` : ""}
              </div>
            </div>
          </div>

          {/* 12-Stage Pipeline Breakdown */}
          <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 20, marginBottom: 24 }}>
            <div style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 14 }}>
              12-Stage Execution Records & Timings
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {stages.map((s, idx) => (
                <div
                  key={s.stage || idx}
                  style={{
                    display: "flex", alignItems: "center", justifyContent: "space-between",
                    padding: "8px 12px", borderRadius: 6, background: COLORS.paper,
                    fontSize: 13, fontFamily: FONT_BODY,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    <span style={{
                      width: 20, height: 20, borderRadius: "50%", background: `${COLORS.teal}20`,
                      color: COLORS.teal, display: "flex", alignItems: "center", justifyContent: "center",
                    }}>
                      <Check size={12} />
                    </span>
                    <span style={{ fontWeight: 600, color: COLORS.ink }}>
                      {idx + 1}. {s.stage_name || s.stage}
                    </span>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    {s.execution_type && (
                      <span style={{ fontSize: 10, color: COLORS.muted, background: "#fff", padding: "2px 6px", borderRadius: 4, border: `1px solid ${COLORS.line}` }}>
                        {s.execution_type}
                      </span>
                    )}
                    <span style={{ fontSize: 11, color: COLORS.muted }}>{s.duration_ms ?? 0} ms</span>
                    <span style={{
                      fontSize: 10.5, fontWeight: 700, padding: "2px 6px", borderRadius: 4,
                      background: s.status === "completed" ? `${COLORS.teal}15` : `${COLORS.rose}15`,
                      color: s.status === "completed" ? COLORS.teal : COLORS.rose,
                      textTransform: "uppercase",
                    }}>
                      {s.status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
