import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

// ENT-3: Use versioned API endpoint
const api = axios.create({ baseURL: `${API_BASE}/api/v1` });

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Redirect to login on 401
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && window.location.pathname !== "/sign-in") {
      localStorage.removeItem("access_token");
      window.location.href = "/sign-in";
    }
    return Promise.reject(err);
  }
);

export const authApi = {
  login: (data) => api.post("/auth/login", data),
  register: (data) => api.post("/auth/register", data),
  getMe: () => api.get("/auth/me"),
  listAccounts: () => api.get("/auth/accounts"),
  getAccount: (id) => api.get(`/auth/accounts/${id}`),
  updateAccount: (id, data) => api.put(`/auth/accounts/${id}`, data),
  changePassword: (id, data) => api.put(`/auth/accounts/${id}/change_password`, data),
  // Legacy settings (backward compat)
  getSettings: () => api.get("/auth/settings"),
  updateSettings: (data) => api.put("/auth/settings", data),
  deleteAccount: (id) => api.delete(`/auth/accounts/${id}`),
  // Multi-provider API key management
  getApiKeys: () => api.get("/auth/api-keys"),
  setApiKey: (provider, apiKey) => api.put(`/auth/api-keys/${provider}`, { api_key: apiKey }),
  removeApiKey: (provider) => api.delete(`/auth/api-keys/${provider}`),
  // Admin Endpoints
  getAdminDashboard: () => api.get("/admin/dashboard"),
  getAdminUsers: () => api.get("/admin/users"),
  updateUserRole: (id, role) => api.patch(`/admin/users/${id}/role`, { role }),
  updateUserStatus: (id, isActive) => api.patch(`/admin/users/${id}/status`, { is_active: isActive }),
  getAuditLogs: () => api.get("/admin/audit-logs"),
  getApiKeyAnalytics: () => api.get("/admin/api-key-analytics"),
};

// ==================== Admin API ====================
export const adminApi = {
  getDashboardStats: () => api.get("/admin/dashboard"),
  getUsageStats: (days = 30) => api.get(`/admin/usage?days=${days}`),
  getUserUsage: (userId, days = 30) => api.get(`/admin/usage/${userId}?days=${days}`),
  listUsers: (page = 1, pageSize = 20, search = "") =>
    api.get(`/admin/users?page=${page}&page_size=${pageSize}&search=${search}`),
  updateUserRole: (userId, role) => api.patch(`/admin/users/${userId}/role`, { role }),
  updateUserStatus: (userId, isActive) => api.patch(`/admin/users/${userId}/status`, { is_active: isActive }),
  getAuditLogs: (params = {}) => api.get("/admin/audit-logs", { params }),
  getAuditSummary: (days = 30) => api.get(`/admin/audit-logs/summary?days=${days}`),
  getApiKeyAnalytics: (days = 30) => api.get(`/admin/api-key-analytics?days=${days}`),
  // AI Model management
  listModels: () => api.get("/admin/models"),
  updateModelStatus: (modelId, isActive) => api.patch(`/admin/models/${modelId}/status`, { is_active: isActive }),
  updateModel: (modelId, data) => api.patch(`/admin/models/${modelId}`, data),
  createModel: (data) => api.post("/admin/models", data),
};

export default api;

