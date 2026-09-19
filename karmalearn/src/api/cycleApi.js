import { get, post } from "./apiClient";

export const cycleApi = {
  runCycle: ({
    learnerId = "LEARNER-ARUN-001",
    assessmentQuestionCount = 10,
    quizQuestionCount = 5,
    demoDocument = "sample_docs/Introduction_to_Data_Visualization.pdf",
    answerStrategy = "mixed",
    quizAnswerStrategy = "perfect",
  } = {}) =>
    post("/learning/cycle", {
      learnerId,
      assessmentQuestionCount,
      quizQuestionCount,
      demoDocument,
      answerStrategy,
      quizAnswerStrategy,
    }),
  getCycle: (cycleId) => get(`/learning/cycle/${cycleId}`),
};