import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2, ArrowRight, Sparkles, ChevronDown } from "lucide-react";
import { api, getIntendedUrl, clearIntendedUrl } from "../lib/api";

const REQUIRED = [
  { k: "url", label: "Website URL *", placeholder: "https://yourbusiness.com", full: true },
  { k: "business_name", label: "Business Name *", placeholder: "Acme Inc." },
  { k: "industry", label: "Industry", placeholder: "B2B SaaS" },
  { k: "country", label: "Primary Country", placeholder: "India" },
  { k: "language", label: "Primary Language", placeholder: "en" },
  { k: "main_product_service", label: "Main Product / Service", placeholder: "What do you offer?", full: true },
];

const Onboarding = () => {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    url: "", business_name: "", industry: "", country: "", language: "en", main_product_service: "",
    target_audience: "", primary_goal: "",
  });
  const [topics, setTopics] = useState("");
  const [competitors, setCompetitors] = useState("");
  const [showOptional, setShowOptional] = useState(false);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);
  const [checking, setChecking] = useState(true);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  useEffect(() => {
    const intended = getIntendedUrl();
    if (intended) setForm((f) => ({ ...f, url: intended }));
    // If a website already exists, go straight to the app (single-website plan).
    api.listWebsites().then((ws) => {
      if (ws && ws.length > 0) { clearIntendedUrl(); navigate("/app", { replace: true }); }
      else setChecking(false);
    }).catch(() => setChecking(false));
  }, [navigate]);

  const submit = async (e) => {
    e.preventDefault();
    if (!form.url.trim() || !form.business_name.trim()) { setErr("Website URL and Business Name are required."); return; }
    setErr(""); setLoading(true);
    try {
      await api.createWebsite({
        ...form,
        target_topics: topics.split(",").map((s) => s.trim()).filter(Boolean),
        competitors: competitors.split(",").map((s) => s.trim()).filter(Boolean),
      });
      clearIntendedUrl();
      navigate("/app/audit?autostart=1", { replace: true });
    } catch (e2) {
      setErr(e2?.response?.data?.detail || "Could not save. Please try again.");
    } finally { setLoading(false); }
  };

  if (checking) return <div className="flex items-center justify-center py-20"><Loader2 className="h-6 w-6 animate-spin text-[#34E3A6]" /></div>;

  return (
    <div className="max-w-3xl mx-auto">
      <div className="flex items-center gap-2 mb-2"><Sparkles className="h-5 w-5 text-[#34E3A6]" /><span className="text-sm osq-muted">Quick setup — under a minute</span></div>
      <h1 className="text-2xl md:text-3xl font-display font-bold">Your website is ready to be analyzed</h1>
      <p className="osq-muted mt-1">Confirm a few details, then start your free audit.</p>

      <form onSubmit={submit} className="osq-card rounded-2xl p-6 md:p-8 mt-6 grid sm:grid-cols-2 gap-5">
        {REQUIRED.map((f) => (
          <div key={f.k} className={f.full ? "sm:col-span-2" : ""}>
            <label className="block text-sm osq-muted mb-2">{f.label}</label>
            <input className="osq-input" placeholder={f.placeholder} value={form[f.k]} onChange={set(f.k)} data-testid={`onboarding-${f.k}-input`} />
          </div>
        ))}

        <button type="button" onClick={() => setShowOptional((v) => !v)}
          className="sm:col-span-2 flex items-center gap-2 text-sm text-[#34E3A6] mt-1" data-testid="onboarding-toggle-optional">
          <ChevronDown className={`h-4 w-4 transition-transform ${showOptional ? "rotate-180" : ""}`} />
          {showOptional ? "Hide" : "Add"} optional details (audience, goal, topics, competitors)
        </button>

        {showOptional && (
          <>
            <div><label className="block text-sm osq-muted mb-2">Target Audience</label>
              <input className="osq-input" placeholder="Who are your customers?" value={form.target_audience} onChange={set("target_audience")} /></div>
            <div><label className="block text-sm osq-muted mb-2">Primary Goal</label>
              <input className="osq-input" placeholder="Leads / Sales / Signups" value={form.primary_goal} onChange={set("primary_goal")} /></div>
            <div className="sm:col-span-2"><label className="block text-sm osq-muted mb-2">Target Topics (comma-separated)</label>
              <input className="osq-input" placeholder="seo automation, ai marketing" value={topics} onChange={(e) => setTopics(e.target.value)} /></div>
            <div className="sm:col-span-2"><label className="block text-sm osq-muted mb-2">Competitors (comma-separated domains)</label>
              <input className="osq-input" placeholder="competitor1.com, competitor2.com" value={competitors} onChange={(e) => setCompetitors(e.target.value)} /></div>
          </>
        )}

        {err && <p className="sm:col-span-2 text-sm text-red-400">{err}</p>}
        <div className="sm:col-span-2">
          <button type="submit" disabled={loading} className="btn-primary justify-center disabled:opacity-70" data-testid="onboarding-submit-button">
            {loading ? <><Loader2 className="h-4 w-4 animate-spin" /> Saving…</> : <>Start Free Audit <ArrowRight className="h-4 w-4" /></>}
          </button>
        </div>
      </form>
    </div>
  );
};

export default Onboarding;
