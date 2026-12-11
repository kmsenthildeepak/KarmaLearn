import React, { useState, useEffect, useRef } from "react";
import { CheckCircle2, Circle, Target, Sparkles, Check, X, RotateCcw } from "lucide-react";
import { assessmentApi } from "../api/assessmentApi";
import {
  COLORS, FONT_HEAD, FONT_BODY, ScreenHeader, PrimaryButton, GhostButton,
  AILoadingLine, ErrorAlert, CompetencyCard,
} from "./common";

export default function AssessmentScreen({ learnerId = "LEARNER-ARUN-001", setScreen, onAssessmentComplete }) {
  const [loading, setLoading] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState(null);
  const [assessmentData, setAssessmentData] = useState(null);
  const [answers, setAnswers] = useState({});
  const [evaluation, setEvaluation] = useState(null);
  const loadedForLearnerRef = useRef(null);

  // Generate assessment on first mount or learner change (guarded against StrictMode double-invoke)
  useEffect(() => {
    if (learnerId && loadedForLearnerRef.current !== learnerId) {
      loadedForLearnerRef.current = learnerId;
      loadAssessment();
    }
  }, [learnerId]);

  const loadAssessment = async () => {
    setLoading(true);
    setError(null);
    setAnswers({});
    setEvaluation(null);
    try {
      const res = await assessmentApi.generateAssessment(learnerId, 10);
      setAssessmentData(res);
      if (res.assessment_id) {
        localStorage.setItem("karmalearn_assessment_id", res.assessment_id);
      }
    } catch (err) {
      loadedForLearnerRef.current = null;
      setError(err.message || "Failed to generate assessment questions from backend.");
    } finally {
      setLoading(false);
    }
  };

  const handleSelectOption = (questionId, optionIndex) => {
    setAnswers((prev) => ({
      ...prev,
      [questionId]: optionIndex,
    }));
  };

  const handleSubmit = async () => {
    const assessmentId = assessmentData?.assessment_id;
    if (!assessmentId) return;

    setEvaluating(true);
    setError(null);
    try {
      const result = await assessmentApi.evaluateAssessment(assessmentId, answers);
      setEvaluation(result);
      if (onAssessmentComplete) {
        await onAssessmentComplete(result);
      }
    } catch (err) {
      setError(err.message || "Failed to evaluate assessment responses.");
    } finally {
      setEvaluating(false);
    }
  };

  if (loading) {
    return (
      <div>
        <ScreenHeader eyebrow="Skill assessment" title="Skill Assessment" />
        <AILoadingLine text="Generating 10-question competency assessment from role blueprint..." />
      </div>
    );
  }

  if (error && !assessmentData) {
    return (
      <div>
        <ScreenHeader eyebrow="Skill assessment" title="Skill Assessment" />
        <ErrorAlert message={error} onRetry={loadAssessment} />
      </div>
    );
  }

  // Submitted / Evaluated State
  if (evaluation) {
    const score = evaluation.total_score ?? evaluation.score ?? evaluation.correct_count ?? 0;
    const maxScore = evaluation.max_score ?? 10;
    const accuracy = evaluation.accuracy_percent ?? Math.round((score / maxScore) * 100);
    const compScores = evaluation.competency_scores || {};
    const questionResults = evaluation.question_results || evaluation.question_breakdown || [];

    return (
      <div>
        <ScreenHeader
          eyebrow="Skill assessment"
          title="Assessment Completed"
          subtitle="Your responses have been deterministically evaluated against official answer keys."
        />

        {error && <ErrorAlert message={error} />}

        <div style={{ display: "flex", gap: 14, marginBottom: 22, flexWrap: "wrap" }}>
          <div style={{ background: COLORS.navy, color: "#fff", borderRadius: 10, padding: 20, flex: "1 1 200px" }}>
            <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: "#B9C0CE" }}>Score</div>
            <div style={{ fontFamily: FONT_HEAD, fontSize: 26, fontWeight: 600 }}>{score} / {maxScore}</div>
          </div>
          <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 20, flex: "1 1 200px" }}>
            <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.muted }}>Accuracy</div>
            <div style={{ fontFamily: FONT_HEAD, fontSize: 26, color: COLORS.ink, fontWeight: 600 }}>{accuracy}%</div>
          </div>
          <div style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 20, flex: "1 1 200px" }}>
            <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.muted }}>Assessment ID</div>
            <div style={{ fontFamily: FONT_BODY, fontSize: 16, color: COLORS.navy, fontWeight: 600, marginTop: 4 }}>
              {evaluation?.assessment_id || assessmentData?.assessment_id}
            </div>
          </div>
        </div>

        {/* Competency Scores */}
        <div style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 12 }}>
          Competency Assessment Scores
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 12, marginBottom: 26 }}>
          {Object.entries(compScores).map(([name, val]) => (
            <CompetencyCard key={name} name={name} value={val} />
          ))}
        </div>

        {/* Question Results Breakdown */}
        <div style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink, marginBottom: 12 }}>
          Question Review & Feedback
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 12, marginBottom: 26 }}>
          {questionResults.map((qr, idx) => (
            <div
              key={qr.question_id || idx}
              style={{
                background: "#fff",
                border: `1px solid ${qr.is_correct ? `${COLORS.teal}40` : `${COLORS.rose}40`}`,
                borderRadius: 8,
                padding: "14px 16px",
                borderLeft: `4px solid ${qr.is_correct ? COLORS.teal : COLORS.rose}`,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <span style={{
                    display: "inline-flex", alignItems: "center", justifyContent: "center",
                    width: 22, height: 22, borderRadius: "50%",
                    background: qr.is_correct ? `${COLORS.teal}20` : `${COLORS.rose}20`,
                    color: qr.is_correct ? COLORS.teal : COLORS.rose,
                  }}>
                    {qr.is_correct ? <Check size={14} /> : <X size={14} />}
                  </span>
                  <span style={{ fontFamily: FONT_BODY, fontSize: 13, fontWeight: 600, color: COLORS.ink }}>
                    {qr.question_id} · {qr.competency} ({qr.subcompetency})
                  </span>
                </div>
                <span style={{
                  fontSize: 11, fontWeight: 700, padding: "2px 8px", borderRadius: 99,
                  color: qr.is_correct ? COLORS.teal : COLORS.rose,
                  background: qr.is_correct ? "#1F7A5C14" : "#B4483A14",
                }}>
                  {qr.is_correct ? "CORRECT (+1)" : "INCORRECT (0)"}
                </span>
              </div>
              <div style={{ fontFamily: FONT_BODY, fontSize: 13.5, fontWeight: 500, color: COLORS.ink, marginTop: 6, marginBottom: 6 }}>
                {qr.question || assessmentData?.questions?.find((q) => q.question_id === qr.question_id)?.question}
              </div>
              {(() => {
                const opts = qr.options && qr.options.length > 0
                  ? qr.options
                  : (assessmentData?.questions?.find((q) => q.question_id === qr.question_id)?.options || []);
                const userIdx = qr.user_answer;
                const corrIdx = qr.correct_option;
                const userText = (userIdx !== null && userIdx !== undefined && opts[userIdx])
                  ? `${String.fromCharCode(65 + userIdx)}. ${opts[userIdx]}`
                  : (userIdx !== null && userIdx !== undefined ? `Option ${String.fromCharCode(65 + userIdx)}` : "Not answered");
                const corrText = (corrIdx !== null && corrIdx !== undefined && opts[corrIdx])
                  ? `${String.fromCharCode(65 + corrIdx)}. ${opts[corrIdx]}`
                  : `Option ${String.fromCharCode(65 + (corrIdx ?? 0))}`;
                return (
                  <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, marginBottom: 6, display: "flex", flexDirection: "column", gap: 3 }}>
                    <div style={{ color: qr.is_correct ? COLORS.teal : COLORS.rose }}>
                      <strong>Your Answer:</strong> {userText}
                    </div>
                    {!qr.is_correct && (
                      <div style={{ color: COLORS.teal }}>
                        <strong>Correct Answer:</strong> {corrText}
                      </div>
                    )}
                  </div>
                );
              })()}
              <div style={{ fontFamily: FONT_BODY, fontSize: 12.5, color: COLORS.muted, marginTop: 4 }}>
                {qr.explanation}
              </div>
            </div>
          ))}
        </div>

        <div style={{ display: "flex", gap: 12 }}>
          <PrimaryButton icon={Target} onClick={() => setScreen("gaps")}>
            View Competency Gap Analysis
          </PrimaryButton>
          <GhostButton icon={RotateCcw} onClick={loadAssessment}>
            Retake Assessment
          </GhostButton>
        </div>
      </div>
    );
  }

  const questions = assessmentData?.questions || [];
  const answeredCount = Object.keys(answers).length;

  return (
    <div>
      <ScreenHeader
        eyebrow="Skill assessment"
        title="Skill Assessment"
        subtitle={`${questions.length} questions dynamically generated from cadre blueprint for ${assessmentData?.role || "Statistical Officer"}.`}
      />

      {error && <ErrorAlert message={error} />}
      {evaluating && <AILoadingLine text="Evaluating responses and calculating competency scores..." />}

      <div style={{
        background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 8,
        padding: "10px 16px", marginBottom: 20, display: "flex", justifyContent: "space-between", alignItems: "center",
      }}>
        <span style={{ fontFamily: FONT_BODY, fontSize: 13, color: COLORS.muted }}>
          Answered {answeredCount} of {questions.length} questions
        </span>
        <span style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.navy, fontWeight: 600 }}>
          Assessment ID: {assessmentData?.assessment_id}
        </span>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 16, marginBottom: 24 }}>
        {questions.map((item, qi) => {
          const qId = item.question_id || `Q-${qi}`;
          const currentAnswer = answers[qId];

          return (
            <div key={qId} style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 18 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                <span style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.muted, fontWeight: 600 }}>
                  Question {qi + 1} of {questions.length}
                </span>
                <div style={{ display: "flex", gap: 6 }}>
                  <span style={{
                    fontSize: 11, background: `${COLORS.navy}10`, color: COLORS.navy,
                    padding: "2px 8px", borderRadius: 4, fontWeight: 600,
                  }}>
                    {item.competency}
                  </span>
                  <span style={{
                    fontSize: 11, background: `${COLORS.saffron}25`, color: COLORS.navyDeep,
                    padding: "2px 8px", borderRadius: 4, fontWeight: 600, textTransform: "capitalize",
                  }}>
                    {item.difficulty}
                  </span>
                </div>
              </div>

              <div style={{ fontFamily: FONT_BODY, fontSize: 14.5, fontWeight: 600, color: COLORS.ink, marginBottom: 14, lineHeight: 1.4 }}>
                {item.question}
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                {item.options.map((opt, oi) => {
                  const selected = currentAnswer === oi;
                  return (
                    <button
                      key={oi}
                      onClick={() => handleSelectOption(qId, oi)}
                      disabled={evaluating}
                      style={{
                        textAlign: "left", padding: "10px 14px", borderRadius: 7,
                        border: `1px solid ${selected ? COLORS.navy : COLORS.line}`,
                        background: selected ? "#101B3410" : "#fff",
                        fontFamily: FONT_BODY, fontSize: 13, color: COLORS.ink, cursor: "pointer",
                        display: "flex", alignItems: "flex-start", gap: 8,
                        transition: "all .15s ease",
                      }}
                    >
                      <span style={{ marginTop: 2 }}>
                        {selected ? <CheckCircle2 size={14} color={COLORS.navy} /> : <Circle size={14} color={COLORS.muted} />}
                      </span>
                      <span>
                        <strong style={{ marginRight: 4 }}>{String.fromCharCode(65 + oi)}.</strong> {opt}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>

      <div style={{ display: "flex", gap: 12 }}>
        <PrimaryButton
          onClick={handleSubmit}
          disabled={evaluating || answeredCount === 0}
          icon={Sparkles}
        >
          {evaluating ? "Evaluating..." : `Submit Assessment (${answeredCount}/${questions.length})`}
        </PrimaryButton>
        <GhostButton onClick={loadAssessment} disabled={evaluating}>
          Regenerate Questions
        </GhostButton>
      </div>
    </div>
  );
}
