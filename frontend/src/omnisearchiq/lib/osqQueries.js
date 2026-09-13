import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";

// Resolve the user's primary website + most relevant (analysed) audit, cached.
export function useResolvedAudit() {
  const q = useQuery({
    queryKey: ["osq", "resolved-audit"],
    queryFn: async () => {
      const ws = await api.listWebsites();
      const site = (ws || [])[0] || null;
      if (!site) return { site: null, audit: null };
      const audits = await api.listWebsiteAudits(site.id);
      // Prefer the V2 evidence-engine audit when one exists; fall back to V1 legacy.
      const v2 = (audits || []).find((a) => String(a.audit_engine_version) === "2.0");
      const v1 = (audits || []).find((a) => a.analyzed || a.analysis) || (audits || [])[0] || null;
      const audit = v2 || v1;
      return { site, audit };
    },
  });
  return {
    loading: q.isLoading,
    site: q.data?.site || null,
    audit: q.data?.audit || null,
    refetch: q.refetch,
  };
}

export function useScoreSummary(auditId) {
  return useQuery({
    enabled: !!auditId,
    queryKey: ["osq", "score-summary", auditId],
    queryFn: () => api.scoreSummary(auditId),
  });
}

export function useIssuesSummary(auditId) {
  return useQuery({
    enabled: !!auditId,
    queryKey: ["osq", "issues-summary", auditId],
    queryFn: () => api.issuesSummary(auditId),
  });
}

export function useIssueGroups(auditId, params = {}) {
  return useQuery({
    enabled: !!auditId,
    queryKey: ["osq", "issue-groups", auditId, params],
    queryFn: () => api.issueGroups(auditId, params),
  });
}

export function useIssueGroup(groupId) {
  return useQuery({
    enabled: !!groupId,
    queryKey: ["osq", "issue-group", groupId],
    queryFn: () => api.issueGroup(groupId),
  });
}

export function useAuditPages(auditId) {
  return useQuery({
    enabled: !!auditId,
    queryKey: ["osq", "pages", auditId],
    queryFn: () => api.listAuditPages(auditId),
  });
}

// ---- OmniSearchIQ V2 intelligence hooks (scores / site intel / page scores) ----
export function useV2Scores(auditId, enabled = true) {
  return useQuery({
    enabled: !!auditId && enabled,
    queryKey: ["osq", "v2-scores", auditId],
    queryFn: () => api.v2Scores(auditId),
    retry: false,
  });
}

export function useV2SiteIntel(auditId, enabled = true) {
  return useQuery({
    enabled: !!auditId && enabled,
    queryKey: ["osq", "v2-site-intel", auditId],
    queryFn: () => api.v2SiteIntel(auditId),
    retry: false,
  });
}

export function useV2PageScores(auditId, enabled = true) {
  return useQuery({
    enabled: !!auditId && enabled,
    queryKey: ["osq", "v2-page-scores", auditId],
    queryFn: () => api.v2PageScores(auditId),
    retry: false,
  });
}

// invalidate audit-scoped caches after a mutation (e.g. ignoring an issue)
export function useInvalidateAudit() {
  const qc = useQueryClient();
  return (auditId) => {
    qc.invalidateQueries({ queryKey: ["osq", "score-summary", auditId] });
    qc.invalidateQueries({ queryKey: ["osq", "issues-summary", auditId] });
    qc.invalidateQueries({ queryKey: ["osq", "issue-groups", auditId] });
  };
}
