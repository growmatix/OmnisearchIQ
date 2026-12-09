import React, { useEffect, useState } from "react";
import { Loader2, Save, Shield } from "lucide-react";
import { api } from "../lib/api";
import { PageHeader } from "../components/EmptyState";

const NUM_FIELDS = [
  ["free_crawl_pages", "Free crawl pages"],
  ["full_crawl_pages", "Full crawl pages"],
  ["recrawl_interval_days", "Re-crawl interval (days)"],
  ["competitor_limit", "Competitor limit"],
  ["competitor_crawl_pages", "Competitor crawl pages"],
  ["max_websites_free", "Max websites (Free)"],
  ["max_websites_full", "Max websites (Full)"],
];

const Admin = () => {
  const [cfg, setCfg] = useState(null);
  const [users, setUsers] = useState([]);
  const [sites, setSites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  const load = async () => {
    const [c, u, s] = await Promise.all([api.adminConfig(), api.adminUsers(), api.adminWebsites()]);
    setCfg(c); setUsers(u); setSites(s); setLoading(false);
  };
  useEffect(() => { load().catch(() => setLoading(false)); }, []);

  const setNum = (k) => (e) => setCfg((c) => ({ ...c, [k]: parseInt(e.target.value || "0", 10) }));
  const setFeature = (k) => (e) => setCfg((c) => ({ ...c, features: { ...c.features, [k]: e.target.checked } }));

  const save = async () => {
    setSaving(true); setMsg("");
    try {
      const payload = { ...NUM_FIELDS.reduce((a, [k]) => ({ ...a, [k]: cfg[k] }), {}), maintenance_mode: cfg.maintenance_mode, features: cfg.features };
      const updated = await api.adminUpdateConfig(payload);
      setCfg(updated); setMsg("Saved");
      setTimeout(() => setMsg(""), 2500);
    } catch (e) { setMsg("Save failed"); } finally { setSaving(false); }
  };

  if (loading || !cfg) return <div className="flex items-center justify-center py-20"><Loader2 className="h-6 w-6 animate-spin text-[#8256F5]" /></div>;

  return (
    <div>
      <PageHeader title={<span className="flex items-center gap-2"><Shield className="h-6 w-6 text-[#8256F5]" /> Admin</span>} subtitle="Platform limits, features, users & websites"
        right={<button onClick={save} disabled={saving} className="btn-primary text-sm disabled:opacity-70" data-testid="admin-save-config">{saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} {msg || "Save config"}</button>} />

      <div className="osq-card rounded-2xl p-6 mb-6">
        <p className="font-semibold mb-4">Crawl & plan limits</p>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {NUM_FIELDS.map(([k, label]) => (
            <div key={k}>
              <label className="block text-sm osq-muted mb-1">{label}</label>
              <input type="number" className="osq-input" value={cfg[k]} onChange={setNum(k)} data-testid={`admin-${k}`} />
            </div>
          ))}
        </div>
        <div className="mt-5 flex flex-wrap gap-5">
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={!!cfg.maintenance_mode} onChange={(e) => setCfg((c) => ({ ...c, maintenance_mode: e.target.checked }))} data-testid="admin-maintenance" />
            Maintenance mode
          </label>
          {Object.keys(cfg.features || {}).map((f) => (
            <label key={f} className="flex items-center gap-2 text-sm capitalize">
              <input type="checkbox" checked={!!cfg.features[f]} onChange={setFeature(f)} /> {f.replace(/_/g, " ")}
            </label>
          ))}
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="osq-card rounded-2xl p-6">
          <p className="font-semibold mb-4">Users ({users.length})</p>
          <div className="space-y-2 max-h-80 overflow-y-auto">
            {users.map((u) => (
              <div key={u.id} className="flex items-center justify-between text-sm py-2 border-b" style={{ borderColor: "var(--osq-border)" }}>
                <div className="min-w-0"><p className="font-medium truncate">{u.name}</p><p className="osq-muted truncate">{u.email}</p></div>
                <div className="flex gap-2 shrink-0">
                  <span className="text-xs px-2 py-0.5 rounded-full bg-white/5">{u.role}</span>
                  <span className="text-xs px-2 py-0.5 rounded-full bg-[#00D5F4]/12 text-[#00D5F4]">{u.access_tier}</span>
                </div>
              </div>
            ))}
            {users.length === 0 && <p className="osq-muted text-sm">No users yet.</p>}
          </div>
        </div>
        <div className="osq-card rounded-2xl p-6">
          <p className="font-semibold mb-4">Websites ({sites.length})</p>
          <div className="space-y-2 max-h-80 overflow-y-auto">
            {sites.map((s) => (
              <div key={s.id} className="text-sm py-2 border-b" style={{ borderColor: "var(--osq-border)" }}>
                <p className="font-medium truncate">{s.business_name}</p><p className="osq-muted truncate">{s.url}</p>
              </div>
            ))}
            {sites.length === 0 && <p className="osq-muted text-sm">No websites yet.</p>}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Admin;
