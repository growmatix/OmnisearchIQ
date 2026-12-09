import React from "react";
import { WHY_US, CLIENTS } from "../../mock/mock";
import { Reveal, Icon } from "../../lib/helpers";

const WhyUs = () => {
  return (
    <section id="about" className="relative section-pad">
      <div className="container-x relative z-10">
        <div className="grid lg:grid-cols-12 gap-12 items-start">
          <Reveal className="lg:col-span-5 lg:sticky lg:top-28">
            <span className="chip">Why Growmatix</span>
            <h2 className="mt-5 text-3xl md:text-5xl font-bold">
              Empowering your <span className="gradient-text">digital success</span>, every step
            </h2>
            <p className="mt-4 text-slate-400 text-lg leading-relaxed">
              We're more than a service provider — we're your strategic AI-first growth partner. Here's why 120+ brands choose us.
            </p>
            <div className="mt-8 glass rounded-2xl p-6">
              <p className="text-4xl font-display font-bold gradient-text">10+</p>
              <p className="text-slate-400 mt-1">Years turning digital dreams into measurable revenue.</p>
            </div>
          </Reveal>

          <div className="lg:col-span-7 grid sm:grid-cols-2 gap-4">
            {WHY_US.map((w, i) => (
              <Reveal key={w.title} delay={i * 60}>
                <div className="glass glass-hover rounded-2xl p-6 h-full">
                  <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-[#3D74F5]/18 to-[#00D5F4]/10 border border-white/8 mb-4">
                    <Icon name={w.icon} className="h-5 w-5 text-[#7AA2FF]" />
                  </span>
                  <h3 className="font-semibold text-lg">{w.title}</h3>
                  <p className="mt-2 text-sm text-slate-400 leading-relaxed">{w.desc}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </div>

        {/* Clients marquee */}
        <Reveal className="mt-20">
          <p className="text-center text-sm uppercase tracking-widest text-slate-500 mb-8">
            Trusted by ambitious brands
          </p>
          <div className="relative overflow-hidden [mask-image:linear-gradient(90deg,transparent,#000_12%,#000_88%,transparent)]">
            <div className="flex gap-4 w-max animate-marquee">
              {[...CLIENTS, ...CLIENTS].map((c, i) => (
                <div
                  key={i}
                  className="group glass rounded-xl px-8 py-5 flex items-center justify-center min-w-[180px] h-[86px]"
                  title={c.name}
                >
                  <img
                    src={c.logo}
                    alt={c.name}
                    className="max-h-9 max-w-[130px] object-contain opacity-70 transition-all duration-300 group-hover:opacity-100 group-hover:scale-105"
                    style={{ filter: "brightness(0) invert(1)" }}
                    onMouseEnter={(e) => (e.currentTarget.style.filter = "none")}
                    onMouseLeave={(e) => (e.currentTarget.style.filter = "brightness(0) invert(1)")}
                    loading="lazy"
                  />
                </div>
              ))}
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
};

export default WhyUs;
