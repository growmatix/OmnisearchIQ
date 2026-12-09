import React from "react";
import { ArrowUpRight } from "lucide-react";
import { SERVICES } from "../../mock/mock";
import { Reveal, Icon } from "../../lib/helpers";

const Services = () => {
  return (
    <section id="services" className="relative section-pad">
      <div className="container-x relative z-10">
        <Reveal className="max-w-2xl">
          <span className="chip">What we do</span>
          <h2 className="mt-5 text-3xl md:text-5xl font-bold">
            Comprehensive <span className="gradient-text">digital marketing</span> services
          </h2>
          <p className="mt-4 text-slate-400 text-lg">
            Full-funnel capabilities — now amplified by AI at every step.
          </p>
        </Reveal>

        <div className="mt-12 grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {SERVICES.map((s, i) => (
            <Reveal key={s.title} delay={i * 60}>
              <div className="group glass glass-hover rounded-3xl p-7 h-full cursor-pointer relative overflow-hidden">
                <div className="absolute -right-8 -top-8 h-24 w-24 rounded-full bg-[#34E3A6]/10 blur-2xl group-hover:bg-[#34E3A6]/20 transition-colors" />
                <div className="flex items-center justify-between">
                  <span className="flex h-13 w-13 p-3 items-center justify-center rounded-2xl bg-gradient-to-br from-[#34E3A6]/18 to-[#22D3EE]/10 border border-white/8">
                    <Icon name={s.icon} className="h-6 w-6 text-[#34E3A6]" />
                  </span>
                  <span className="text-[10px] uppercase tracking-wider text-slate-400 border border-white/10 rounded-full px-3 py-1">
                    {s.tag}
                  </span>
                </div>
                <h3 className="mt-5 text-xl font-semibold">{s.title}</h3>
                <p className="mt-2.5 text-slate-400 text-sm leading-relaxed">{s.desc}</p>
                <div className="mt-5 flex items-center gap-1.5 text-sm font-medium text-[#34E3A6] opacity-0 group-hover:opacity-100 transition-opacity">
                  Learn more <ArrowUpRight className="h-4 w-4" />
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Services;
