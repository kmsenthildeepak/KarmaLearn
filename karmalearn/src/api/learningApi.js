import { post } from "./apiClient";

export const learningApi = {
  recommendLearning: (learnerId = "LEARNER-ARUN-001", gaps = {}, completedResourceIds = [], preferredMaxDurationHours = 20) =>
    post("/learning/recommend", {
      learnerId,
      gaps: gaps || {},
      completedResourceIds: completedResourceIds || [],
      preferredMaxDurationHours: preferredMaxDurationHours || 20,
    }),
};