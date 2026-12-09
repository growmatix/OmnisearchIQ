import React, { useEffect, useState } from "react";
import { Link, useNavigate, useLocation, useSearchParams } from "react-router-dom";
import { Sparkles, Loader2, Eye, EyeOff, CheckCircle2, XCircle, MailCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { getIntendedUrl, api } from "../lib/api";

const AuthLayout = ({ title, subtitle, children, footer }) => (
  <div className="min-h-screen flex items-center justify-center bg-[#081225] p-4">
    <div className="absolute inset-0 grid-bg" />
    <div className="glow-blob" style={{ background: "#00D5F4", width: 380, height: 380, top: -120, left: -60 }} />
    <div className="relative z-10 w-full max-w-md">
      <Link to="/" className="flex items-center justify-center gap-2.5 mb-8">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#00D5F4] to-[#8256F5] text-[#081225]"><Sparkles className="h-5 w-5" /></span>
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
      footer={<>New here? <Link to="/signup" className="text-[#00D5F4] font-medium">Create a free account</Link></>}>
      <form onSubmit={submit} className="space-y-4">
        <input data-testid="login-email-input" type="email" placeholder="Email" value={form.email} onChange={set("email")}
          className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#00D5F4]/50" />
        <input data-testid="login-password-input" type="password" placeholder="Password" value={form.password} onChange={set("password")}
          className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#00D5F4]/50" />
        <div className="flex justify-end -mt-1">
          <Link to="/forgot-password" data-testid="forgot-password-link" className="text-xs text-slate-400 hover:text-[#00D5F4] transition-colors">Forgot password?</Link>
        </div>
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
      footer={<>Already have an account? <Link to="/login" className="text-[#00D5F4] font-medium">Sign in</Link></>}>
      <form onSubmit={submit} className="space-y-4">
        <input data-testid="register-name-input" placeholder="Full name" value={form.name} onChange={set("name")}
          className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#00D5F4]/50" />
        <input data-testid="register-email-input" type="email" placeholder="Work email" value={form.email} onChange={set("email")}
          className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#00D5F4]/50" />
        <input data-testid="register-password-input" type="password" placeholder="Password (min 6 chars)" value={form.password} onChange={set("password")}
          className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#00D5F4]/50" />
        {err && <p className="text-sm text-red-400">{err}</p>}
        <button data-testid="register-submit-button" type="submit" disabled={loading} className="btn-primary w-full justify-center disabled:opacity-70">
          {loading ? <><Loader2 className="h-4 w-4 animate-spin" /> Creating…</> : "Create free account"}
        </button>
      </form>
    </AuthLayout>
  );
};

const INPUT_CLS = "w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-[#00D5F4]/50";

export const ForgotPassword = () => {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.forgotPassword(email);
    } catch (_e) {
      // Intentionally ignore errors — never reveal account existence or provider issues.
    } finally {
      setLoading(false);
      setSent(true);
    }
  };

  return (
    <AuthLayout title="Forgot your password?"
      subtitle="Enter the email address associated with your OmniSearchIQ account and we'll send you a secure link to reset your password."
      footer={<><Link to="/login" className="text-[#00D5F4] font-medium">Back to Login</Link></>}>
      {sent ? (
        <div className="text-center space-y-4" data-testid="forgot-password-sent">
          <MailCheck className="h-10 w-10 text-[#00D5F4] mx-auto" />
          <p className="text-slate-300 text-sm">If an account exists for this email address, we've sent password reset instructions.</p>
          <Link to="/login" className="btn-primary w-full justify-center" data-testid="forgot-back-to-login">Back to Login</Link>
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <input data-testid="forgot-email-input" type="email" required placeholder="Email address" value={email} onChange={(e) => setEmail(e.target.value)} className={INPUT_CLS} />
          <button data-testid="forgot-submit-button" type="submit" disabled={loading || !email} className="btn-primary w-full justify-center disabled:opacity-70">
            {loading ? <><Loader2 className="h-4 w-4 animate-spin" /> Sending…</> : "Send Reset Link"}
          </button>
        </form>
      )}
    </AuthLayout>
  );
};

const PwReq = ({ ok, label }) => (
  <li className={`flex items-center gap-1.5 ${ok ? "text-[#00D5F4]" : "text-slate-500"}`}>
    {ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <XCircle className="h-3.5 w-3.5" />} {label}
  </li>
);

export const ResetPassword = () => {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const token = params.get("token") || "";
  const [state, setState] = useState("validating"); // validating | invalid | form | success
  const [pw, setPw] = useState("");
  const [confirm, setConfirm] = useState("");
  const [show, setShow] = useState(false);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      if (!token) { setState("invalid"); return; }
      try {
        const r = await api.validateResetToken(token);
        if (active) setState(r.valid ? "form" : "invalid");
      } catch (_e) {
        if (active) setState("invalid");
      }
    })();
    return () => { active = false; };
  }, [token]);

  const lenOk = pw.length >= 6;
  const matchOk = pw.length > 0 && pw === confirm;

  const submit = async (e) => {
    e.preventDefault();
    setErr("");
    if (!lenOk) { setErr("Password must be at least 6 characters."); return; }
    if (!matchOk) { setErr("Passwords do not match."); return; }
    setLoading(true);
    try {
      await api.resetPassword(token, pw);
      setState("success");
    } catch (e2) {
      const d = e2?.response?.data?.detail;
      setErr(typeof d === "string" ? d : "This password reset link is invalid or has expired.");
      if (e2?.response?.status === 400 && typeof d === "string" && d.toLowerCase().includes("invalid")) setState("invalid");
    } finally { setLoading(false); }
  };

  if (state === "validating") {
    return (
      <AuthLayout title="Reset password" subtitle="Verifying your reset link…">
        <div className="flex justify-center py-6" data-testid="reset-validating"><Loader2 className="h-6 w-6 animate-spin text-[#00D5F4]" /></div>
      </AuthLayout>
    );
  }

  if (state === "invalid") {
    return (
      <AuthLayout title="Reset link expired" subtitle="This password reset link is invalid or has expired."
        footer={<><Link to="/login" className="text-[#00D5F4] font-medium">Back to Login</Link></>}>
        <div className="text-center space-y-4" data-testid="reset-invalid">
          <XCircle className="h-10 w-10 text-red-400 mx-auto" />
          <Link to="/forgot-password" className="btn-primary w-full justify-center" data-testid="reset-request-new-link">Request a New Reset Link</Link>
        </div>
      </AuthLayout>
    );
  }

  if (state === "success") {
    return (
      <AuthLayout title="All set" subtitle="Password reset successfully.">
        <div className="text-center space-y-4" data-testid="reset-success">
          <CheckCircle2 className="h-10 w-10 text-[#00D5F4] mx-auto" />
          <button onClick={() => navigate("/login", { replace: true })} className="btn-primary w-full justify-center" data-testid="reset-continue-to-login">Continue to Login</button>
        </div>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout title="Set a new password" subtitle="Choose a new password for your OmniSearchIQ account."
      footer={<><Link to="/login" className="text-[#00D5F4] font-medium">Back to Login</Link></>}>
      <form onSubmit={submit} className="space-y-4" data-testid="reset-form">
        <div className="relative">
          <input data-testid="reset-password-input" type={show ? "text" : "password"} placeholder="New password" value={pw} onChange={(e) => setPw(e.target.value)} className={INPUT_CLS} />
          <button type="button" onClick={() => setShow((s) => !s)} data-testid="reset-toggle-visibility" className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white">
            {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </div>
        <input data-testid="reset-confirm-input" type={show ? "text" : "password"} placeholder="Confirm new password" value={confirm} onChange={(e) => setConfirm(e.target.value)} className={INPUT_CLS} />
        <ul className="text-xs space-y-1" data-testid="reset-requirements">
          <PwReq ok={lenOk} label="At least 6 characters" />
          <PwReq ok={matchOk} label="Passwords match" />
        </ul>
        {err && <p className="text-sm text-red-400" data-testid="reset-error">{err}</p>}
        <button data-testid="reset-submit-button" type="submit" disabled={loading || !lenOk || !matchOk} className="btn-primary w-full justify-center disabled:opacity-70">
          {loading ? <><Loader2 className="h-4 w-4 animate-spin" /> Resetting…</> : "Reset Password"}
        </button>
      </form>
    </AuthLayout>
  );
};
