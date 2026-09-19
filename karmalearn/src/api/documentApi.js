import { post } from "./apiClient";

export const documentApi = {
  analyzeDocument: (file, learnerId = "LEARNER-ARUN-001") => {
    const formData = new FormData();
    formData.append("file", file);
    if (learnerId) {
      formData.append("learnerId", learnerId);
    }
    return post("/documents/analyze", formData);
  },
};