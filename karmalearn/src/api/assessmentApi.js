import { get, post } from "./apiClient";

export const assessmentApi = {
  generateAssessment: (learnerId = "LEARNER-ARUN-001", questionCount = 10) =>
    post("/assessments/generate", { learnerId, questionCount }),
  getAssessment: (assessmentId) => get(`/assessments/${assessmentId}`),
  evaluateAssessment: (assessmentId, answers) =>
    post(`/assessments/${assessmentId}/evaluate`, { answers }),
};