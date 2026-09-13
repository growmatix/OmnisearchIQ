import React, { useState } from "react";
import AuditPage from "./AuditPage";
import { SubNav, FutureState, Tip } from "../components/ui";
import { PageHeader } from "../components/EmptyState";

const TABS = ["Overview", "SEO", "Technical SEO", "AEO", "GEO & AI", "Content", "Internal Links", "Schema", "Pages"];

const DESCRIPTIONS = {
  "SEO": { title: "On-page & SEO findings", desc: "Titles, meta descriptions, headings, indexability, canonical signals and content-intent alignment — surfaced in plain language after analysis." },
  "Technical SEO": { title: "Technical health", desc: "Crawlability, HTTP errors, redirects, canonical issues, robots, sitemaps, hreflang, URL architecture and crawl depth." },
  "AEO": { title: "Answer Engine Optimization", desc: "See how clearly your pages answer important questions and whether content is structured for answer-driven search experiences (direct answers, definitions, lists, steps, tables, comparisons)." },
  "GEO & AI": { title: "GEO & AI Readiness", desc: "Understand how clearly your brand, entities, facts and content relationships can be interpreted by generative and AI-driven search systems. We never claim actual ChatGPT/Gemini/Perplexity visibility." },
  "Content": { title: "Current content health", desc: "Thin or weak pages, duplication, content depth, intent alignment, structure and completeness. (Separate from the Content Strategy workflow.)" },
  "Internal Links": { title: "Internal linking", desc: "Orphan pages, weakly-linked important pages, broken and redirecting internal links, anchor issues and contextual linking opportunities." },
  "Schema": { title: "Structured data", desc: "Detected schema, errors, conflicts, missing opportunities and visible-content mismatches." },
};

const WebsiteAudit = () => {
  const [tab, setTab] = useState("Overview");
  return (
    <div>
      <PageHeader title={<span className="flex items-center">Website Audit <Tip text="Crawl your site and find SEO, technical, content, AEO and GEO issues. Scores and issues arrive with the analysis engine." /></span>}
        subtitle="Analyze → Understand → Prioritize → Fix" />
      <SubNav tabs={TABS} active={tab} onChange={setTab} />
      {(tab === "Overview" || tab === "Pages") && <AuditPage />}
      {DESCRIPTIONS[tab] && <FutureState title={DESCRIPTIONS[tab].title} description={DESCRIPTIONS[tab].desc} />}
    </div>
  );
};

export default WebsiteAudit;
