import axios from "axios";
import type {
  User,
  RepoListItem,
  RepoDetail,
  ChatMessage,
  Report,
} from "../types";

const API_BASE_URL =
  (import.meta as any).env?.VITE_API_BASE_URL || "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401) {
      localStorage.removeItem("access_token");
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  githubLoginUrl: () => `${API_BASE_URL}/api/auth/github/login`,
  me: () => apiClient.get<User>("/api/auth/me").then((r) => r.data),
};

export const repoApi = {
  list: () => apiClient.get<RepoListItem[]>("/api/repos").then((r) => r.data),
  get: (id: string) =>
    apiClient.get<RepoDetail>(`/api/repos/${id}`).then((r) => r.data),
  import: (github_url: string) =>
    apiClient
      .post<RepoDetail>("/api/repos", { github_url })
      .then((r) => r.data),
  remove: (id: string) => apiClient.delete(`/api/repos/${id}`),
  reprocess: (id: string) =>
    apiClient
      .post<RepoDetail>(`/api/repos/${id}/reprocess`)
      .then((r) => r.data),
};

export const chatApi = {
  history: (repoId: string) =>
    apiClient
      .get<ChatMessage[]>(`/api/repos/${repoId}/chat`)
      .then((r) => r.data),
  ask: (repoId: string, message: string) =>
    apiClient
      .post<{ message: ChatMessage }>(`/api/repos/${repoId}/chat`, { message })
      .then((r) => r.data.message),
};

export const docsApi = {
  list: (repoId: string) =>
    apiClient.get<Report[]>(`/api/repos/${repoId}/docs`).then((r) => r.data),
  generateReadme: (repoId: string) =>
    apiClient
      .post<Report>(`/api/repos/${repoId}/docs/readme`)
      .then((r) => r.data),
  generateDocs: (repoId: string) =>
    apiClient
      .post<Report>(`/api/repos/${repoId}/docs/documentation`)
      .then((r) => r.data),
};
