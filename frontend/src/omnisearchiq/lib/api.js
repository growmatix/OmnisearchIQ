import axios from "axios";

// Portable API base — always read from env (never hard-coded).
const API = `${process.env.REACT_APP_BACKEND_URL}/api/osq`;

const TOKEN_KEY = "osq_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t) => localStorage.setItem(TOKEN_KEY, t);
export const clearToken = () => localStorage.removeItem(TOKEN_KEY);

// URL-first flow: preserve the website URL a visitor entered before auth.
const INTENDED_KEY = "osq_intended_url";
export const setIntendedUrl = (u) => sessionStorage.setItem(INTENDED_KEY, u);
export const getIntendedUrl = () => sessionStorage.getItem(INTENDED_KEY);
export const clearIntendedUrl = () => sessionStorage.removeItem(INTENDED_KEY);

const client = axios.create({ baseURL: API });

client.interceptors.request.use((cfg) => {
  const t = getToken();
  if (t) cfg.headers.Authorization = `Bearer ${t}`;
  return cfg;
});

export const api = {
  signup: (data) => client.post("/auth/signup", data).then((r) => r.data),
  login: (data) => client.post("/auth/login", data).then((r) => r.data),
  me: () => client.get("/auth/me").then((r) => r.data),
  listWebsites: () => client.get("/websites").then((r) => r.data),
  createWebsite: (data) => client.post("/websites", data).then((r) => r.data),
  getWebsite: (id) => client.get(`/websites/${id}`).then((r) => r.data),
  updateWebsite: (id, data) => client.put(`/websites/${id}`, data).then((r) => r.data),
  // admin
  adminConfig: () => client.get("/admin/config").then((r) => r.data),
  adminUpdateConfig: (data) => client.put("/admin/config", data).then((r) => r.data),
  adminUsers: () => client.get("/admin/users").then((r) => r.data),
  adminWebsites: () => client.get("/admin/websites").then((r) => r.data),
  // phase 2 — crawler / jobs / audits / pages
  startCrawl: (websiteId) => client.post(`/websites/${websiteId}/crawl`).then((r) => r.data),
  getJob: (jobId) => client.get(`/jobs/${jobId}`).then((r) => r.data),
  listWebsiteJobs: (websiteId) => client.get(`/websites/${websiteId}/jobs`).then((r) => r.data),
  listWebsiteAudits: (websiteId) => client.get(`/websites/${websiteId}/audits`).then((r) => r.data),
  getAudit: (auditId) => client.get(`/audits/${auditId}`).then((r) => r.data),
  listAuditPages: (auditId) => client.get(`/audits/${auditId}/pages`).then((r) => r.data),
  getPage: (pageId) => client.get(`/pages/${pageId}`).then((r) => r.data),
};

export default client;
