import { get } from "./apiClient";

export const healthApi = {
  checkHealth: () => get("/health"),
};