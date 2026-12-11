import React from "react";
import { TrendingUp, ArrowRight, CheckCircle2, AlertTriangle, BookOpen, Award } from "lucide-react";
import {
  COLORS, FONT_HEAD, FONT_BODY, ScreenHeader, PrimaryButton, GhostButton, Bar1,
} from "./common";

export default function ResultScreen({ quizResult, onUpdateProfile, setScreen }) {
  if (!quizResult) {
    return (
      <div>
        <ScreenHeader
          eyebrow="Step 7 of the loop"
          title="Assessment Result"
          subtitle="Complete a grounded quiz first to view your evaluation and competency update."
        />
        {setScreen && (
          <GhostButton onClick={() => setScreen("upload")}>Go to AI Quiz Generator</GhostButton>
        )}
      </div>
    );
  }

  const score = quizResult.score ?? 0;
  const total = quizResult.total ?? quizResult.total_questions ?? 0;
  const accuracy = quizResult.accuracy ?? quizResult.accuracy_percent ?? (total > 0 ? Math.round((score / total) * 100) : 0);

  const updateInfo = quizResult.competency_update || {};
  const compName = updateInfo.competency || quizResult.competency || "Evaluated Competency";
  const before = updateInfo.previous_score ?? 0;
  const after = updateInfo.new_score ?? before;
  const gain = updateInfo.learning_gain ?? (after - before);

  const feedback = quizResult?.feedback || {};
  const strengths = (feedback.strengths && feedback.strengths.length > 0) ? feedback.strengths : [
    `Demonstrated foundational participation in ${compName} diagnostic evaluation.`,
  ];
  const weaknesses = (feedback.weaknesses && feedback.weaknesses.length > 0) ? feedback.weaknesses : [
    `Revisit identified development topics in ${compName} before retaking the assessment.`,
  ];
  const summary = feedback.summary || (
    accuracy >= 60
      ? `You achieved ${accuracy}% accuracy in ${compName}. Continue with intermediate coursework.`
      : `You scored ${score}/${total} (${accuracy}% accuracy). Foundational concepts need reinforcement before advancing.`
  );
  const nextStep = feedback.suggested_next_step || (
    "Proceed to the next module in your personalized learning path."
  );

  return (
    <div>
      <ScreenHeader
        eyebrow="Step 7 of the loop"
        title="Assessment Result"
        subtitle="AI evaluation of your quiz responses with pedagogical feedback and competency gain calculation."
      />

      {/* Score and Accuracy */}
      <div style={{ display: "flex", gap: 14, marginBottom: 22, flexWrap: "wrap" }}>
        <div style={{ background: COLORS.navy, color: "#fff", borderRadius: 10, padding: 20, flex: "1 1 200px" }}>
          <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: "#B9C0CE" }}>Score</div>
          <div style={{ fontFamily: FONT_HEAD, fontSize: 28, fontWeight: 600 }}>{score} / {total}</div>
        </div>
        <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 20, flex: "1 1 200px" }}>
          <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.muted }}>Accuracy</div>
          <div style={{ fontFamily: FONT_HEAD, fontSize: 28, color: COLORS.ink, fontWeight: 600 }}>{accuracy}%</div>
        </div>
      </div>

      {/* Competency Gain Card */}
      <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 20, marginBottom: 22 }}>
        <div style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 14 }}>
          {compName} Competency Gain
        </div>
        <div style={{ display: "flex", gap: 24, marginBottom: 14, alignItems: "center" }}>
          <div>
            <div style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.muted }}>Before Learning</div>
            <div style={{ fontFamily: FONT_HEAD, fontSize: 22, color: COLORS.ink, fontWeight: 600 }}>{before}%</div>
          </div>
          <ArrowRight size={18} color={COLORS.muted} style={{ marginTop: 10 }} />
          <div>
            <div style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.muted }}>After Assessment</div>
            <div style={{ fontFamily: FONT_HEAD, fontSize: 22, color: COLORS.teal, fontWeight: 600 }}>{after}%</div>
          </div>
          <div style={{ marginLeft: "auto" }}>
            <span style={{
              fontFamily: FONT_BODY, fontSize: 14, fontWeight: 700,
              color: gain >= 0 ? COLORS.teal : COLORS.rose,
              background: gain >= 0 ? `${COLORS.teal}14` : `${COLORS.rose}14`,
              padding: "6px 12px", borderRadius: 99,
            }}>
              {gain >= 0 ? `+${gain}%` : `${gain}%`} Gain
            </span>
          </div>
        </div>
        <Bar1 value={after} color={COLORS.teal} height={9} />
      </div>

      {/* AI Pedagogical Feedback */}
      <div style={{
        background: COLORS.paper, borderRadius: 10, padding: 20, marginBottom: 22,
        borderLeft: `3px solid ${COLORS.saffron}`,
      }}>
        <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, fontWeight: 700, color: COLORS.ink, marginBottom: 8, letterSpacing: 0.5 }}>
          AI PEDAGOGICAL FEEDBACK
        </div>
        <div style={{ fontFamily: FONT_BODY, fontSize: 14, color: COLORS.ink, lineHeight: 1.5, marginBottom: 14 }}>
          {summary}
        </div>

        {strengths.length > 0 && (
          <div style={{ marginBottom: 12 }}>
            <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, fontWeight: 600, color: COLORS.teal, marginBottom: 4 }}>
              Demonstrated Strengths:
            </div>
            <ul style={{ margin: 0, paddingLeft: 18, fontFamily: FONT_BODY, fontSize: 13, color: COLORS.ink }}>
              {strengths.map((s, i) => <li key={i} style={{ marginBottom: 3 }}>{s}</li>)}
            </ul>
          </div>
        )}

        {weaknesses.length > 0 && (
          <div style={{ marginBottom: 12 }}>
            <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, fontWeight: 600, color: COLORS.rose, marginBottom: 4 }}>
              Areas Needing Practice:
            </div>
            <ul style={{ margin: 0, paddingLeft: 18, fontFamily: FONT_BODY, fontSize: 13, color: COLORS.ink }}>
              {weaknesses.map((w, i) => <li key={i} style={{ marginBottom: 3 }}>{w}</li>)}
            </ul>
          </div>
        )}

        {nextStep && (
          <div style={{
            marginTop: 14, paddingTop: 12, borderTop: `1px dashed ${COLORS.line}`,
            display: "flex", alignItems: "flex-start", gap: 8,
          }}>
            <BookOpen size={16} color={COLORS.navy} style={{ marginTop: 2, flexShrink: 0 }} />
            <div style={{ fontFamily: FONT_BODY, fontSize: 13, color: COLORS.navy, fontWeight: 500 }}>
              <strong>Suggested Next Step:</strong> {nextStep}
            </div>
          </div>
        )}
      </div>

      <div style={{ display: "flex", gap: 12 }}>
        <PrimaryButton icon={TrendingUp} onClick={() => onUpdateProfile(after, compName)}>
          Update Competency Profile
        </PrimaryButton>
        <GhostButton onClick={() => setScreen("learning")}>
          Back to Learning Path
        </GhostButton>
      </div>
    </div>
  );
}
