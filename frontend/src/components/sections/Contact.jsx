import React, { useState } from "react";
import axios from "axios";
import { Phone, Mail, MapPin, Send, CheckCircle2, MessageSquare, Loader2 } from "lucide-react";
import { CONTACT } from "../../mock/mock";
import { Reveal } from "../../lib/helpers";
import { useToast } from "../../hooks/use-toast";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const Contact = () => {
  const { toast } = useToast();
  const [form, setForm] = useState({ name: "", email: "", company: "", service: "AEO / GEO", message: "" });
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    if (!form.name || !form.email) {
      toast({ title: "Please fill required fields", description: "Name and email are required." });
      return;
    }
    try {
      setLoading(true);
      await axios.post(`${API}/leads`, form);
      setSent(true);
      toast({ title: "Request received!", description: "Our AI squad will reach out within 24 hours." });
      setForm({ name: "", email: "", company: "", service: "AEO / GEO", message: "" });
      setTimeout(() => setSent(false), 4000);
    } catch (err) {
      toast({ title: "Something went wrong", description: "Please try again or email info@growmatix.in." });
    } finally {
      setLoading(false);
    }
  };

  const services = ["AEO / GEO", "OTT / CTV Ads", "Meta Ads", "AI Workflows", "SEO", "Full-funnel"];

  return (
    <section id="contact" className="relative section-pad overflow-hidden">
      <div className="glow-blob" style={{ background: "#3D74F5", width: 420, height: 420, bottom: -100, right: -80, opacity: 0.14 }} />
      <div className="container-x relative z-10">
        <div className="grid lg:grid-cols-12 gap-10">
          {/* Left info */}
          <Reveal className="lg:col-span-5">
            <span className="chip">Let's talk</span>
            <h2 className="mt-5 text-3xl md:text-5xl font-bold">
              Book your free <span className="gradient-text">AI growth audit</span>
            </h2>
            <p className="mt-4 text-slate-400 text-lg leading-relaxed">
              Tell us about your goals. We'll map an AI-powered plan tailored to your business — no obligation.
            </p>

            <div className="mt-8 space-y-4">
              <a href={`tel:${CONTACT.phone1.replace(/\s|-/g, "")}`} className="glass glass-hover rounded-2xl p-5 flex items-center gap-4">
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#3D74F5]/15"><Phone className="h-5 w-5 text-[#7AA2FF]" /></span>
                <div><p className="text-xs text-slate-500 uppercase tracking-wider">Call us</p><p className="font-medium text-white">{CONTACT.phone1}</p></div>
              </a>
              <a href={`mailto:${CONTACT.email}`} className="glass glass-hover rounded-2xl p-5 flex items-center gap-4">
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#3D74F5]/15"><Mail className="h-5 w-5 text-[#7AA2FF]" /></span>
                <div><p className="text-xs text-slate-500 uppercase tracking-wider">Email</p><p className="font-medium text-white">{CONTACT.email}</p></div>
              </a>
              <div className="glass rounded-2xl p-5 flex items-center gap-4">
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#3D74F5]/15"><MapPin className="h-5 w-5 text-[#7AA2FF]" /></span>
                <div><p className="text-xs text-slate-500 uppercase tracking-wider">Visit</p><p className="font-medium text-white text-sm">{CONTACT.address}</p></div>
              </div>
              <a href={CONTACT.whatsapp} target="_blank" rel="noreferrer" className="btn-ghost w-full justify-center">
                <MessageSquare className="h-4 w-4" /> Chat on WhatsApp
              </a>
            </div>
          </Reveal>

          {/* Form */}
          <Reveal delay={120} className="lg:col-span-7">
            <form onSubmit={submit} className="glass rounded-3xl p-7 md:p-10">
              <div className="grid sm:grid-cols-2 gap-5">
                <Field label="Full name *" value={form.name} onChange={set("name")} placeholder="Jane Cooper" />
                <Field label="Work email *" type="email" value={form.email} onChange={set("email")} placeholder="jane@company.com" />
                <Field label="Company" value={form.company} onChange={set("company")} placeholder="Acme Inc." />
                <div>
                  <label className="block text-sm text-slate-400 mb-2">Interested in</label>
                  <select
                    value={form.service}
                    onChange={set("service")}
                    className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white focus:outline-none focus:border-[#3D74F5]/50 transition-colors"
                  >
                    {services.map((s) => (
                      <option key={s} value={s} className="bg-[#0D1A33]">{s}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="mt-5">
                <label className="block text-sm text-slate-400 mb-2">How can we help?</label>
                <textarea
                  value={form.message}
                  onChange={set("message")}
                  rows={4}
                  placeholder="Tell us about your growth goals..."
                  className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-600 focus:outline-none focus:border-[#3D74F5]/50 transition-colors resize-none"
                />
              </div>
              <button type="submit" disabled={loading} className="btn-primary mt-6 w-full sm:w-auto justify-center disabled:opacity-70">
                {loading ? (<><Loader2 className="h-4 w-4 animate-spin" /> Sending…</>) : sent ? (<><CheckCircle2 className="h-4 w-4" /> Sent!</>) : (<>Get my free audit <Send className="h-4 w-4" /></>)}
              </button>
              <p className="mt-4 text-xs text-slate-500">
                We respect your privacy. Your details go straight to our growth team.
              </p>
            </form>
          </Reveal>
        </div>
      </div>
    </section>
  );
};

const Field = ({ label, type = "text", value, onChange, placeholder }) => (
  <div>
    <label className="block text-sm text-slate-400 mb-2">{label}</label>
    <input
      type={type}
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-600 focus:outline-none focus:border-[#3D74F5]/50 transition-colors"
    />
  </div>
);

export default Contact;
