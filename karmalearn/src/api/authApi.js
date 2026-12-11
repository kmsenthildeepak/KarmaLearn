import { post, get } from "./apiClient";

export const authApi = {
  login: async (username, password) => {
    return await post("/auth/login", { username, password });
  },

  adminLogin: async (username, password) => {
    return await post("/auth/admin/login", { username, password });
  },

  register: async (payload) => {
    return await post("/auth/register", payload);
  },

  logout: async () => {
    try {
      await post("/auth/logout", {});
    } catch (e) {
      console.warn("Logout request failed:", e);
    } finally {
      localStorage.removeItem("karmalearn_token");
      localStorage.removeItem("karmalearn_learner_id");
    }
  },

  getMe: async () => {
    return await get("/auth/me");
  },

  getAdminOverview: async () => {
    return await get("/admin/overview");
  },
};
