// Canonical customer-facing pricing config (USD). Single source of truth for all
// pricing/upgrade/billing surfaces. Display-only — does not touch billing architecture.
export const PRICING = {
  currency: "USD",
  symbol: "$",
  free: {
    key: "free",
    name: "Free",
    price: 0,
    website_limit: 1,
  },
  pro: {
    key: "pro",
    name: "Pro",
    badge: "FOUNDING PRICE",
    website_limit: 3,
    monthly: {
      regular_price: 35,
      price: 30,
      discount_percentage: 14, // 35 -> 30 = 14.28% -> shown as 14% OFF
    },
    annual: {
      regular_price: 350,
      price: 300,
      discount_percentage: 14, // 350 -> 300 = 14.28% -> 14% OFF
      annual_monthly_equivalent: 25, // 300 / 12
      annual_vs_monthly_saving_percentage: 17, // (360-300)/360 = 16.67% -> 17%
    },
  },
};

export const FREE_FEATURES = [
  "1 website",
  "1 initial Search Intelligence audit",
  "Search Presence Score",
  "All major SEO, AEO & GEO scores",
  "Top issues and priorities",
  "Selected recommendations",
  "Strategy previews",
  "Basic report access",
];

export const PRO_FEATURES = [
  "Up to 3 websites",
  "Full SEO, AEO & GEO Intelligence",
  "Weekly automatic audits",
  "1 extra manual audit per website/week",
  "Full recommendations & advanced opportunities",
  "SEO, Content & Competitor Strategies",
  "Full Progress tracking",
  "PDF, CSV & XLSX exports",
];

// Free vs Pro comparison. free/pro values: true = included, string = detail.
export const COMPARISON = [
  ["Price", "$0", "$30/mo"],
  ["Websites", "1", "3"],
  ["Initial Website Audit", true, true],
  ["Search Presence Score", true, true],
  ["SEO Audit", true, true],
  ["Technical SEO", "Key issues", "Full"],
  ["Content Intelligence", "Preview", "Full"],
  ["AEO", "Preview", "Full"],
  ["GEO", "Preview", "Full"],
  ["AI Readiness", "Preview", "Full"],
  ["Topical Authority", "Score", "Full"],
  ["Entity Intelligence", "Score", "Full"],
  ["Internal Linking", "Preview", "Full"],
  ["Advanced Opportunities", "Count only", true],
  ["Affected URLs", "Sample", "All"],
  ["Weekly Automatic Audit", false, true],
  ["Manual Re-audit", false, true],
  ["SEO Strategy", "Preview", true],
  ["Content Strategy", "Preview", true],
  ["Competitor Research", "Preview", true],
  ["Single Page Strategy", "Preview", true],
  ["Progress History", false, true],
  ["Reports", "View", true],
  ["PDF export", false, true],
  ["CSV export", false, true],
  ["XLSX export", false, true],
];
