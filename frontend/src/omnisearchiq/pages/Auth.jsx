import React, { useState } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { Sparkles, Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { getIntendedUrl } from "../lib/api";

const AuthLayout = ({ title, subtitle, children, footer }) => (
  <div className="min-h-screen flex items-center justify-center bg-[#060A16] p-4">
    <div className="absolute inset-0 grid-bg" />
    <div className="glow-blob" style={{ background: "#34E3A6", width: 380, height: 380, top: -120, left: -60 }} />
    <div className="relative z-10 w-full max-w-md">
      <Link to="/" className="flex items-center justify-center gap-2.5 mb-8">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#34E3A6] to-[#22D3EE] text-[#04120C]"><Sparkles className="h-5 w-5" /></span>
        <span className="font-display font-bold text-xl text-white">OmniSearch<span className="gradient-text">IQ</span></span>
      </Link>
      <div className="glass rounded-3xl p-8">
        <h1 className="text-2xl font-display font-bold text-white text-center">{title}</h1>
        <p className="text-slate-400 text-center mt-2 text-sm">{subtitle}</p>
        <div className="mt-6">{children}</div>
      </div>
      <div className="text-center mt-6 text-sm text-slate-400">{footer}</div>
    </div>
  </div>
);

export const Login = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: "", password: "" });
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    setErr(""); setLoading(true);
    try {
      await login(form.email, form.password);
      const dest = getIntendedUrl() ? "/app/onboarding" : (location.state?.from?.pathname || "/app");
      navigate(dest, { replace: true });
    } catch (e2) {
      setErr(e2?.response?.data?.detail || "Login failed. Please try again.");
    } finally { setLoading(false); }
  };

  return (
    <AuthLayout title="Welcome back" subtitle="Sign in to your OmniSearchIQ workspace"
      footer={<>New here? <Link to="/signup" className="text-[#34E3A6] font-medium">Create a free account</Link></>}>
      <form onSubmit={submit} className="space-y-4">
        <input data-testid="login-email-input" type="email" placeholder="Email" value={form.email} onChange={set("email")}
          className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#34E3A6]/50" />
        <input data-testid="login-password-input" type="password" placeholder="Password" value={form.password} onChange={set("password")}
          className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#34E3A6]/50" />
        {err && <p className="text-sm text-red-400">{err}</p>}
        <button data-testid="login-submit-button" type="submit" disabled={loading} className="btn-primary w-full justify-center disabled:opacity-70">
          {loading ? <><Loader2 className="h-4 w-4 animate-spin" /> Signing in…</> : "Sign in"}
        </button>
      </form>
    </AuthLayout>
  );
};

export const Signup = () => {
  const { signup } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    setErr(""); setLoading(true);
    try {
      await signup(form.name, form.email, form.password);
      navigate("/app/onboarding", { replace: true });
    } catch (e2) {
      setErr(e2?.response?.data?.detail || "Signup failed. Please try again.");
    } finally { setLoading(false); }
  };

  return (
    <AuthLayout title="Start free" subtitle="One website · real Search Presence Score · no credit card"
      footer={<>Already have an account? <Link to="/login" className="text-[#34E3A6] font-medium">Sign in</Link></>}>
      <form onSubmit={submit} className="space-y-4">
        <input data-testid="register-name-input" placeholder="Full name" value={form.name} onChange={set("name")}
          className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#34E3A6]/50" />
        <input data-testid="register-email-input" type="email" placeholder="Work email" value={form.email} onChange={set("email")}
          className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#34E3A6]/50" />
        <input data-testid="register-password-input" type="password" placeholder="Password (min 6 chars)" value={form.password} onChange={set("password")}
          className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#34E3A6]/50" />
        {err && <p className="text-sm text-red-400">{err}</p>}
        <button data-testid="register-submit-button" type="submit" disabled={loading} className="btn-primary w-full justify-center disabled:opacity-70">
          {loading ? <><Loader2 className="h-4 w-4 animate-spin" /> Creating…</> : "Create free account"}
        </button>
      </form>
    </AuthLayout>
  );
};
