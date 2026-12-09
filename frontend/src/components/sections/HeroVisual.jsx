import React, { useState, useEffect, useRef } from "react";
import { TrendingUp, ArrowRight, ShoppingCart, Eye, BadgeCheck } from "lucide-react";

const PAIRS = [
  ["Clicks", "Customers"],
  ["Traffic", "Revenue"],
  ["Leads", "Loyalty"],
  ["Visitors", "Buyers"],
];

const BARS = [26, 34, 30, 46, 52, 44, 64, 72, 68, 88];

const HeroVisual = () => {
  const [pi, setPi] = useState(0);
  const [rev, setRev] = useState(0);
  const started = useRef(false);

  useEffect(() => {
    const t = setInterval(() => setPi((v) => (v + 1) % PAIRS.length), 2200);
    return () => clearInterval(t);
  }, []);

  // revenue count-up (loops with the story)
  useEffect(() => {
    let raf;
    const run = () => {
      const t0 = performance.now();
      const tick = (now) => {
        const p = Math.min((now - t0) / 2000, 1);
        setRev(2.4 * (1 - Math.pow(1 - p, 3)));
        if (p < 1) raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    };
    run();
    const loop = setInterval(run, 4400);
    return () => { cancelAnimationFrame(raf); clearInterval(loop); };
  }, []);

  const [left, right] = PAIRS[pi];

  return (
    <div className="relative w-full h-[360px] md:h-[440px] rounded-2xl overflow-hidden bg-gradient-to-br from-[#0A1428] via-[#0B1120] to-[#0E1B2E] p-5 md:p-6 flex flex-col">
      <div className="absolute inset-0 opacity-30 grid-bg" />
      <div className="glow-blob" style={{ background: "#34E3A6", width: 220, height: 220, bottom: -60, right: -40, opacity: 0.25 }} />

      {/* Kinetic typography: transformation */}
      <div className="relative z-10 flex items-center gap-3 flex-wrap">
        <span className="text-xs uppercase tracking-widest text-slate-500">We turn</span>
        <span key={`l-${pi}`} className="text-xl md:text-2xl font-display font-bold text-slate-300 animate-in fade-in slide-in-from-top-2 duration-500">
          {left}
        </span>
        <ArrowRight className="h-5 w-5 text-[#34E3A6]" />
        <span key={`r-${pi}`} className="text-xl md:text-2xl font-display font-bold gradient-text animate-in fade-in slide-in-from-bottom-2 duration-500">
          {right}
        </span>
      </div>

      {/* Growth chart */}
      <div className="relative z-10 flex-1 mt-4">
        {/* growth badge */}
        <div className="absolute top-0 right-0 glass rounded-xl px-3 py-1.5 flex items-center gap-1.5">
          <TrendingUp className="h-4 w-4 text-[#34E3A6]" />
          <span className="text-sm font-semibold text-white">+318%</span>
        </div>
        {/* revenue counter */}
        <div className="absolute top-0 left-0">
          <p className="text-2xl md:text-3xl font-display font-bold gradient-text">₹{rev.toFixed(1)}Cr</p>
          <p className="text-[11px] text-slate-500">Revenue influenced</p>
        </div>

        {/* bars */}
        <div className="absolute bottom-0 left-0 right-0 h-[62%] flex items-end gap-1.5 md:gap-2">
          {BARS.map((h, i) => (
            <div
              key={i}
              className="flex-1 rounded-t-md bar-rise"
              style={{
                height: `${h}%`,
                background: i >= BARS.length - 3
                  ? "linear-gradient(180deg,#4CF0B6,#22D3EE)"
                  : "linear-gradient(180deg,rgba(52,227,166,0.55),rgba(52,227,166,0.12))",
                animationDelay: `${i * 0.14}s`,
              }}
            />
          ))}
        </div>

        {/* trend line overlay */}
        <svg className="absolute inset-0 w-full h-full" viewBox="0 0 300 140" preserveAspectRatio="none">
          <path
            d="M6,120 C50,112 78,92 120,84 C170,74 210,50 296,18"
            fill="none" stroke="#EAFFF7" strokeWidth="2.4" strokeLinecap="round"
            style={{ strokeDasharray: 600, strokeDashoffset: 600, animation: "dash 4s ease-in-out infinite", filter: "drop-shadow(0 0 6px #34E3A6)" }}
          />
          <circle r="4.5" fill="#EAFFF7" style={{ filter: "drop-shadow(0 0 6px #34E3A6)" }}>
            <animateMotion dur="4s" repeatCount="indefinite"
              path="M6,120 C50,112 78,92 120,84 C170,74 210,50 296,18" />
          </circle>
        </svg>
      </div>

      {/* E-commerce AI flow pipeline */}
      <div className="relative z-10 mt-4">
        <div className="flex items-center justify-between text-[11px] text-slate-400 mb-2">
          <span className="flex items-center gap-1"><Eye className="h-3.5 w-3.5 text-[#34E3A6]" /> Visit</span>
          <span className="flex items-center gap-1"><ShoppingCart className="h-3.5 w-3.5 text-[#22D3EE]" /> Cart</span>
          <span className="flex items-center gap-1"><BadgeCheck className="h-3.5 w-3.5 text-[#8B7DFF]" /> Buy</span>
        </div>
        <div className="relative h-2 rounded-full bg-white/8 overflow-hidden">
          <div className="absolute inset-y-0 left-0 w-full bg-gradient-to-r from-[#34E3A6]/30 via-[#22D3EE]/30 to-[#8B7DFF]/30" />
          {[0, 0.8, 1.6, 2.4, 3.2].map((d, i) => (
            <span key={i} className="flow-dot" style={{ animationDelay: `${d}s` }} />
          ))}
        </div>
      </div>

      {/* live label */}
      <div className="absolute top-4 right-5 hidden">
        <span className="h-2 w-2 rounded-full bg-[#34E3A6] animate-pulse" />
      </div>
    </div>
  );
};

export default HeroVisual;
