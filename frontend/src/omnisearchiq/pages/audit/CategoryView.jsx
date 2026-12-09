import React, { useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { OsqLoader, ScoreBar, band } from "../../components/audit-ui";
import { IssueGroupTable, IssueGroupDetail, CategoryScorecard } from "../../components/issues-ui";
import { useScoreSummary, useIssueGroups } from "../../lib/osqQueries";

const TAB_INTRO = {
  "SEO": "Titles, meta descriptions, headings, indexability and how well each page signals its topic and intent.",
  "Technical SEO": "Crawlability, HTTP status, redirects, canonicals, indexability and URL architecture.",
  "Content": "Depth, uniqueness, structure, topical authority and semantic strength of your content.",
  "AEO": "How clearly your pages give direct answers, definitions and question coverage for answer engines.",
  "GEO & AI": "How clearly your brand, entities, evidence and purpose read to generative AI systems. This reflects your content only — not measured visibility on any external AI platform.",
  "Internal Links": "Orphan pages, broken internal links, anchor quality and how well important pages are connected.",
  "Schema": "Detected structured data, validity, entity alignment and applicable schema opportunities.",
};

const CategoryView = ({ tab, auditId }) => {
  const { data: sum, isLoading: l1 } = useScoreSummary(auditId);
  const { data: groups, isLoading: l2 } = useIssueGroups(auditId, { tab });
  const [open, setOpen] = useState(null);

  if (l1 || l2) return <OsqLoader />;
  const cards = sum?.category_scorecards || {};
  const tabCards = Object.entries(cards).filter(([, c]) => c.tab === tab);
  const primary = tabCards.slice().sort((a, b) => (b[1].weight || 0) - (a[1].weight || 0))[0];
  const secondary = tabCards.filter((c) => c !== primary);

  return (
    <div className="space-y-5" data-testid={`category-view-${tab.toLowerCase().replace(/[^a-z]+/g, "-")}`}>
      <p className="osq-muted text-sm">{TAB_INTRO[tab]}</p>
      {primary && <CategoryScorecard card={primary[1]} />}

      {secondary.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {secondary.map(([k, c]) => <ScoreBar key={k} label={c.label} value={c.score} />)}
        </div>
      )}

      <div>
        <h3 className="text-base font-display font-bold mb-3">Issues in {tab}</h3>
        <IssueGroupTable groups={groups || []} onOpen={setOpen} showTab={false} />
      </div>

      {primary && primary[1].passed_rules > 0 && (
        <p className="text-xs osq-muted flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-[#7AA2FF]" />
          {primary[1].passed_rules} of {primary[1].eligible_rules} {primary[1].label} checks passed on the analysed pages.
        </p>
      )}

      <IssueGroupDetail groupId={open} auditId={auditId} onClose={() => setOpen(null)} />
    </div>
  );
};

export default CategoryView;
