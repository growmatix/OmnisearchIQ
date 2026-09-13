import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  Search, Sparkles, ArrowRight, ShieldCheck, Gauge, Network, FileText, Target,
  Users, CheckCircle2, Bot, Globe, Layers, Zap, RefreshCw, AlertTriangle,
} from "lucide-react";
import Navbar from "../../components/Navbar";
import Footer from "../../components/Footer";
import { useAuth } from "../context/AuthContext";
import { setIntendedUrl } from "../lib/api";

const ANALYZES = ["SEO", "Technical SEO", "AEO", "GEO", "AI Readiness", "Content", "Topical Authority", "Semantic SEO"];

const CAPABILITIES = [
  { icon: Search, title: "Website Audit", body: "Find technical, on-page, content, internal linking and structured-data issues across your website." },
  { icon: Bot, title: "AEO Readiness", body: "Understand whether your content answers important questions clearly and is structured for answer-driven search experiences." },
  { icon: Network, title: "GEO & AI Readiness", body: "Evaluate entity clarity, factual structure, evidence, content relationships and machine-readable signals." },
  { icon: FileText, title: "Content Intelligence", body: "Find weak content, topic gaps, question opportunities, overlapping pages and areas that need deeper coverage." },
  { icon: Layers, title: "Topical Authority", body: "Understand how completely your website covers important topics and how well supporting pages connect." },
  { icon: Target, title: "SEO Strategy", body: "Turn findings into prioritized actions, quick wins and a practical 90-day roadmap." },
  { icon: Users, title: "Competitor Research", body: "Compare crawlable competitor content, topic coverage, content structure and search-readiness signals." },
  { icon: RefreshCw, title: "Progress Verification", body: "Re-audit your website, verify fixes and see what improved, what remains and what returned." },
];

const STEPS = [
  { n: "1", title: "Enter Your Website", body: "Start with your domain." },
  { n: "2", title: "OmniSearchIQ Analyzes It", body: "The crawler examines your website structure, pages, content and search-readiness signals." },
  { n: "3", title: "See What Needs Attention", body: "Understand important issues, opportunities and priorities." },
  { n: "4", title: "Get Your Strategy", body: "Turn analysis into practical SEO and content actions." },
  { n: "5", title: "Fix, Re-Audit and Improve", body: "Verify fixes and measure progress over time." },
];

const DIMENSIONS = ["SEO Health", "Technical Health", "Content Health", "AEO Readiness", "GEO & AI Readiness", "Topical Authority"];

const Reveal = ({ children, className = "" }) => {
  const [ref, setRef] = useState(null);
  const [shown, setShown] = useState(false);
  useEffect(() => {
    if (!ref) return;
    const o = new IntersectionObserver(([e]) => e.isIntersecting && setShown(true), { threshold: 0.12 });
    o.observe(ref);
    return () => o.disconnect();
  }, [ref]);
  return (
    <div ref={setRef} className={`${className} transition-all duration-700 ${shown ? "opacity-100 translate-y-0" : "opacity-0 translate-y-6"}`}>
      {children}
    </div>
  );
};

const UrlForm = ({ id }) => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [url, setUrl] = useState("");
  const [err, setErr] = useState("");

  const submit = (e) => {
    e.preventDefault();
    let v = url.trim();
    if (!v) { setErr("Please enter your website URL."); return; }
    if (!/^https?:\/\//i.test(v)) v = "https://" + v;
    try { new URL(v); } catch { setErr("That doesn't look like a valid URL."); return; }
    setErr("");
    setIntendedUrl(v);
    // URL-first: do NOT start an anonymous crawl. Route through auth if needed.
    if (user) navigate("/app/onboarding");
    else navigate("/signup");
  };

  return (
    <form onSubmit={submit} className="w-full max-w-xl" data-testid={`url-form-${id}`}>
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Globe className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-500" />
          <input
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="Enter your website URL"
            aria-label="Website URL"
            data-testid={`url-input-${id}`}
            className="w-full bg-white/5 border border-white/12 rounded-xl pl-11 pr-4 py-3.5 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#34E3A6]/60 transition-colors"
          />
        </div>
        <button type="submit" className="btn-primary justify-center whitespace-nowrap" data-testid={`grade-btn-${id}`}>
          Grade My Website Free <ArrowRight className="h-4 w-4" />
        </button>
      </div>
      {err && <p className="text-sm text-red-400 mt-2">{err}</p>}
      <p className="text-xs text-slate-500 mt-3">Start with a free website analysis. No credit card required.</p>
    </form>
  );
};

const ScoreRing = ({ label }) => (
  <div className="flex flex-col items-center gap-3">
    <div className="relative h-24 w-24">
      <svg viewBox="0 0 100 100" className="h-24 w-24 -rotate-90">
        <circle cx="50" cy="50" r="42" fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="8" />
        <circle cx="50" cy="50" r="42" fill="none" stroke="url(#rg)" strokeWidth="8" strokeLinecap="round"
          strokeDasharray="264" strokeDashoffset="132" opacity="0.5" />
        <defs>
          <linearGradient id="rg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#34E3A6" /><stop offset="100%" stopColor="#22D3EE" />
          </linearGradient>
        </defs>
      </svg>
      <span className="absolute inset-0 flex items-center justify-center text-[10px] text-slate-500 text-center px-2">Analyzed after your audit</span>
    </div>
    <p className="text-sm text-slate-300 text-center">{label}</p>
  </div>
);

const Landing = () => {
  useEffect(() => {
    document.title = "OmniSearchIQ: SEO, AEO & GEO Search Intelligence Platform";
    const meta = document.querySelector('meta[name="description"]') || (() => {
      const m = document.createElement("meta"); m.name = "description"; document.head.appendChild(m); return m;
    })();
    meta.setAttribute("content", "Audit your SEO, AEO, GEO, content, technical health and topical authority with OmniSearchIQ. Find issues, opportunities and a clear strategy to improve.");
  }, []);

  return (
    <div className="min-h-screen bg-[#060A16] text-white">
      <Navbar />

      {/* HERO */}
      <header className="relative overflow-hidden pt-28 pb-20">
        <div className="absolute inset-0 grid-bg opacity-60" />
        <div className="glow-blob" style={{ background: "#34E3A6", width: 420, height: 420, top: -140, left: -80 }} />
        <div className="glow-blob" style={{ background: "#22D3EE", width: 360, height: 360, top: 40, right: -100 }} />
        <div className="relative z-10 max-w-7xl mx-auto px-6 grid lg:grid-cols-2 gap-14 items-center">
          <div>
            <span className="chip"><Sparkles className="h-3.5 w-3.5 text-[#34E3A6]" /> OMNISEARCHIQ</span>
            <h1 className="mt-5 text-4xl md:text-6xl font-display font-bold leading-[1.05]">
              Search Intelligence <span className="gradient-text">for the AI Era</span>
            </h1>
            <p className="mt-5 text-xl text-slate-200 font-display">
              See how ready your website is for traditional search, answer engines and AI-driven discovery.
            </p>
            <p className="mt-4 text-slate-400 max-w-xl leading-relaxed">
              OmniSearchIQ analyzes your SEO, technical health, content, AEO, GEO, topical authority and search
              structure to show what needs attention and what to do next.
            </p>
            <div className="mt-8"><UrlForm id="hero" /></div>
          </div>

          {/* Product concept visual: Website -> Crawl -> Analyze -> Issues -> Strategy -> Improve */}
          <Reveal>
            <div className="glass rounded-3xl p-6">
              <div className="flex items-center gap-2 text-xs text-slate-400 mb-5">
                <span className="h-2 w-2 rounded-full bg-[#34E3A6] animate-pulse" /> Live analysis concept
              </div>
              <ol className="space-y-3">
                {[
                  { i: Globe, t: "Website", d: "yourbusiness.com" },
                  { i: Search, t: "Crawl", d: "Discover & read pages" },
                  { i: Gauge, t: "Analyze", d: "Search-readiness signals" },
                  { i: AlertTriangle, t: "Find Issues", d: "Problems & opportunities" },
                  { i: Target, t: "Build Strategy", d: "Prioritized roadmap" },
                  { i: Zap, t: "Improve", d: "Fix, re-audit, verify" },
                ].map(({ i: I, t, d }, idx) => (
                  <li key={t} className="flex items-center gap-4 rounded-xl bg-white/[0.03] border border-white/8 px-4 py-3"
                    style={{ animation: `revealUp .6s ease both`, animationDelay: `${idx * 90}ms` }}>
                    <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#34E3A6]/12 text-[#34E3A6]"><I className="h-4.5 w-4.5" /></span>
                    <div><p className="font-semibold text-sm">{t}</p><p className="text-xs text-slate-400">{d}</p></div>
                    {idx < 5 && <ArrowRight className="ml-auto h-4 w-4 text-slate-600" />}
                  </li>
                ))}
              </ol>
            </div>
          </Reveal>
        </div>
      </header>

      {/* TRUST / CLARITY STRIP */}
      <section className="border-y border-white/8 bg-white/[0.02]">
        <div className="max-w-7xl mx-auto px-6 py-6 flex flex-wrap items-center justify-center gap-x-8 gap-y-3">
          <span className="text-xs uppercase tracking-widest text-slate-500">Analyzes</span>
          {ANALYZES.map((a) => (
            <span key={a} className="text-sm font-medium text-slate-300">{a}</span>
          ))}
        </div>
      </section>

      {/* PROBLEM */}
      <section className="max-w-7xl mx-auto px-6 py-20">
        <Reveal>
          <h2 className="text-3xl md:text-4xl font-display font-bold text-center max-w-3xl mx-auto">
            Search Has Changed. Your Website Audit Should Too.
          </h2>
          <p className="mt-5 text-slate-400 text-center max-w-3xl mx-auto leading-relaxed">
            Traditional SEO is only part of today's search landscape. Websites also need clear answers, strong entities,
            meaningful topic coverage, structured information and content that search and AI systems can understand.
            OmniSearchIQ brings these signals together so you can see where your website stands without jumping between
            disconnected tools.
          </p>
        </Reveal>
        <div className="mt-12 grid md:grid-cols-2 gap-6">
          <div className="rounded-2xl border border-white/8 bg-white/[0.02] p-7">
            <p className="text-sm uppercase tracking-wide text-slate-500">Traditional Website Audit</p>
            <ul className="mt-4 space-y-2 text-slate-400">
              {["Technical issues", "On-page issues", "Basic content checks"].map((x) => (
                <li key={x} className="flex items-center gap-2"><span className="h-1.5 w-1.5 rounded-full bg-slate-600" /> {x}</li>
              ))}
            </ul>
          </div>
          <div className="rounded-2xl border border-[#34E3A6]/25 bg-[#34E3A6]/[0.05] p-7">
            <p className="text-sm uppercase tracking-wide text-[#34E3A6]">OmniSearchIQ</p>
            <ul className="mt-4 grid grid-cols-2 gap-2 text-slate-200">
              {["SEO", "AEO", "GEO", "AI Readiness", "Content Intelligence", "Semantic Coverage", "Topical Authority", "Strategy", "Progress Verification"].map((x) => (
                <li key={x} className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-[#34E3A6]" /> {x}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* CAPABILITIES */}
      <section className="max-w-7xl mx-auto px-6 py-16">
        <Reveal>
          <h2 className="text-3xl md:text-4xl font-display font-bold text-center">One Website. One Complete Search Intelligence View.</h2>
        </Reveal>
        <div className="mt-12 grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {CAPABILITIES.map(({ icon: I, title, body }) => (
            <Reveal key={title}>
              <div className="glass rounded-2xl p-6 h-full hover:border-[#34E3A6]/30 transition-colors">
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#34E3A6]/12 text-[#34E3A6]"><I className="h-5 w-5" /></span>
                <h3 className="mt-4 font-display font-bold text-lg">{title}</h3>
                <p className="mt-2 text-sm text-slate-400 leading-relaxed">{body}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="max-w-7xl mx-auto px-6 py-16">
        <Reveal><h2 className="text-3xl md:text-4xl font-display font-bold text-center">From Website to Action Plan</h2></Reveal>
        <div className="mt-12 grid md:grid-cols-5 gap-5">
          {STEPS.map((s, i) => (
            <Reveal key={s.n}>
              <div className="relative rounded-2xl border border-white/8 bg-white/[0.02] p-6 h-full">
                <span className="flex h-10 w-10 items-center justify-center rounded-full bg-gradient-to-br from-[#34E3A6] to-[#22D3EE] text-[#04120C] font-bold">{s.n}</span>
                <h3 className="mt-4 font-semibold">{s.title}</h3>
                <p className="mt-2 text-sm text-slate-400">{s.body}</p>
                {i < STEPS.length - 1 && <ArrowRight className="hidden md:block absolute -right-3.5 top-1/2 h-5 w-5 text-slate-700" />}
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* SEARCH PRESENCE CONCEPT */}
      <section className="max-w-7xl mx-auto px-6 py-16">
        <Reveal>
          <h2 className="text-3xl md:text-4xl font-display font-bold text-center">More Than an SEO Score</h2>
          <p className="mt-4 text-slate-400 text-center max-w-2xl mx-auto">
            OmniSearchIQ brings multiple dimensions of search readiness into one understandable view.
          </p>
        </Reveal>
        <div className="mt-12 grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-6 justify-items-center">
          {DIMENSIONS.map((d) => <Reveal key={d}><ScoreRing label={d} /></Reveal>)}
        </div>
      </section>

      {/* STRATEGY DIFFERENTIATOR */}
      <section className="max-w-7xl mx-auto px-6 py-16">
        <div className="glass rounded-3xl p-8 md:p-12 text-center">
          <Reveal>
            <h2 className="text-3xl md:text-4xl font-display font-bold">Don't Just Find Problems. Know What to Do Next.</h2>
            <p className="mt-4 text-slate-400 max-w-2xl mx-auto">
              An audit is useful only when it leads to action. OmniSearchIQ turns website findings into prioritized
              recommendations, content opportunities and a practical improvement roadmap.
            </p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-3 text-sm">
              {["Issues", "Priorities", "SEO Strategy", "Content Strategy", "90-Day Roadmap"].map((x, i, arr) => (
                <React.Fragment key={x}>
                  <span className="px-4 py-2 rounded-xl bg-white/5 border border-white/10">{x}</span>
                  {i < arr.length - 1 && <ArrowRight className="h-4 w-4 text-slate-600" />}
                </React.Fragment>
              ))}
            </div>
            <div className="mt-8 flex justify-center"><UrlForm id="strategy" /></div>
          </Reveal>
        </div>
      </section>

      {/* PROGRESS DIFFERENTIATOR */}
      <section className="max-w-7xl mx-auto px-6 py-16">
        <Reveal><h2 className="text-3xl md:text-4xl font-display font-bold text-center">Fix It. Re-Audit It. Verify It.</h2>
          <p className="mt-4 text-slate-400 text-center max-w-2xl mx-auto">
            OmniSearchIQ is designed to track whether identified problems were actually resolved.
          </p>
        </Reveal>
        <div className="mt-10 flex flex-wrap items-center justify-center gap-3">
          {[
            { s: "Open", c: "text-amber-400 border-amber-400/30 bg-amber-400/10" },
            { s: "Fixed", c: "text-[#34E3A6] border-[#34E3A6]/30 bg-[#34E3A6]/10" },
            { s: "Recurring", c: "text-rose-400 border-rose-400/30 bg-rose-400/10" },
          ].map(({ s, c }) => <span key={s} className={`px-4 py-2 rounded-full border text-sm font-medium ${c}`}>{s}</span>)}
        </div>
        <p className="mt-6 text-center text-sm text-slate-500">
          Issue detected → Fix implemented → Next audit verifies resolution → Issue marked Fixed. If it returns later, it becomes Recurring.
        </p>
      </section>

      {/* FINAL CTA */}
      <section className="max-w-7xl mx-auto px-6 py-20">
        <div className="rounded-3xl border border-white/10 bg-gradient-to-b from-white/[0.04] to-transparent p-10 md:p-16 text-center">
          <h2 className="text-3xl md:text-5xl font-display font-bold max-w-3xl mx-auto">Find Out What Is Holding Your Website Back</h2>
          <p className="mt-5 text-slate-400 max-w-2xl mx-auto">
            Start with your website URL and discover how prepared your site is for modern search.
          </p>
          <div className="mt-8 flex justify-center"><UrlForm id="final" /></div>
          <p className="mt-6 text-xs text-slate-500 flex items-center justify-center gap-2">
            <ShieldCheck className="h-4 w-4 text-[#34E3A6]" /> Deterministic analysis · your data stays private
          </p>
        </div>
      </section>

      <Footer />
    </div>
  );
};

export default Landing;
