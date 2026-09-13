import React, { useState, useEffect } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { Menu, X, Sparkles, ChevronRight } from "lucide-react";
import { NAV_LINKS } from "../mock/mock";

const Navbar = () => {
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    window.addEventListener("scroll", onScroll);
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const handleNav = (to) => {
    setOpen(false);
    if (to.startsWith("/#")) {
      const id = to.slice(2);
      if (location.pathname !== "/") {
        navigate("/");
        setTimeout(() => {
          document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
        }, 120);
      } else {
        document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });
      }
    } else {
      navigate(to);
      window.scrollTo({ top: 0 });
    }
  };

  return (
    <header
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-500 ${
        scrolled ? "py-3" : "py-5"
      }`}
    >
      <div className="container-x">
        <div
          className={`flex items-center justify-between rounded-2xl px-4 md:px-6 transition-all duration-500 ${
            scrolled ? "glass py-2.5" : "py-2"
          }`}
        >
          {/* Logo */}
          <button
            onClick={() => handleNav("/")}
            className="flex items-center gap-2.5 group"
          >
            <span className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#34E3A6] to-[#22D3EE] text-[#04120C] font-bold">
              <Sparkles className="h-5 w-5" />
            </span>
            <span className="text-xl font-display font-bold tracking-tight">
              Grow<span className="gradient-text">matix</span>
            </span>
          </button>

          {/* Desktop nav */}
          <nav className="hidden lg:flex items-center gap-1">
            {NAV_LINKS.map((l) => (
              <button
                key={l.label}
                onClick={() => handleNav(l.to)}
                className="relative px-3 py-2 text-sm font-medium text-slate-300 hover:text-white transition-colors rounded-lg hover:bg-white/5 inline-flex items-center gap-1.5"
              >
                {l.label}
                {l.badge && (
                  <span className="text-[9px] font-bold uppercase tracking-wide px-1.5 py-0.5 rounded-full bg-gradient-to-r from-[#34E3A6] to-[#22D3EE] text-[#04120C]">
                    {l.badge}
                  </span>
                )}
              </button>
            ))}
          </nav>

          {/* CTA */}
          <div className="hidden lg:flex items-center gap-3">
            <button onClick={() => handleNav("/#contact")} className="btn-primary text-sm py-2.5">
              Book Free Audit <ChevronRight className="h-4 w-4" />
            </button>
          </div>

          {/* Mobile toggle */}
          <button
            className="lg:hidden text-white p-2"
            onClick={() => setOpen((v) => !v)}
            aria-label="Toggle menu"
          >
            {open ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
          </button>
        </div>

        {/* Mobile menu */}
        {open && (
          <div className="lg:hidden mt-3 glass rounded-2xl p-4 flex flex-col gap-1 animate-in fade-in slide-in-from-top-2">
            {NAV_LINKS.map((l) => (
              <button
                key={l.label}
                onClick={() => handleNav(l.to)}
                className="text-left px-4 py-3 text-slate-200 hover:text-white hover:bg-white/5 rounded-xl transition-colors inline-flex items-center gap-2"
              >
                {l.label}
                {l.badge && (
                  <span className="text-[9px] font-bold uppercase tracking-wide px-1.5 py-0.5 rounded-full bg-gradient-to-r from-[#34E3A6] to-[#22D3EE] text-[#04120C]">
                    {l.badge}
                  </span>
                )}
              </button>
            ))}
            <button
              onClick={() => handleNav("/#contact")}
              className="btn-primary mt-2 justify-center"
            >
              Book Free Audit
            </button>
          </div>
        )}
      </div>
    </header>
  );
};

export default Navbar;
