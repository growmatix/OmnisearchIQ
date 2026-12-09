import React, { useState } from "react";
import { ArrowUpRight, X, Target, Route } from "lucide-react";
import { CASE_STUDIES } from "../../mock/mock";
import { Reveal } from "../../lib/helpers";

const CaseStudies = () => {
  const [active, setActive] = useState(null);

  return (
    <section id="case-studies" className="relative section-pad overflow-hidden scroll-mt-24">
      <div className="glow-blob" style={{ background: "#8256F5", width: 380, height: 380, top: 60, left: -120, opacity: 0.12 }} />
      <div className="container-x relative z-10">
        <Reveal className="max-w-2xl">
          <span className="chip">Case studies</span>
          <h2 className="mt-5 text-3xl md:text-5xl font-bold">
            Real brands, <span className="gradient-text">real growth</span>
          </h2>
          <p className="mt-4 text-slate-400 text-lg">
            A snapshot of the measurable outcomes our AI-first strategies deliver.
          </p>
        </Reveal>

        <div className="mt-12 grid sm:grid-cols-2 gap-6">
          {CASE_STUDIES.map((cs, i) => (
            <Reveal key={cs.id} delay={i * 70}>
              <button
                onClick={() => setActive(cs)}
                className="group glass glass-hover rounded-3xl overflow-hidden text-left w-full h-full"
              >
                <div className="relative h-52 overflow-hidden">
                  <img src={cs.image} alt={cs.client}
                    className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-110" loading="lazy" />
                  <div className="absolute inset-0 bg-gradient-to-t from-[#0D1A33] via-[#0D1A33]/40 to-transparent" />
                  <div className="absolute bottom-4 left-5 right-5 flex items-end justify-between">
                    <div>
                      <p className="text-xs uppercase tracking-widest text-[#00D5F4]">{cs.industry}</p>
                      <p className="text-xl font-display font-bold text-white">{cs.client}</p>
                    </div>
                    <ArrowUpRight className="h-5 w-5 text-white/70 group-hover:text-[#00D5F4] group-hover:-translate-y-0.5 group-hover:translate-x-0.5 transition-all" />
                  </div>
                </div>
                <div className="p-6">
                  <p className="text-sm font-display font-semibold gradient-text mb-2">{cs.tagline}</p>
                  <h3 className="font-semibold text-lg leading-snug group-hover:text-[#00D5F4] transition-colors">{cs.headline}</h3>
                  <div className="mt-5 grid grid-cols-3 gap-3">
                    {cs.metrics.map((m) => (
                      <div key={m.label} className="rounded-xl bg-white/[0.04] border border-white/8 p-3 text-center">
                        <p className="text-lg font-display font-bold gradient-text">{m.value}</p>
                        <p className="text-[10px] text-slate-400 leading-tight mt-0.5">{m.label}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </button>
            </Reveal>
          ))}
        </div>
      </div>

      {/* Detail modal */}
      {active && (
        <div className="fixed inset-0 z-[70] flex items-center justify-center p-4" role="dialog" aria-modal="true">
          <div className="absolute inset-0 bg-black/70 backdrop-blur-sm" onClick={() => setActive(null)} />
          <div className="relative z-10 w-full max-w-2xl glass rounded-3xl overflow-hidden max-h-[90vh] overflow-y-auto animate-in fade-in zoom-in-95">
            <div className="relative h-52">
              <img src={active.image} alt={active.client} className="w-full h-full object-cover" />
              <div className="absolute inset-0 bg-gradient-to-t from-[#0D1A33] to-transparent" />
              <button onClick={() => setActive(null)}
                className="absolute top-4 right-4 flex h-9 w-9 items-center justify-center rounded-full bg-black/50 text-white hover:bg-black/70 transition-colors" aria-label="Close">
                <X className="h-5 w-5" />
              </button>
              <div className="absolute bottom-4 left-6">
                <p className="text-xs uppercase tracking-widest text-[#00D5F4]">{active.industry}</p>
                <p className="text-2xl font-display font-bold text-white">{active.client}</p>
              </div>
            </div>
            <div className="p-6 md:p-8">
              <p className="text-lg font-display font-semibold gradient-text">{active.tagline}</p>
              {active.website && (
                <p className="text-xs text-slate-500 mt-0.5">{active.website}</p>
              )}
              <div className="flex flex-wrap gap-2 mt-4 mb-5">
                {active.tags.map((t) => (
                  <span key={t} className="text-xs px-3 py-1 rounded-full border border-white/12 text-slate-300">{t}</span>
                ))}
              </div>
              <h3 className="text-xl font-semibold">{active.headline}</h3>
              <div className="mt-5 space-y-4">
                <div>
                  <p className="flex items-center gap-2 text-sm font-semibold text-white mb-1"><Target className="h-4 w-4 text-[#00D5F4]" /> The challenge</p>
                  <p className="text-slate-400 text-sm leading-relaxed">{active.challenge}</p>
                </div>
                <div>
                  <p className="flex items-center gap-2 text-sm font-semibold text-white mb-1"><Route className="h-4 w-4 text-[#00D5F4]" /> Our approach</p>
                  <p className="text-slate-400 text-sm leading-relaxed">{active.approach}</p>
                </div>
              </div>
              <div className="mt-6 grid grid-cols-3 gap-3">
                {active.metrics.map((m) => (
                  <div key={m.label} className="rounded-xl bg-white/[0.04] border border-white/8 p-4 text-center">
                    <p className="text-2xl font-display font-bold gradient-text">{m.value}</p>
                    <p className="text-[11px] text-slate-400 mt-1">{m.label}</p>
                  </div>
                ))}
              </div>
              <button onClick={() => { setActive(null); document.getElementById("contact")?.scrollIntoView({ behavior: "smooth" }); }}
                className="btn-primary mt-7 w-full sm:w-auto justify-center text-sm">
                Get results like these <ArrowUpRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
};

export default CaseStudies;
