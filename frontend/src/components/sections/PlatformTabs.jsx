import React, { useState } from "react";
import { Check, ArrowRight } from "lucide-react";
import { PLATFORM_TABS } from "../../mock/mock";
import { Reveal, Icon } from "../../lib/helpers";

const TAB_ICON = {
  capture: "Magnet",
  nurture: "HeartHandshake",
  close: "Handshake",
  evangelize: "Megaphone",
  reactivate: "RefreshCw",
};

const PlatformTabs = () => {
  const [active, setActive] = useState(PLATFORM_TABS[0].id);
  const current = PLATFORM_TABS.find((t) => t.id === active);

  return (
    <section id="platform" className="relative section-pad overflow-hidden">
      <div className="glow-blob" style={{ background: "#22D3EE", width: 360, height: 360, top: 80, left: "40%", opacity: 0.12 }} />
      <div className="container-x relative z-10">
        <Reveal className="text-center max-w-2xl mx-auto">
          <span className="chip">All-in-one platform</span>
          <h2 className="mt-5 text-3xl md:text-5xl font-bold">
            One AI platform for <span className="gradient-text">business growth</span>
          </h2>
          <p className="mt-4 text-slate-400 text-lg">
            Every tool you need to capture, nurture and close — unified and supercharged with AI.
          </p>
        </Reveal>

        {/* Tabs */}
        <Reveal delay={100}>
          <div className="mt-10 flex flex-wrap justify-center gap-2">
            {PLATFORM_TABS.map((t) => (
              <button
                key={t.id}
                onClick={() => setActive(t.id)}
                className={`flex items-center gap-2 rounded-full px-5 py-2.5 text-sm font-semibold transition-all ${
                  active === t.id
                    ? "bg-gradient-to-r from-[#34E3A6] to-[#22D3EE] text-[#04120C]"
                    : "text-slate-300 border border-white/12 hover:border-[#34E3A6]/40 hover:text-white"
                }`}
              >
                <Icon name={TAB_ICON[t.id]} className="h-4 w-4" />
                {t.label}
              </button>
            ))}
          </div>
        </Reveal>

        {/* Panel */}
        <Reveal delay={140}>
          <div className="mt-10 glass rounded-3xl p-8 md:p-12 grid lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-5">
              <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-[#34E3A6]/20 to-[#22D3EE]/10 border border-[#34E3A6]/25 mb-5">
                <Icon name={TAB_ICON[current.id]} className="h-7 w-7 text-[#34E3A6]" />
              </span>
              <h3 className="text-2xl md:text-3xl font-bold">{current.title}</h3>
              <p className="mt-4 text-slate-400 leading-relaxed">{current.desc}</p>
              <button className="btn-primary mt-7 text-sm">
                Start free · 14 days <ArrowRight className="h-4 w-4" />
              </button>
            </div>
            <div className="lg:col-span-7">
              <div className="grid sm:grid-cols-2 gap-3">
                {current.features.map((f, i) => (
                  <div
                    key={f}
                    className="flex items-center gap-3 rounded-xl bg-white/[0.04] border border-white/8 px-4 py-3.5 hover:border-[#34E3A6]/35 transition-colors"
                    style={{ animation: "none" }}
                  >
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#34E3A6]/15">
                      <Check className="h-3.5 w-3.5 text-[#34E3A6]" />
                    </span>
                    <span className="text-sm text-slate-200">{f}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
};

export default PlatformTabs;
