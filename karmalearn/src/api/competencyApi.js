import { post } from "./apiClient";

export const competencyApi = {
  analyzeCompetencies: (learnerId = "LEARNER-ARUN-001", role = null, currentScores = null) =>
    post("/competencies/analyze", {
      learnerId,
      ...(role ? { role } : {}),
      ...(currentScores ? { currentScores } : {}),
    }),
  updateCompetency: (payload) => post("/competencies/update", payload),
};