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
      const audit = (audits || []).find((a) => a.analyzed || a.analysis) || (audits || [])[0] || null;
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

// invalidate audit-scoped caches after a mutation (e.g. ignoring an issue)
export function useInvalidateAudit() {
  const qc = useQueryClient();
  return (auditId) => {
    qc.invalidateQueries({ queryKey: ["osq", "score-summary", auditId] });
    qc.invalidateQueries({ queryKey: ["osq", "issues-summary", auditId] });
    qc.invalidateQueries({ queryKey: ["osq", "issue-groups", auditId] });
  };
}
