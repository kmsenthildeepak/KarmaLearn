/**
 * KarmaLearn HTTP API Client
 * Connects directly to the Spring Boot backend on http://localhost:8081/api
 * Frontend MUST NOT communicate directly with Python AI microservice.
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8081/api";

export class ApiError extends Error {
  constructor(message, status = 500, details = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

/**
 * Universal request wrapper for Spring Boot backend
 * @param {string} endpoint - API path relative to /api (e.g. "/learners/LEARNER-ARUN-001")
 * @param {object} options - Fetch options (method, headers, body, etc.)
 */
export async function apiRequest(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint.startsWith("/") ? endpoint : `/${endpoint}`}`;
  const isFormData = options.body instanceof FormData;

  const defaultHeaders = {};
  if (!isFormData) {
    defaultHeaders["Content-Type"] = "application/json";
    defaultHeaders["Accept"] = "application/json";
  }

  const token = localStorage.getItem("karmalearn_token");
  if (token) {
    defaultHeaders["Authorization"] = `Bearer ${token}`;
  }

  const config = {
    ...options,
    headers: {
      ...defaultHeaders,
      ...(options.headers || {}),
    },
  };

  try {
    const response = await fetch(url, config);

    // Handle 204 No Content
    if (response.status === 204) {
      return null;
    }

    let data;
    const contentType = response.headers.get("content-type");
    if (contentType && contentType.includes("application/json")) {
      data = await response.json();
    } else {
      data = await response.text();
    }

    if (!response.ok) {
      if (response.status === 503) {
        throw new ApiError("AI service is currently unavailable. Please try again.", 503, data);
      }
      
      let errorMessage =
        (data && typeof data === "object" && (data.message || data.error)) ||
        `Request failed with status ${response.status}`;

      if (data && typeof data === "object" && data.errors && typeof data.errors === "object") {
        const fieldMsgs = Object.values(data.errors).join(", ");
        if (fieldMsgs) {
          errorMessage = `${errorMessage}: ${fieldMsgs}`;
        }
      }
      
      throw new ApiError(errorMessage, response.status, data);
    }

    return data;
  } catch (err) {
    if (err instanceof ApiError) {
      throw err;
    }
    // Network errors (backend not running or connection refused)
    throw new ApiError(
      `Unable to connect to KarmaLearn backend (${API_BASE_URL}). Please verify the backend service is reachable.`,
      0,
      err.message
    );
  }
}

export const get = (endpoint, headers) => apiRequest(endpoint, { method: "GET", headers });
export const post = (endpoint, body, headers) =>
  apiRequest(endpoint, {
    method: "POST",
    body: body instanceof FormData ? body : JSON.stringify(body),
    headers,
  });