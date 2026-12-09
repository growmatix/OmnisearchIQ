import React, { useState, useEffect, useRef } from "react";
import { NavLink, useNavigate, Outlet } from "react-router-dom";
import {
  LayoutDashboard, Search, Target, FileText, Users, TrendingUp, Download,
  Sparkles, LogOut, Menu, Shield, Sun, Moon, Monitor, Beaker, Bell, ChevronDown,
  CheckCheck, Settings, Globe, CreditCard, ShieldCheck, CheckCircle2, Info,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { api } from "../lib/api";

const NAV = [
  { to: "/app", label: "Dashboard", icon: LayoutDashboard, end: true, desc: "Your search performance at a glance" },
  { to: "/app/audit", label: "Website Audit", icon: Search, desc: "Find SEO, AEO, GEO and website issues" },
  { to: "/app/content-strategy", label: "Content Strategy", icon: FileText, desc: "Discover what to improve and create" },
  { to: "/app/competitors", label: "Competitor Research", icon: Users, desc: "Compare your website with competitors" },
  { to: "/app/seo-strategy", label: "SEO Strategy", icon: Target, desc: "Get your prioritized growth plan" },
  { to: "/app/progress", label: "Progress", icon: TrendingUp, desc: "See what improved between audits" },
  { to: "/app/reports", label: "Reports", icon: Download, desc: "Download and share your analysis" },
];

const initials = (name = "") => name.trim().split(/\s+/).slice(0, 2).map((w) => w[0]).join("").toUpperCase() || "?";

const relTime = (iso) => {
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (isNaN(s)) return "";
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
};

const NOTIF_ICON = { ANALYSIS: CheckCircle2, PLAN: CreditCard, ACCOUNT: CreditCard, SECURITY: ShieldCheck, PRODUCT: Sparkles };

const ThemeSwitch = () => {
  const { mode, setMode } = useTheme();
  const opts = [{ m: "light", icon: Sun }, { m: "dark", icon: Moon }, { m: "system", icon: Monitor }];
  return (
    <div className="flex items-center gap-1 rounded-full osq-card p-1" data-testid="theme-switch">
      {opts.map(({ m, icon: I }) => (
        <button key={m} onClick={() => setMode(m)} aria-label={`Theme: ${m}`}
          className={`h-7 w-7 flex items-center justify-center rounded-full transition-colors ${mode === m ? "bg-[#3D74F5] text-[#FFFFFF]" : "osq-muted hover:text-[#7AA2FF]"}`}>
          <I className="h-4 w-4" />
        </button>
      ))}
    </div>
  );
};

const NotificationBell = () => {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState([]);
  const [unread, setUnread] = useState(0);
  const [filter, setFilter] = useState("all");
  const navigate = useNavigate();

  const loadCount = async () => { try { const r = await api.notificationsUnread(); setUnread(r.unread || 0); } catch { /* noop */ } };
  const loadList = async () => { try { setItems(await api.notifications(filter)); } catch { /* noop */ } };

  useEffect(() => { loadCount(); const t = setInterval(loadCount, 45000); return () => clearInterval(t); }, []);
  useEffect(() => { if (open) loadList(); }, [open, filter]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggleRead = async (n, e) => {
    e.stopPropagation();
    const next = n.status === "UNREAD" ? "READ" : "UNREAD";
    try { await api.setNotificationStatus(n.id, next); } catch { /* noop */ }
    loadList(); loadCount();
  };
  const openItem = async (n) => {
    if (n.status === "UNREAD") { try { await api.setNotificationStatus(n.id, "READ"); } catch { /* noop */ } }
    setOpen(false); loadCount();
    if (n.action_url) navigate(n.action_url);
  };
  const markAll = async () => { try { await api.markAllNotificationsRead(); } catch { /* noop */ } loadList(); loadCount(); };

  return (
    <div className="relative">
      <button onClick={() => setOpen((o) => !o)} aria-label={`Notifications${unread ? `, ${unread} unread` : ""}`} data-testid="notification-bell"
        className="relative h-9 w-9 flex items-center justify-center rounded-full osq-card osq-muted hover:text-[#7AA2FF] transition-colors">
        <Bell className="h-4 w-4" />
        {unread > 0 && (
          <span data-testid="notification-badge" aria-hidden="true"
            className="absolute -top-0.5 -right-0.5 min-w-[16px] h-4 px-1 rounded-full bg-[#3D74F5] text-[#FFFFFF] text-[10px] font-bold flex items-center justify-center">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>
      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute right-0 mt-2 w-[340px] max-w-[92vw] osq-surface rounded-2xl shadow-2xl border z-50 overflow-hidden"
            style={{ borderColor: "var(--osq-border)" }} data-testid="notification-panel" role="dialog" aria-label="Notifications">
            <div className="flex items-center justify-between px-4 py-3 border-b" style={{ borderColor: "var(--osq-border)" }}>
              <p className="font-display font-bold">Notifications</p>
              <button onClick={markAll} className="text-xs osq-muted hover:text-[#7AA2FF] flex items-center gap-1" data-testid="mark-all-read-btn"><CheckCheck className="h-3.5 w-3.5" /> Mark all as read</button>
            </div>
            <div className="flex gap-1 px-3 py-2 border-b" style={{ borderColor: "var(--osq-border)" }}>
              {["all", "unread"].map((f) => (
                <button key={f} onClick={() => setFilter(f)} data-testid={`notif-filter-${f}`}
                  className={`text-xs px-3 py-1 rounded-full capitalize ${filter === f ? "bg-[#3D74F5] text-[#FFFFFF]" : "osq-muted hover:text-white"}`}>{f}</button>
              ))}
            </div>
            <div className="max-h-[400px] overflow-y-auto">
              {items.length === 0 ? (
                <div className="px-6 py-12 text-center" data-testid="notification-empty">
                  <Bell className="h-7 w-7 mx-auto mb-3 osq-muted opacity-60" />
                  <p className="font-medium text-sm">You're all caught up.</p>
                  <p className="osq-muted text-xs mt-1">Updates about your analyses, reports and account will appear here.</p>
                </div>
              ) : items.map((n) => {
                const I = NOTIF_ICON[n.category] || Info;
                return (
                  <button key={n.id} onClick={() => openItem(n)} data-testid="notification-item"
                    className={`w-full text-left px-4 py-3 flex gap-3 border-b hover:bg-white/5 transition-colors ${n.status === "UNREAD" ? "bg-[#3D74F5]/[0.06]" : ""}`}
                    style={{ borderColor: "var(--osq-border)" }}>
                    <span className={`shrink-0 h-8 w-8 rounded-full flex items-center justify-center ${n.status === "UNREAD" ? "bg-[#3D74F5]/15 text-[#7AA2FF]" : "osq-card osq-muted"}`}><I className="h-4 w-4" /></span>
                    <span className="min-w-0 flex-1">
                      <span className="flex items-center gap-2">
                        {n.status === "UNREAD" && <span className="h-2 w-2 rounded-full bg-[#3D74F5] shrink-0" aria-label="unread" />}
                        <span className="text-sm font-semibold truncate">{n.title}</span>
                      </span>
                      <span className="block text-xs osq-muted mt-0.5 line-clamp-2">{n.message}</span>
                      <span className="flex items-center justify-between mt-1">
                        <span className="text-[11px] osq-muted">{relTime(n.created_at)}</span>
                        <span className="flex items-center gap-2">
                          {n.action_label && <span className="text-[11px] text-[#7AA2FF] font-medium">{n.action_label}</span>}
                          <span onClick={(e) => toggleRead(n, e)} className="text-[11px] osq-muted hover:text-white" data-testid="toggle-read-btn">{n.status === "UNREAD" ? "Mark read" : "Mark unread"}</span>
                        </span>
                      </span>
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        </>
      )}
    </div>
  );
};

const AccountMenu = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const go = (path) => { setOpen(false); navigate(path); };
  const doLogout = () => { setOpen(false); logout(); navigate("/login"); };
  const isAdmin = user?.role === "admin";
  const company = user?.company || user?.company_name || user?.business_name;

  const item = (Icon, label, onClick, testid) => (
    <button onClick={onClick} data-testid={testid} className="w-full flex items-center gap-3 px-4 py-2.5 text-sm hover:bg-white/5 transition-colors text-left">
      <Icon className="h-4 w-4 osq-muted" /> {label}
    </button>
  );

  return (
    <div className="relative">
      <button onClick={() => setOpen((o) => !o)} data-testid="account-menu-trigger"
        className="flex items-center gap-2 rounded-full osq-card pl-1 pr-2 py-1 hover:border-[#3D74F5]/40 transition-colors">
        <span className="h-7 w-7 flex items-center justify-center rounded-full bg-[#3D74F5]/15 text-[#7AA2FF] font-semibold text-xs" data-testid="account-avatar">{initials(user?.name)}</span>
        <span className="hidden md:block text-sm font-medium max-w-[120px] truncate">{user?.name}</span>
        <ChevronDown className="h-4 w-4 osq-muted" />
      </button>
      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute right-0 mt-2 w-[260px] osq-surface rounded-2xl shadow-2xl border z-50 overflow-hidden"
            style={{ borderColor: "var(--osq-border)" }} data-testid="account-dropdown" role="menu">
            <div className="px-4 py-4 border-b flex items-center gap-3" style={{ borderColor: "var(--osq-border)" }}>
              <span className="h-10 w-10 flex items-center justify-center rounded-full bg-[#3D74F5]/15 text-[#7AA2FF] font-semibold">{initials(user?.name)}</span>
              <div className="min-w-0">
                <p className="text-sm font-semibold truncate" data-testid="account-name">{user?.name}</p>
                {company && <p className="text-xs osq-muted truncate" data-testid="account-company">{company}</p>}
                <p className="text-xs osq-muted truncate" data-testid="account-email">{user?.email}</p>
              </div>
            </div>
            <div className="py-1">
              {item(Settings, "Account Settings", () => go("/app/account"), "menu-account-settings")}
              {item(Globe, "Websites", () => go("/app/account#websites"), "menu-websites")}
              {item(CreditCard, "Plan & Billing", () => go("/app/account#billing"), "menu-billing")}
              {item(ShieldCheck, "Security", () => go("/app/account#security"), "menu-security")}
              {isAdmin && <div className="my-1 border-t" style={{ borderColor: "var(--osq-border)" }} />}
              {isAdmin && item(Beaker, "Evidence Inspector", () => go("/app/evidence"), "menu-evidence")}
              {isAdmin && item(Shield, "Admin", () => go("/admin"), "menu-admin")}
            </div>
            <div className="border-t py-1" style={{ borderColor: "var(--osq-border)" }}>
              <button onClick={doLogout} data-testid="menu-logout" className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-red-400 hover:bg-red-500/10 transition-colors text-left">
                <LogOut className="h-4 w-4" /> Log Out
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

const AppShell = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  const SidebarInner = () => (
    <div className="flex flex-col h-full">
      <button onClick={() => navigate("/app")} className="flex items-center gap-2.5 px-5 py-5">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#3D74F5] to-[#00D5F4] text-[#FFFFFF]">
          <Sparkles className="h-5 w-5" />
        </span>
        <span className="font-display font-bold text-lg">OmniSearch<span className="gradient-text">IQ</span></span>
      </button>
      <nav className="flex-1 px-3 space-y-1 overflow-y-auto pb-4">
        {NAV.map(({ to, label, icon: I, end, desc }) => (
          <NavLink key={to} to={to} end={end} onClick={() => setOpen(false)} title={desc}
            className={({ isActive }) => `flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-colors ${isActive ? "bg-[#3D74F5]/12 text-[#7AA2FF] border border-[#3D74F5]/25" : "osq-muted hover:text-[#7AA2FF] hover:bg-white/5"}`}>
            <I className="h-4 w-4" /> {label}
          </NavLink>
        ))}
      </nav>
    </div>
  );

  return (
    <div className="flex min-h-screen overflow-x-hidden lg:h-screen lg:overflow-hidden">
      <aside className="hidden lg:flex w-64 shrink-0 osq-surface flex-col lg:h-screen">{SidebarInner()}</aside>

      {open && (
        <div className="lg:hidden fixed inset-0 z-50 flex">
          <div className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
          <aside className="relative w-64 osq-surface h-full overflow-y-auto">{SidebarInner()}</aside>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0 lg:h-screen">
        <header className="h-16 shrink-0 osq-surface flex items-center justify-between px-4 lg:px-8 sticky top-0 z-40">
          <div className="flex items-center gap-3">
            <button className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu className="h-6 w-6" /></button>
            <div className="hidden lg:block text-sm osq-muted">Search Intelligence for the AI Era</div>
          </div>
          <div className="flex items-center gap-2 sm:gap-3">
            <div className="hidden sm:block"><ThemeSwitch /></div>
            <NotificationBell />
            <AccountMenu />
          </div>
        </header>
        <main className="flex-1 p-4 lg:p-8 overflow-x-hidden lg:min-h-0 lg:overflow-y-auto"><Outlet /></main>
      </div>
    </div>
  );
};

export default AppShell;
