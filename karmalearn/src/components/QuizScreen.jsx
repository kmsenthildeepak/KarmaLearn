import React, { useState, useEffect } from "react";
import { CheckCircle2, Circle, Sparkles, BookOpen, ChevronDown, ChevronUp } from "lucide-react";
import { quizApi } from "../api/quizApi";
import {
  COLORS, FONT_HEAD, FONT_BODY, ScreenHeader, PrimaryButton, GhostButton,
  AILoadingLine, ErrorAlert,
} from "./common";

export default function QuizScreen({
  learnerId = "LEARNER-ARUN-001",
  documentData,
  setScreen,
  onFinish,
}) {
  const [loading, setLoading] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState(null);
  const [quizData, setQuizData] = useState(null);
  const [answers, setAnswers] = useState({});
  const [expandedSources, setExpandedSources] = useState({});

  useEffect(() => {
    if (documentData?.document_id) {
      generateQuiz([]);
    } else {
      setQuizData(null);
      setAnswers({});
      setError("No analyzed document is loaded. Please upload and analyze a document first.");
    }
  }, [documentData?.document_id]);

  const generateQuiz = async (prevQuestions = []) => {
    const documentId = documentData?.document_id;
    const topic = documentData?.topics_detected?.[0];
    const competency = documentData?.competency_mappings?.[0]?.competency;

    if (!documentId || !topic || !competency) {
      setQuizData(null);
      setAnswers({});
      setError("Document metadata, detected topic, or mapped competency is missing. Please re-analyze a document first.");
      return;
    }

    setLoading(true);
    setError(null);
    setAnswers({});
    setQuizData(null);
    try {
      const res = await quizApi.generateQuiz({
        learnerId,
        documentId,
        topic,
        competency,
        difficulty: "medium",
        questionCount: 5,
        excludedQuestions: prevQuestions,
      });
      setQuizData(res);
      if (res.quiz_id) {
        localStorage.setItem("karmalearn_quiz_id", res.quiz_id);
      }
    } catch (err) {
      setQuizData(null);
      setError(err.message || "Quiz generation failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleSelectOption = (qId, optionIdx) => {
    setAnswers((prev) => ({
      ...prev,
      [qId]: optionIdx,
    }));
  };

  const toggleSource = (qId) => {
    setExpandedSources((prev) => ({
      ...prev,
      [qId]: !prev[qId],
    }));
  };

  const handleSubmit = async () => {
    const quizId = quizData?.quiz_id;
    if (!quizId) return;

    setEvaluating(true);
    setError(null);
    try {
      const res = await quizApi.evaluateQuiz(quizId, answers, learnerId);
      onFinish(res);
    } catch (err) {
      setError(err.message || "Quiz evaluation failed. Please try again.");
    } finally {
      setEvaluating(false);
    }
  };

  const questions = quizData?.questions || [];
  const answeredCount = Object.keys(answers).length;

  if (loading) {
    return (
      <div>
        <ScreenHeader eyebrow="Step 6 of the loop" title="AI Generated Quiz" />
        <AILoadingLine text="Generating 5 grounded MCQs using FAISS semantic chunk retrieval..." />
      </div>
    );
  }

  const activeTopic = quizData?.topic || documentData?.topics_detected?.[0] || "selected topic";
  const activeComp = quizData?.competency || documentData?.competency_mappings?.[0]?.competency;

  return (
    <div>
      <ScreenHeader
        eyebrow="Step 6 of the loop"
        title="AI Generated Quiz"
        subtitle={`Questions grounded directly in ${activeTopic}${activeComp ? ` (${activeComp})` : ""} using RAG verification.`}
      />

      {error && (
        <ErrorAlert
          message={error}
          onRetry={documentData?.document_id ? () => generateQuiz([]) : undefined}
        />
      )}
      {!quizData && !error && (
        <ErrorAlert message="No quiz questions are available for the selected document." />
      )}
      {!quizData && setScreen && (
        <div style={{ marginTop: 12 }}>
          <GhostButton onClick={() => setScreen("upload")}>Back to Document Upload</GhostButton>
        </div>
      )}
      {evaluating && <AILoadingLine text="Evaluating quiz answers and calculating pedagogical feedback..." />}

      {quizData && questions.length > 0 && (
        <>
          <div style={{
            background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 8,
            padding: "10px 16px", marginBottom: 20, display: "flex", justifyContent: "space-between", alignItems: "center",
          }}>
        <span style={{ fontFamily: FONT_BODY, fontSize: 13, color: COLORS.muted }}>
          Answered {answeredCount} of {questions.length} questions
        </span>
        <span style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.navy, fontWeight: 600 }}>
          Quiz ID: {quizData?.quiz_id}
        </span>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 16, marginBottom: 24 }}>
        {questions.map((item, qi) => {
          const qId = item.question_id || `QUIZ-Q0${qi + 1}`;
          const currentAnswer = answers[qId];
          const isSourceOpen = !!expandedSources[qId];

          return (
            <div key={qId} style={{ background: "#fff", border: `1px solid ${COLORS.line}`, borderRadius: 10, padding: 18 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
                <span style={{ fontFamily: FONT_BODY, fontSize: 12, color: COLORS.muted, fontWeight: 600 }}>
                  Question {qi + 1} of {questions.length}
                </span>
                <span style={{
                  fontSize: 11, background: `${COLORS.saffron}25`, color: COLORS.navyDeep,
                  padding: "2px 8px", borderRadius: 4, fontWeight: 600, textTransform: "capitalize",
                }}>
                  {item.difficulty || "medium"}
                </span>
              </div>

              <div style={{ fontFamily: FONT_BODY, fontSize: 14.5, fontWeight: 600, color: COLORS.ink, marginBottom: 14, lineHeight: 1.4 }}>
                {item.question}
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 12 }}>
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

              {/* Collapsible Source Citation */}
              {(item.source_chunk_ids || item.page_or_slide || item.source_quote) && (
                <div style={{ borderTop: `1px dashed ${COLORS.line}`, paddingTop: 10 }}>
                  <button
                    onClick={() => toggleSource(qId)}
                    style={{
                      background: "transparent", border: "none", cursor: "pointer",
                      display: "flex", alignItems: "center", gap: 6,
                      fontSize: 12, color: COLORS.muted, fontFamily: FONT_BODY, fontWeight: 500, padding: 0,
                    }}
                  >
                    <BookOpen size={13} color={COLORS.navy} />
                    <span>{isSourceOpen ? "Hide Source Citation" : "Show Grounded Source Citation"}</span>
                    {isSourceOpen ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                  </button>

                  {isSourceOpen && (
                    <div style={{
                      background: COLORS.paper, borderRadius: 6, padding: "10px 12px",
                      marginTop: 8, fontSize: 12, color: COLORS.ink, fontFamily: FONT_BODY,
                    }}>
                      <div style={{ fontWeight: 600, color: COLORS.navy, marginBottom: 4 }}>
                        {item.page_or_slide && `Page / Slide: ${item.page_or_slide} · `}
                        {item.source_chunk_ids && `Chunks: ${item.source_chunk_ids.join(", ")}`}
                      </div>
                      {item.source_quote && (
                        <div style={{ fontStyle: "italic", color: COLORS.muted }}>
                          "{item.source_quote}"
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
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
          {evaluating ? "Evaluating..." : `Submit Quiz (${answeredCount}/${questions.length})`}
        </PrimaryButton>
        <GhostButton
          onClick={() => generateQuiz(questions.map((q) => q.question))}
          disabled={evaluating}
        >
          Regenerate Questions
        </GhostButton>
      </div>
        </>
      )}
    </div>
  );
}
