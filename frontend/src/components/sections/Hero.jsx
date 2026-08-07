import React from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, ArrowRight, Play, ShieldCheck } from "lucide-react";
import { HERO, STATS } from "../../mock/mock";
import { Reveal } from "../../lib/helpers";
import HeroVisual from "./HeroVisual";
import RotatingText from "../RotatingText";

const Hero = () => {
  const navigate = useNavigate();

  const scrollTo = (id) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });

  return (
    <section className="relative overflow-hidden pt-36 md:pt-44 pb-20">
      {/* backdrop */}
      <div className="absolute inset-0 grid-bg" />
      <div className="glow-blob" style={{ background: "#34E3A6", width: 480, height: 480, top: -140, left: -80 }} />
      <div className="glow-blob" style={{ background: "#8B7DFF", width: 420, height: 420, top: 40, right: -120, opacity: 0.35 }} />

      <div className="container-x relative z-10">
        <div className="grid lg:grid-cols-12 gap-12 items-center">
          {/* Copy */}
          <div className="lg:col-span-6">
            <Reveal>
              <span className="chip">
                <Sparkles className="h-3.5 w-3.5" /> {HERO.eyebrow}
              </span>
            </Reveal>
            <Reveal delay={80}>
              <h1 className="mt-6 text-4xl md:text-5xl lg:text-6xl font-bold leading-[1.05]">
                Your Trusted <span className="gradient-text">AI Marketing</span> Squad
              </h1>
            </Reveal>
            <Reveal delay={160}>
              <p className="mt-6 text-lg text-slate-300/90 max-w-xl leading-relaxed">
                {HERO.subtitle}
              </p>
            </Reveal>
            <Reveal delay={200}>
              <p className="mt-5 text-xl md:text-2xl font-display text-slate-200 flex items-center gap-2.5 flex-wrap">
                <span className="text-slate-400">Experts in</span>
                <RotatingText />
              </p>
            </Reveal>
            <Reveal delay={240}>
              <div className="mt-8 flex flex-wrap gap-4">
                <button onClick={() => scrollTo("contact")} className="btn-primary">
                  {HERO.primaryCta} <ArrowRight className="h-4 w-4" />
                </button>
                <button onClick={() => navigate("/ai-workflows")} className="btn-ghost">
                  <Play className="h-4 w-4" /> {HERO.secondaryCta}
                </button>
              </div>
            </Reveal>
            <Reveal delay={320}>
              <div className="mt-8 flex items-center gap-3 text-sm text-slate-400">
                <ShieldCheck className="h-5 w-5 text-[#34E3A6]" />
                Trusted by 120+ brands · No lock-in · Cancel anytime
              </div>
            </Reveal>
          </div>

          {/* Visual */}
          <div className="lg:col-span-6">
            <Reveal delay={200} className="relative">
              <div className="relative rounded-3xl glass p-2 animate-floaty">
                <HeroVisual />
                {/* floating stat card */}
                <div className="absolute -bottom-6 -left-6 glass rounded-2xl px-5 py-4 hidden sm:block">
                  <p className="text-2xl font-display font-bold gradient-text">4.8x</p>
                  <p className="text-xs text-slate-400">Avg. Return on Ad Spend</p>
                </div>
                <div className="absolute -top-5 -right-4 glass rounded-2xl px-4 py-3 hidden sm:flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-[#34E3A6] animate-pulse" />
                  <p className="text-xs text-slate-200 font-medium">AI workflow running…</p>
                </div>
              </div>
            </Reveal>
          </div>
        </div>

        {/* Stats bar */}
        <Reveal delay={120}>
          <div className="mt-20 grid grid-cols-2 md:grid-cols-4 gap-4">
            {STATS.map((s) => (
              <div key={s.label} className="glass glass-hover rounded-2xl p-6 text-center">
                <p className="text-3xl md:text-4xl font-display font-bold gradient-text">{s.value}</p>
                <p className="mt-1 text-sm text-slate-400">{s.label}</p>
              </div>
            ))}
          </div>
        </Reveal>
      </div>
    </section>
  );
};

export default Hero;
