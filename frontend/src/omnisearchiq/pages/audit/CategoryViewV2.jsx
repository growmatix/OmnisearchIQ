import React, { useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { OsqLoader } from "../../components/audit-ui";
import { V2CategoryCard, StatusBanner, V2_CAT, TAB_CATS, TAB_PRIMARY_CATS } from "../../components/v2-ui";
import { useV2Scores } from "../../lib/osqQueries";
import { PriorityCard, PriorityDetail } from "./IssuesViewV2";

const TAB_INTRO = {
  "SEO": "Titles, meta descriptions, headings, indexability and how well each page signals its topic and intent.",
  "Technical SEO": "Crawlability, HTTP status, redirects, canonicals, indexability and URL architecture.",
  "Content": "Depth, uniqueness, structure, topical authority and semantic strength of your content.",
  "AEO": "How clearly your pages give direct answers, definitions and question coverage for answer engines.",
  "GEO & AI": "How clearly your brand, entities, evidence and purpose read to generative AI systems. This reflects your content only — not measured visibility on any external AI platform.",
  "Internal Links": "Orphan pages, broken internal links, anchor quality and how well important pages are connected.",
  "Schema": "Detected structured data, validity, entity alignment and applicable schema opportunities.",
};

const CategoryViewV2 = ({ tab, auditId }) => {
  const { data: sc, isLoading, isError } = useV2Scores(auditId);
  const [open, setOpen] = useState(null);

  if (isLoading) return <OsqLoader />;
  if (isError || !sc) return <p className="osq-muted text-sm">Analysis is not available for this audit yet.</p>;

  const cats = sc.categories || [];
  const wanted = TAB_CATS[tab] || [];
  const cards = wanted
    .map((name) => cats.find((c) => c.category === name))
    .filter(Boolean)
    .sort((a, b) => (b.weight || 0) - (a.weight || 0));

  const primary = cards[0];
  const primaryCats = TAB_PRIMARY_CATS[tab] || [];
  const findings = (sc.priorities || []).filter((p) => primaryCats.includes(p.category));
  const banner = primary && primary.score_status !== "ESTABLISHED" ? primary.score_status : null;

  return (
    <div className="space-y-5" data-testid={`category-view-v2-${tab.toLowerCase().replace(/[^a-z]+/g, "-")}`}>
      <p className="osq-muted text-sm">{TAB_INTRO[tab]}</p>

      {banner && <StatusBanner status={banner} />}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3" data-testid="v2-category-cards">
        {cards.map((c) => (
          <V2CategoryCard key={c.category} cat={c.category} tip={V2_CAT[c.category]?.tip}
            score={c.score} status={c.score_status} coverage={c.analysis_coverage}
            testid={`v2-cat-card-${c.category.toLowerCase().replace(/[^a-z]+/g, "-")}`} />
        ))}
      </div>

      <div>
        <h3 className="text-base font-display font-bold mb-3">Findings in {tab}</h3>
        {findings.length === 0 ? (
          <p className="text-sm osq-muted flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-[#34E3A6]" /> No prioritised findings in this area on the analysed pages.
          </p>
        ) : (
          <div className="grid grid-cols-1 gap-2" data-testid="v2-category-findings">
            {findings.map((p, i) => <PriorityCard key={`${p.title}-${i}`} p={p} onOpen={setOpen} />)}
          </div>
        )}
      </div>

      <PriorityDetail p={open} onClose={() => setOpen(null)} />
    </div>
  );
};

export default CategoryViewV2;
