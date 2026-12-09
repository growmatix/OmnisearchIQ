import React from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { Sparkles, Phone, Mail, MapPin, ArrowUpRight } from "lucide-react";
import { CONTACT, NAV_LINKS, SOLUTIONS } from "../mock/mock";

const Footer = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const go = (to) => {
    if (to.startsWith("/#")) {
      const id = to.slice(2);
      if (location.pathname !== "/") {
        navigate("/");
        setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: "smooth" }), 120);
      } else {
        document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
      }
    } else {
      navigate(to);
      window.scrollTo({ top: 0 });
    }
  };

  return (
    <footer className="relative overflow-hidden border-t border-white/10 bg-[#080D1B]">
      <div className="glow-blob" style={{ background: "#22D3EE", width: 320, height: 320, bottom: -120, left: "10%", opacity: 0.14 }} />
      <div className="container-x relative z-10 pt-16 pb-8">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-10">
          <div>
            <div className="flex items-center gap-2.5 mb-4">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#34E3A6] to-[#22D3EE] text-[#04120C]">
                <Sparkles className="h-5 w-5" />
              </span>
              <span className="text-xl font-display font-bold">
                Grow<span className="gradient-text">matix</span>
              </span>
            </div>
            <p className="text-slate-400 text-sm leading-relaxed max-w-xs">
              Your AI-powered growth operating system. Research-driven B2B marketing meets autonomous AI workflows.
            </p>
          </div>

          <div>
            <h4 className="text-sm font-semibold text-white mb-4 uppercase tracking-wider">Navigate</h4>
            <ul className="space-y-2.5">
              {NAV_LINKS.map((l) => (
                <li key={l.label}>
                  <button onClick={() => go(l.to)} className="text-slate-400 hover:text-[#34E3A6] text-sm transition-colors">
                    {l.label}
                  </button>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h4 className="text-sm font-semibold text-white mb-4 uppercase tracking-wider">Solutions</h4>
            <ul className="space-y-2.5">
              {SOLUTIONS.map((s) => (
                <li key={s.id}>
                  <button onClick={() => go("/#solutions")} className="text-slate-400 hover:text-[#34E3A6] text-sm transition-colors">
                    {s.badge}
                  </button>
                </li>
              ))}
              <li>
                <button onClick={() => go("/ai-workflows")} className="text-slate-400 hover:text-[#34E3A6] text-sm transition-colors">
                  AI Workflows
                </button>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-sm font-semibold text-white mb-4 uppercase tracking-wider">Get in touch</h4>
            <ul className="space-y-3">
              <li>
                <a href={`tel:${CONTACT.phone1.replace(/\s|-/g, "")}`} className="flex items-start gap-3 text-slate-400 hover:text-white text-sm transition-colors">
                  <Phone className="h-4 w-4 mt-0.5 text-[#34E3A6]" /> {CONTACT.phone1}
                </a>
              </li>
              <li>
                <a href={`mailto:${CONTACT.email}`} className="flex items-start gap-3 text-slate-400 hover:text-white text-sm transition-colors">
                  <Mail className="h-4 w-4 mt-0.5 text-[#34E3A6]" /> {CONTACT.email}
                </a>
              </li>
              <li className="flex items-start gap-3 text-slate-400 text-sm">
                <MapPin className="h-4 w-4 mt-0.5 text-[#34E3A6]" /> {CONTACT.address}
              </li>
            </ul>
            <a
              href={CONTACT.whatsapp}
              target="_blank"
              rel="noreferrer"
              className="btn-ghost mt-5 text-sm py-2.5"
            >
              WhatsApp us <ArrowUpRight className="h-4 w-4" />
            </a>
          </div>
        </div>

        <div className="mt-14 pt-6 border-t border-white/10 flex flex-col md:flex-row items-center justify-between gap-4">
          <p className="text-slate-500 text-sm">© {new Date().getFullYear()} Growmatix Digital. All rights reserved.</p>
          <p className="text-slate-600 text-xs">Crafted with AI-first strategy · New Delhi, India</p>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
