import React, { useState, useEffect } from "react";
import axios from "axios";
import { Sparkles, ArrowRight, Loader2, Gauge, Lightbulb, RotateCcw } from "lucide-react";
import { Reveal } from "../../lib/helpers";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const scoreColor = (s) => (s >= 75 ? "#3D74F5" : s >= 50 ? "#EAB308" : "#F97316");

const Gauge360 = ({ score }) => {
  const [val, setVal] = useState(0);
  useEffect(() => {
    let raf;
    const t0 = performance.now();
    const tick = (now) => {
      const p = Math.min((now - t0) / 1200, 1);
      setVal(Math.round(score * (1 - Math.pow(1 - p, 3))));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [score]);

  const r = 70;
  const c = 2 * Math.PI * r;
  const dash = (val / 100) * c;
  const col = scoreColor(val);

  return (
    <div className="relative h-48 w-48 mx-auto">
      <svg className="h-full w-full -rotate-90" viewBox="0 0 160 160">
        <circle cx="80" cy="80" r={r} stroke="rgba(255,255,255,0.08)" strokeWidth="12" fill="none" />
        <circle
          cx="80" cy="80" r={r} stroke={col} strokeWidth="12" fill="none" strokeLinecap="round"
          strokeDasharray={`${dash} ${c}`} style={{ transition: "stroke 0.3s", filter: `drop-shadow(0 0 8px ${col}88)` }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-5xl font-display font-bold" style={{ color: col }}>{val}</span>
        <span className="text-xs text-slate-400 uppercase tracking-widest">/ 100</span>
      </div>
    </div>
  );
};

const AEOGrader = () => {
  const [form, setForm] = useState({ brand: "", website: "", industry: "", email: "" });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    if (!form.brand.trim()) { setError("Please enter your brand name."); return; }
    setError("");
    setLoading(true);
    try {
      const { data } = await axios.post(`${API}/aeo-grade`, form);
      setResult(data);
    } catch (err) {
      setError("Couldn't generate your score. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const reset = () => { setResult(null); setForm({ brand: "", website: "", industry: "", email: "" }); };

  return (
    <section id="aeo-grader" className="relative section-pad overflow-hidden scroll-mt-24">
      <div className="glow-blob" style={{ background: "#00D5F4", width: 400, height: 400, top: 40, right: -120, opacity: 0.14 }} />
      <div className="container-x relative z-10">
        <Reveal className="text-center max-w-2xl mx-auto">
          <span className="chip mx-auto"><Gauge className="h-3.5 w-3.5" /> Free AI Visibility Grader</span>
          <h2 className="mt-5 text-3xl md:text-5xl font-bold">
            Are you visible to <span className="gradient-text">AI answer engines?</span>
          </h2>
          <p className="mt-4 text-slate-400 text-lg">
            Get an instant AEO/GEO score showing how well your brand appears in ChatGPT, Perplexity, Gemini & Google AI Overviews.
          </p>
        </Reveal>

        <Reveal delay={120}>
          <div className="mt-12 glass rounded-3xl p-7 md:p-10 max-w-4xl mx-auto">
            {!result ? (
              <form onSubmit={submit} className="grid md:grid-cols-2 gap-5">
                <div>
                  <label className="block text-sm text-slate-400 mb-2">Brand name *</label>
                  <input value={form.brand} onChange={set("brand")} placeholder="Acme Inc."
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-600 focus:outline-none focus:border-[#3D74F5]/50 transition-colors" />
                </div>
                <div>
                  <label className="block text-sm text-slate-400 mb-2">Website</label>
                  <input value={form.website} onChange={set("website")} placeholder="acme.com"
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-600 focus:outline-none focus:border-[#3D74F5]/50 transition-colors" />
                </div>
                <div>
                  <label className="block text-sm text-slate-400 mb-2">Industry</label>
                  <input value={form.industry} onChange={set("industry")} placeholder="B2B SaaS"
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-600 focus:outline-none focus:border-[#3D74F5]/50 transition-colors" />
                </div>
                <div>
                  <label className="block text-sm text-slate-400 mb-2">Email (get full report)</label>
                  <input type="email" value={form.email} onChange={set("email")} placeholder="you@acme.com"
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-600 focus:outline-none focus:border-[#3D74F5]/50 transition-colors" />
                </div>
                {error && <p className="md:col-span-2 text-sm text-orange-400">{error}</p>}
                <div className="md:col-span-2">
                  <button type="submit" disabled={loading} className="btn-primary w-full sm:w-auto justify-center disabled:opacity-70">
                    {loading ? (<><Loader2 className="h-4 w-4 animate-spin" /> Analyzing your AI visibility…</>) : (<><Sparkles className="h-4 w-4" /> Get my AI visibility score</>)}
                  </button>
                </div>
              </form>
            ) : (
              <div className="grid lg:grid-cols-12 gap-8 items-center animate-in fade-in">
                <div className="lg:col-span-4 text-center">
                  <Gauge360 score={result.overall_score} />
                  <p className="mt-3 text-sm text-slate-400">Grade <span className="font-bold text-white text-lg">{result.grade}</span> · {result.brand}</p>
                </div>
                <div className="lg:col-span-8">
                  <p className="text-slate-300 leading-relaxed">{result.summary}</p>
                  <div className="mt-5 space-y-3">
                    {result.breakdown.map((b) => (
                      <div key={b.label}>
                        <div className="flex justify-between text-sm mb-1">
                          <span className="text-slate-300">{b.label}</span>
                          <span className="font-semibold" style={{ color: scoreColor(b.score) }}>{b.score}</span>
                        </div>
                        <div className="h-2 rounded-full bg-white/8 overflow-hidden">
                          <div className="h-full rounded-full transition-all duration-700"
                            style={{ width: `${b.score}%`, background: scoreColor(b.score) }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="lg:col-span-12">
                  <div className="rounded-2xl border border-[#3D74F5]/20 bg-[#3D74F5]/[0.05] p-5">
                    <p className="flex items-center gap-2 font-semibold text-white mb-3"><Lightbulb className="h-4 w-4 text-[#7AA2FF]" /> Top recommendations</p>
                    <ul className="grid sm:grid-cols-2 gap-2.5">
                      {result.recommendations.map((r, i) => (
                        <li key={i} className="flex items-start gap-2 text-sm text-slate-300">
                          <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-[#3D74F5] shrink-0" /> {r}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div className="mt-5 flex flex-wrap gap-3">
                    <button onClick={() => document.getElementById("contact")?.scrollIntoView({ behavior: "smooth" })} className="btn-primary text-sm">
                      Fix this with Growmatix <ArrowRight className="h-4 w-4" />
                    </button>
                    <button onClick={reset} className="btn-ghost text-sm">
                      <RotateCcw className="h-4 w-4" /> Grade another brand
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </Reveal>
      </div>
    </section>
  );
};

export default AEOGrader;
