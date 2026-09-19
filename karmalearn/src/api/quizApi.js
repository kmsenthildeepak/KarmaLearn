import { get, post } from "./apiClient";

export const quizApi = {
  generateQuiz: ({
    learnerId = "LEARNER-ARUN-001",
    documentId,
    topic,
    competency,
    difficulty = "medium",
    questionCount = 5,
    excludedQuestions = [],
  }) =>
    post("/quizzes/generate", {
      learnerId,
      documentId,
      topic,
      competency,
      difficulty,
      questionCount,
      excludedQuestions,
    }),
  evaluateQuiz: (quizId, answers, learnerId = "LEARNER-ARUN-001") =>
    post(`/quizzes/${quizId}/evaluate`, { answers, learnerId }),
  getQuiz: (quizId) => get(`/quizzes/${quizId}`),
};