import { get, post } from "./apiClient";

export const learnerApi = {
  getLearner: (learnerId) => get(`/learners/${learnerId}`),
  getCompetencies: (learnerId) => get(`/learners/${learnerId}/competencies`),
  createLearner: (learnerData) => post("/learners", learnerData),
  completeOnboarding: (learnerId, data) => post(`/learners/${learnerId}/onboarding`, data),
  getHistory: (learnerId) => get(`/learners/${learnerId}/history`),
};