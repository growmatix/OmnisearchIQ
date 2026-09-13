import React from "react";
import { useNavigate } from "react-router-dom";

// Reusable sticky sub-navigation for feature areas.
export const SubNav = ({ tabs, active, onChange }) => (
  <div className="flex gap-1 overflow-x-auto osq-surface rounded-xl p-1 mb-6 sticky top-16 z-30">
    {tabs.map((t) => (
      <button key={t} onClick={() => onChange(t)}
        className={`whitespace-nowrap px-4 py-2 rounded-lg text-sm font-medium transition-colors ${active === t ? "bg-[#34E3A6]/12 text-[#34E3A6]" : "osq-muted hover:text-[#34E3A6] hover:bg-white/5"}`}>
        {t}
      </button>
    ))}
  </div>
);

// Plain-language help tooltip (dismissable inline definition on hover/focus).
export const Tip = ({ text }) => (
  <span className="relative group inline-flex align-middle ml-1">
    <span className="h-4 w-4 rounded-full border border-current osq-muted text-[10px] flex items-center justify-center cursor-help">?</span>
    <span className="pointer-events-none absolute left-1/2 -translate-x-1/2 bottom-full mb-2 w-56 rounded-lg bg-[#0B1120] border border-white/10 p-2 text-xs text-slate-300 opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity z-50 shadow-xl">
      {text}
    </span>
  </span>
);

export const FutureState = ({ title, description }) => (
  <div className="osq-card rounded-2xl p-10 md:p-14 text-center flex flex-col items-center">
    <h3 className="text-lg font-display font-bold">{title}</h3>
    <p className="mt-2 osq-muted max-w-md text-sm">{description}</p>
    <span className="mt-4 text-xs uppercase tracking-wide px-3 py-1 rounded-full bg-[#8B7DFF]/15 text-[#8B7DFF] border border-[#8B7DFF]/30">
      Unlocks with search intelligence analysis
    </span>
  </div>
);
