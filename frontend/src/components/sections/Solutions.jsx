import React from "react";
import { Check, ArrowRight, TrendingUp } from "lucide-react";
import { SOLUTIONS } from "../../mock/mock";
import { Reveal } from "../../lib/helpers";

const Solutions = () => {
  return (
    <section id="solutions" className="relative section-pad overflow-hidden">
      <div className="glow-blob" style={{ background: "#8B7DFF", width: 380, height: 380, top: 200, right: -120, opacity: 0.14 }} />
      <div className="container-x relative z-10">
        <Reveal className="text-center max-w-2xl mx-auto">
          <span className="chip">Featured solutions</span>
          <h2 className="mt-5 text-3xl md:text-5xl font-bold">
            Where the <span className="gradient-text">future of attention</span> lives
          </h2>
          <p className="mt-4 text-slate-400 text-lg">
            AEO/GEO, OTT streaming ads and Meta advertising — the channels driving modern growth.
          </p>
        </Reveal>

        <div className="mt-16 space-y-20">
          {SOLUTIONS.map((s, i) => {
            const reversed = i % 2 === 1;
            return (
              <Reveal key={s.id}>
                <div id={s.id} className="grid lg:grid-cols-12 gap-10 items-center scroll-mt-28">
                  {/* Text */}
                  <div className={`lg:col-span-6 ${reversed ? "lg:order-2" : ""}`}>
                    <span className="chip">{s.badge}</span>
                    <h3 className="mt-5 text-2xl md:text-4xl font-bold">{s.title}</h3>
                    <p className="mt-4 text-slate-400 leading-relaxed">{s.desc}</p>
                    <ul className="mt-6 grid sm:grid-cols-2 gap-3">
                      {s.points.map((p) => (
                        <li key={p} className="flex items-start gap-2.5 text-sm text-slate-200">
                          <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#34E3A6]/15">
                            <Check className="h-3 w-3 text-[#34E3A6]" />
                          </span>
                          {p}
                        </li>
                      ))}
                    </ul>
                    <div className="mt-7 flex flex-wrap items-center gap-5">
                      <button className="btn-primary text-sm">
                        Explore {s.badge} <ArrowRight className="h-4 w-4" />
                      </button>
                      <span className="flex items-center gap-2 text-sm text-[#34E3A6] font-medium">
                        <TrendingUp className="h-4 w-4" /> {s.stat}
                      </span>
                    </div>
                  </div>

                  {/* Image */}
                  <div className={`lg:col-span-6 ${reversed ? "lg:order-1" : ""}`}>
                    <div className="relative rounded-3xl glass p-2 glass-hover">
                      <img
                        src={s.image}
                        alt={s.title}
                        className="rounded-2xl w-full h-[300px] md:h-[380px] object-cover"
                        loading="lazy"
                      />
                      <div className="absolute inset-2 rounded-2xl bg-gradient-to-t from-[#060A16]/70 via-transparent to-transparent pointer-events-none" />
                      <span className="absolute bottom-5 left-5 text-xs font-semibold tracking-widest text-white/90 uppercase">
                        {s.badge}
                      </span>
                    </div>
                  </div>
                </div>
              </Reveal>
            );
          })}
        </div>
      </div>
    </section>
  );
};

export default Solutions;
