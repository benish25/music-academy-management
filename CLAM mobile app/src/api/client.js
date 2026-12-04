import axios from "axios";
import { clearPersistedSession } from "../utils/mobile";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  "https://music-academy-management-y6qh.vercel.app/api/v1";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 25000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("ma_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      const path = window.location.pathname;
      if (path !== "/login") {
        await clearPersistedSession();
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export function getErrorMessage(err, fallback = "Something went wrong") {
  const detail = err?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join(", ");
  }
  return err?.message || fallback;
}

export function resolveUploadUrl(url) {
  if (!url) return null;
  if (url.startsWith("http://") || url.startsWith("https://")) return url;
  const origin = API_BASE_URL.replace(/\/api\/v1\/?$/, "");
  if (origin.startsWith("http")) {
    return `${origin}${url}`;
  }
  return url;
}

export default api;
