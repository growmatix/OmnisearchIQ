import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Check, X, Sparkles, ArrowRight } from "lucide-react";
import { PRICING, FREE_FEATURES, PRO_FEATURES, COMPARISON } from "../lib/pricing";

const Toggle = ({ annual, setAnnual }) => (
  <div className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-white/5 p-1" data-testid="billing-toggle">
    {[["Monthly", false], ["Annual", true]].map(([label, val]) => (
      <button
        key={label}
        data-testid={`toggle-${label.toLowerCase()}`}
        onClick={() => setAnnual(val)}
        className={`px-5 py-2 rounded-full text-sm font-semibold transition-colors ${
          annual === val ? "bg-[#3D74F5] text-[#04231a]" : "text-white/60 hover:text-white"
        }`}
      >
        {label}
        {label === "Annual" && <span className="ml-1 text-xs opacity-80">save 17%</span>}
      </button>
    ))}
  </div>
);

const Cell = ({ v }) =>
  v === true ? <Check className="h-4 w-4 text-[#7AA2FF] mx-auto" data-testid="cmp-yes" />
    : v === false ? <X className="h-4 w-4 text-white/25 mx-auto" data-testid="cmp-no" />
      : <span className="text-xs text-white/70">{v}</span>;

export default function Pricing() {
  const [annual, setAnnual] = useState(false);
  const navigate = useNavigate();
  const p = PRICING.pro;
  const plan = annual ? p.annual : p.monthly;
  const per = annual ? "year" : "month";

  return (
    <div className="min-h-screen bg-[#061016] text-white" data-testid="pricing-page">
      <div className="max-w-6xl mx-auto px-5 sm:px-8 py-16 sm:py-24">
        {/* Hero */}
        <div className="text-center max-w-2xl mx-auto">
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-display font-bold tracking-tight">
            Search Intelligence That Grows With You
          </h1>
          <p className="mt-5 text-base text-white/60 leading-relaxed">
            Start by discovering your Search Presence for free. Upgrade when you're ready for
            deeper intelligence, continuous auditing and complete SEO, AEO and GEO strategy.
          </p>
          <div className="mt-8 flex justify-center"><Toggle annual={annual} setAnnual={setAnnual} /></div>
        </div>

        {/* Cards */}
        <div className="mt-12 grid md:grid-cols-2 gap-6 max-w-4xl mx-auto items-start">
          {/* Free */}
          <div className="rounded-3xl border border-white/10 bg-white/[0.03] p-8" data-testid="plan-free">
            <div className="text-sm font-semibold text-white/50 uppercase tracking-wide">Free</div>
            <div className="mt-4 flex items-baseline gap-1">
              <span className="text-5xl font-display font-bold">$0</span>
              <span className="text-white/50 text-sm">/ forever</span>
            </div>
            <p className="mt-2 text-sm text-white/55">Understand your website before you upgrade.</p>
            <button onClick={() => navigate("/signup")} data-testid="cta-free"
              className="mt-6 w-full rounded-xl border border-white/15 bg-white/5 px-5 py-3 text-sm font-semibold hover:bg-white/10 transition-colors">
              Start Free
            </button>
            <ul className="mt-7 space-y-3">
              {FREE_FEATURES.map((f) => (
                <li key={f} className="flex items-start gap-2 text-sm text-white/75">
                  <Check className="h-4 w-4 text-[#7AA2FF] shrink-0 mt-0.5" />{f}
                </li>
              ))}
            </ul>
          </div>

          {/* Pro */}
          <div className="relative rounded-3xl border border-[#3D74F5]/40 bg-[#3D74F5]/[0.06] p-8 overflow-hidden" data-testid="plan-pro">
            <div className="absolute top-0 right-0 h-40 w-40 rounded-full blur-3xl" style={{ background: "#3D74F522" }} />
            <div className="relative">
              <div className="inline-flex items-center gap-1.5 rounded-full bg-[#3D74F5]/15 border border-[#3D74F5]/30 px-3 py-1 text-xs font-bold text-[#7AA2FF] tracking-wide">
                <Sparkles className="h-3.5 w-3.5" /> {p.badge}
              </div>
              <div className="mt-4 flex items-center gap-3 flex-wrap">
                <span className="text-white/40 text-2xl line-through font-display" data-testid="pro-regular-price">
                  ${plan.regular_price}
                </span>
                <span className="text-5xl font-display font-bold" data-testid="pro-price">${plan.price}</span>
                <span className="text-white/50 text-sm">/ {per}</span>
                <span className="rounded-md bg-[#3D74F5]/20 px-2 py-0.5 text-xs font-bold text-[#7AA2FF]" data-testid="pro-discount">
                  {plan.discount_percentage}% OFF
                </span>
              </div>
              {annual ? (
                <p className="mt-2 text-sm text-white/60" data-testid="annual-equivalent">
                  ${p.annual.annual_monthly_equivalent}/month billed annually ·{" "}
                  <span className="text-[#7AA2FF] font-semibold">Save {p.annual.annual_vs_monthly_saving_percentage}% vs monthly</span>
                </p>
              ) : (
                <p className="mt-2 text-sm text-white/55">Founding Price — early customers keep this rate.</p>
              )}
              <button onClick={() => navigate("/app/account")} data-testid="cta-pro"
                className="mt-6 w-full rounded-xl bg-[#3D74F5] text-[#04231a] px-5 py-3 text-sm font-bold hover:bg-[#2bd196] transition-colors inline-flex items-center justify-center gap-2">
                Upgrade to Pro <ArrowRight className="h-4 w-4" />
              </button>
              <ul className="mt-7 space-y-3">
                {PRO_FEATURES.map((f) => (
                  <li key={f} className="flex items-start gap-2 text-sm text-white/85">
                    <Check className="h-4 w-4 text-[#7AA2FF] shrink-0 mt-0.5" />{f}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        {/* Comparison */}
        <div className="mt-16 max-w-4xl mx-auto">
          <h2 className="text-lg md:text-lg font-display font-bold text-center mb-6">Compare Free & Pro</h2>
          <div className="rounded-2xl border border-white/10 overflow-x-auto">
            <table className="w-full text-sm min-w-[420px]" data-testid="comparison-table">
              <thead>
                <tr className="border-b border-white/10 bg-white/[0.03]">
                  <th className="text-left font-semibold px-4 py-3 text-white/70">Feature</th>
                  <th className="font-semibold px-4 py-3 text-white/70 text-center">Free</th>
                  <th className="font-semibold px-4 py-3 text-[#7AA2FF] text-center">Pro</th>
                </tr>
              </thead>
              <tbody>
                {COMPARISON.map(([label, f, pr], i) => (
                  <tr key={label} className={i % 2 ? "bg-white/[0.015]" : ""}>
                    <td className="px-4 py-2.5 text-white/75">{label}</td>
                    <td className="px-4 py-2.5 text-center"><Cell v={f} /></td>
                    <td className="px-4 py-2.5 text-center"><Cell v={pr} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-center text-xs text-white/40 mt-4">All prices in USD. Founding Price for early customers.</p>
        </div>
      </div>
    </div>
  );
}
