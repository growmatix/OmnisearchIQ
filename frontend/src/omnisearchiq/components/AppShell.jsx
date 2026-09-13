import React, { useState } from "react";
import { NavLink, useNavigate, Outlet } from "react-router-dom";
import {
  LayoutDashboard, Search, Brain, Target, FileText, Users, TrendingUp,
  Download, User as UserIcon, Sparkles, LogOut, Menu, X, Shield, Sun, Moon, Monitor, Beaker,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

const NAV = [
  { to: "/app", label: "Dashboard", icon: LayoutDashboard, end: true, desc: "Your search performance at a glance" },
  { to: "/app/audit", label: "Website Audit", icon: Search, desc: "Find SEO, AEO, GEO and website issues" },
  { to: "/app/content-strategy", label: "Content Strategy", icon: FileText, desc: "Discover what to improve and create" },
  { to: "/app/competitors", label: "Competitor Research", icon: Users, desc: "Compare your website with competitors" },
  { to: "/app/seo-strategy", label: "SEO Strategy", icon: Target, desc: "Get your prioritized growth plan" },
  { to: "/app/progress", label: "Progress", icon: TrendingUp, desc: "See what improved between audits" },
  { to: "/app/reports", label: "Reports", icon: Download, desc: "Download and share your analysis" },
];

const ThemeSwitch = () => {
  const { mode, setMode } = useTheme();
  const opts = [
    { m: "light", icon: Sun }, { m: "dark", icon: Moon }, { m: "system", icon: Monitor },
  ];
  return (
    <div className="flex items-center gap-1 rounded-full osq-card p-1">
      {opts.map(({ m, icon: I }) => (
        <button key={m} onClick={() => setMode(m)} aria-label={m}
          className={`h-7 w-7 flex items-center justify-center rounded-full transition-colors ${mode === m ? "bg-[#34E3A6] text-[#04120C]" : "osq-muted hover:text-[#34E3A6]"}`}>
          <I className="h-4 w-4" />
        </button>
      ))}
    </div>
  );
};

const AppShell = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  const doLogout = () => { logout(); navigate("/login"); };

  const SidebarInner = () => (
    <div className="flex flex-col h-full">
      <button onClick={() => navigate("/app")} className="flex items-center gap-2.5 px-5 py-5">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#34E3A6] to-[#22D3EE] text-[#04120C]">
          <Sparkles className="h-5 w-5" />
        </span>
        <span className="font-display font-bold text-lg">OmniSearch<span className="gradient-text">IQ</span></span>
      </button>
      <nav className="flex-1 px-3 space-y-1 overflow-y-auto">
        {NAV.map(({ to, label, icon: I, end, desc }) => (
          <NavLink key={to} to={to} end={end} onClick={() => setOpen(false)} title={desc}
            className={({ isActive }) => `flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-colors ${isActive ? "bg-[#34E3A6]/12 text-[#34E3A6] border border-[#34E3A6]/25" : "osq-muted hover:text-[#34E3A6] hover:bg-white/5"}`}>
            <I className="h-4 w-4" /> {label}
          </NavLink>
        ))}
        {user?.role === "admin" && (
          <NavLink to="/app/evidence" onClick={() => setOpen(false)} title="V2 crawler evidence (admin/debug)"
            className={({ isActive }) => `flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-colors ${isActive ? "bg-[#8B7DFF]/15 text-[#8B7DFF] border border-[#8B7DFF]/30" : "osq-muted hover:text-[#8B7DFF] hover:bg-white/5"}`}>
            <Beaker className="h-4 w-4" /> Evidence Inspector
          </NavLink>
        )}
        {user?.role === "admin" && (
          <NavLink to="/admin" onClick={() => setOpen(false)}
            className={({ isActive }) => `flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-colors ${isActive ? "bg-[#8B7DFF]/15 text-[#8B7DFF] border border-[#8B7DFF]/30" : "osq-muted hover:text-[#8B7DFF] hover:bg-white/5"}`}>
            <Shield className="h-4 w-4" /> Admin
          </NavLink>
        )}
      </nav>
      <div className="p-3 border-t" style={{ borderColor: "var(--osq-border)" }}>
        <div className="flex items-center gap-3 px-2 py-2">
          <button onClick={() => { navigate("/app/account"); setOpen(false); }} className="flex items-center gap-3 min-w-0 flex-1 text-left" title="Account & settings">
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#34E3A6]/15 text-[#34E3A6] font-semibold">
              {(user?.name || "?").charAt(0).toUpperCase()}
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-medium truncate">{user?.name}</p>
              <p className="text-xs osq-muted truncate">{user?.access_tier === "full" ? "Full Access" : "Free"}</p>
            </div>
          </button>
          <button onClick={doLogout} className="osq-muted hover:text-red-400" aria-label="Log out"><LogOut className="h-4 w-4" /></button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex">
      {/* Desktop sidebar */}
      <aside className="hidden lg:flex w-64 shrink-0 osq-surface flex-col">{SidebarInner()}</aside>

      {/* Mobile sidebar */}
      {open && (
        <div className="lg:hidden fixed inset-0 z-50 flex">
          <div className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
          <aside className="relative w-64 osq-surface">{SidebarInner()}</aside>
        </div>
      )}

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 osq-surface flex items-center justify-between px-4 lg:px-8 sticky top-0 z-40">
          <button className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu className="h-6 w-6" /></button>
          <div className="hidden lg:block text-sm osq-muted">Search Intelligence for the AI Era</div>
          <div className="flex items-center gap-3">
            <ThemeSwitch />
            <a href="/" className="text-sm osq-muted hover:text-[#34E3A6]">← Site</a>
          </div>
        </header>
        <main className="flex-1 p-4 lg:p-8 overflow-y-auto"><Outlet /></main>
      </div>
    </div>
  );
};

export default AppShell;
