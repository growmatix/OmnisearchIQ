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
  updateProfile: (data) => client.patch("/auth/me", data).then((r) => r.data),
  changePassword: (data) => client.post("/auth/change-password", data).then((r) => r.data),
  progress: (websiteId) => client.get("/progress", { params: { website_id: websiteId } }).then((r) => r.data),
  reports: (websiteId) => client.get("/reports", { params: websiteId ? { website_id: websiteId } : {} }).then((r) => r.data),
  setPrimaryWebsite: (id) => client.post(`/websites/${id}/set-primary`).then((r) => r.data),
  forgotPassword: (email) => client.post("/auth/forgot-password", { email }).then((r) => r.data),
  validateResetToken: (token) => client.get("/auth/reset-password/validate", { params: { token } }).then((r) => r.data),
  resetPassword: (token, password) => client.post("/auth/reset-password", { token, password }).then((r) => r.data),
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
  getAuditScores: (auditId) => client.get(`/audits/${auditId}/scores`).then((r) => r.data),
  listAuditIssues: (auditId, params) => client.get(`/audits/${auditId}/issues`, { params }).then((r) => r.data),
  getIntelligence: (auditId) => client.get(`/audits/${auditId}/intelligence`).then((r) => r.data),
  todaysFocus: (auditId) => client.get(`/audits/${auditId}/todays-focus`).then((r) => r.data),
  reanalyze: (auditId) => client.post(`/audits/${auditId}/reanalyze`).then((r) => r.data),
  // phase 5 — strategy
  getSeoStrategy: (auditId) => client.get(`/audits/${auditId}/seo-strategy`).then((r) => r.data),
  genSeoStrategy: (auditId) => client.post(`/audits/${auditId}/seo-strategy`).then((r) => r.data),
  getContentStrategy: (auditId) => client.get(`/audits/${auditId}/content-strategy`).then((r) => r.data),
  genContentStrategy: (auditId) => client.post(`/audits/${auditId}/content-strategy`).then((r) => r.data),
  setTargetTopic: (websiteId, topic) => client.put(`/websites/${websiteId}/target-topic`, { target_topic: topic }).then((r) => r.data),
  ignoreIssue: (issueId) => client.post(`/issues/${issueId}/ignore`).then((r) => r.data),
  // grouped issues + summaries (authoritative)
  scoreSummary: (auditId) => client.get(`/audits/${auditId}/score-summary`).then((r) => r.data),
  issuesSummary: (auditId) => client.get(`/audits/${auditId}/issues-summary`).then((r) => r.data),
  issueGroups: (auditId, params) => client.get(`/audits/${auditId}/issue-groups`, { params }).then((r) => r.data),
  issueGroup: (groupId) => client.get(`/issue-groups/${groupId}`).then((r) => r.data),
  ignoreIssueGroup: (groupId) => client.post(`/issue-groups/${groupId}/ignore`).then((r) => r.data),
  // ---- OmniSearchIQ V2 (crawler & evidence engine — facts only) ----
  startV2Crawl: (websiteId, pageLimit) => client.post(`/v2/websites/${websiteId}/crawl`, null, { params: pageLimit ? { page_limit: pageLimit } : {} }).then((r) => r.data),
  getV2Audit: (auditId) => client.get(`/v2/audits/${auditId}`).then((r) => r.data),
  v2CrawlDetails: (auditId) => client.get(`/v2/audits/${auditId}/crawl-details`).then((r) => r.data),
  v2Urls: (auditId, view) => client.get(`/v2/audits/${auditId}/urls`, { params: { view } }).then((r) => r.data),
  v2Pages: (auditId) => client.get(`/v2/audits/${auditId}/pages`).then((r) => r.data),
  v2PageKnowledge: (pageId) => client.get(`/v2/pages/${pageId}/knowledge`).then((r) => r.data),
  // V2 intelligence layer (scores, site intelligence, per-page scores)
  v2Scores: (auditId) => client.get(`/v2/audits/${auditId}/scores`).then((r) => r.data),
  v2SiteIntel: (auditId) => client.get(`/v2/audits/${auditId}/site-intelligence`).then((r) => r.data),
  v2PageScores: (auditId) => client.get(`/v2/audits/${auditId}/page-scores`).then((r) => r.data),
  v2WebsiteScore: (websiteId) => client.get(`/v2/websites/${websiteId}/score`).then((r) => r.data),
  startV2Crawl: (websiteId, auditType) => client.post(`/v2/websites/${websiteId}/crawl`, null, { params: auditType ? { audit_type: auditType } : {} }).then((r) => r.data),
  websiteAuditStatus: (websiteId) => client.get(`/v2/websites/${websiteId}/audit-status`).then((r) => r.data),
  // V2 Content Strategy (Step 2A)
  listContentStrategies: () => client.get("/v2/content-strategies").then((r) => r.data),
  createContentStrategy: (data) => client.post("/v2/content-strategies", data).then((r) => r.data),
  getContentStrategy: (id) => client.get(`/v2/content-strategies/${id}`).then((r) => r.data),
  generateContentStrategy: (id, force = false) => client.post(`/v2/content-strategies/${id}/generate?force=${force}`).then((r) => r.data),
  deleteContentStrategy: (id) => client.delete(`/v2/content-strategies/${id}`).then((r) => r.data),
  csWebsites: () => client.get("/v2/content-strategy/websites").then((r) => r.data),
  resolveWebsite: (payload) => client.post("/v2/content-strategy/resolve-website", payload).then((r) => r.data),
  listCompetitorResearch: () => client.get("/v2/competitor-research").then((r) => r.data),
  createCompetitorResearch: (data) => client.post("/v2/competitor-research", data).then((r) => r.data),
  getCompetitorResearch: (id) => client.get(`/v2/competitor-research/${id}`).then((r) => r.data),
  crawlCompetitorResearch: (id, maxPages = 100) => client.post(`/v2/competitor-research/${id}/crawl?max_pages=${maxPages}`).then((r) => r.data),
  competitorResearchStatus: (id) => client.get(`/v2/competitor-research/${id}/status`).then((r) => r.data),
  analyzeCompetitorResearch: (id) => client.post(`/v2/competitor-research/${id}/analyze`).then((r) => r.data),
  exportCompetitorResearchPdf: (id) => client.get(`/v2/competitor-research/${id}/export.pdf`, { responseType: "blob" }).then((r) => r.data),
  deleteCompetitorResearch: (id) => client.delete(`/v2/competitor-research/${id}`).then((r) => r.data),
  // Step 4A — SEO Strategy (Connected Intelligence)
  seoStrategies: () => client.get("/v2/seo-strategies").then((r) => r.data),
  seoStrategySources: (params) => client.get("/v2/seo-strategy/sources", { params }).then((r) => r.data),
  createSeoStrategy: (data) => client.post("/v2/seo-strategies", data).then((r) => r.data),
  seoStrategyOneStep: (data) => client.post("/v2/seo-strategies/one-step", data).then((r) => r.data),
  seoStrategySinglePage: (data) => client.post("/v2/seo-strategies/single-page", data).then((r) => r.data),
  getSeoStrategyV2: (id) => client.get(`/v2/seo-strategies/${id}`).then((r) => r.data),
  seoStrategyStatus: (id) => client.get(`/v2/seo-strategies/${id}/status`).then((r) => r.data),
  generateSeoStrategyV2: (id, force = false) => client.post(`/v2/seo-strategies/${id}/generate?force=${force}`).then((r) => r.data),
  deleteSeoStrategyV2: (id) => client.delete(`/v2/seo-strategies/${id}`).then((r) => r.data),
  exportSeoStrategy: (id, fmt) => client.get(`/v2/seo-strategies/${id}/export.${fmt}`, { responseType: "blob" }).then((r) => r.data),

  // Notification center
  notifications: (filter = "all") => client.get("/notifications", { params: { filter } }).then((r) => r.data),
  notificationsUnread: () => client.get("/notifications/unread-count").then((r) => r.data),
  setNotificationStatus: (id, status) => client.patch(`/notifications/${id}`, { status }).then((r) => r.data),
  markAllNotificationsRead: () => client.post("/notifications/mark-all-read").then((r) => r.data),
};

export default client;
