import React, { useState, useEffect, useCallback } from "react";
import { Quote, ChevronLeft, ChevronRight, Star } from "lucide-react";
import { TESTIMONIALS } from "../../mock/mock";
import { Reveal } from "../../lib/helpers";

const Testimonials = () => {
  const [idx, setIdx] = useState(0);
  const total = TESTIMONIALS.length;

  const next = useCallback(() => setIdx((i) => (i + 1) % total), [total]);
  const prev = () => setIdx((i) => (i - 1 + total) % total);

  useEffect(() => {
    const t = setInterval(next, 6000);
    return () => clearInterval(t);
  }, [next]);

  const t = TESTIMONIALS[idx];

  return (
    <section className="relative section-pad overflow-hidden">
      <div className="glow-blob" style={{ background: "#8256F5", width: 360, height: 360, top: 40, left: -100, opacity: 0.12 }} />
      <div className="container-x relative z-10">
        <Reveal className="text-center max-w-2xl mx-auto">
          <span className="chip">Client love</span>
          <h2 className="mt-5 text-3xl md:text-5xl font-bold">
            Success stories from <span className="gradient-text">our partners</span>
          </h2>
        </Reveal>

        <Reveal delay={100}>
          <div className="mt-12 max-w-3xl mx-auto">
            <div className="glass rounded-3xl p-8 md:p-12 relative">
              <Quote className="h-12 w-12 text-[#00D5F4]/30 absolute top-6 right-8" />
              <div className="flex gap-1 mb-5">
                {[...Array(5)].map((_, i) => (
                  <Star key={i} className="h-4 w-4 fill-[#00D5F4] text-[#00D5F4]" />
                ))}
              </div>
              <p className="text-xl md:text-2xl font-display leading-relaxed text-slate-100 min-h-[120px]">
                "{t.quote}"
              </p>
              <div className="mt-8 flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <img
                    src={t.avatar}
                    alt={t.name}
                    className="h-14 w-14 rounded-full object-cover border-2 border-[#00D5F4]/40"
                    loading="lazy"
                  />
                  <div>
                    <p className="font-semibold text-white">{t.name}</p>
                    <p className="text-sm text-slate-400">{t.role}</p>
                  </div>
                </div>
                <div className="flex gap-2">
                  <button onClick={prev} className="btn-ghost !p-3 !rounded-full" aria-label="Previous">
                    <ChevronLeft className="h-5 w-5" />
                  </button>
                  <button onClick={next} className="btn-ghost !p-3 !rounded-full" aria-label="Next">
                    <ChevronRight className="h-5 w-5" />
                  </button>
                </div>
              </div>
            </div>

            <div className="flex justify-center gap-2 mt-6">
              {TESTIMONIALS.map((_, i) => (
                <button
                  key={i}
                  onClick={() => setIdx(i)}
                  className={`h-2 rounded-full transition-all ${
                    i === idx ? "w-8 bg-[#00D5F4]" : "w-2 bg-white/20 hover:bg-white/40"
                  }`}
                  aria-label={`Go to testimonial ${i + 1}`}
                />
              ))}
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
};

export default Testimonials;
