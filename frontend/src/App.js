import React, { useEffect } from "react";
import "./App.css";
import { BrowserRouter, Routes, Route, useLocation, Navigate } from "react-router-dom";
import Navbar from "./components/Navbar";
import Footer from "./components/Footer";
import ChatWidget from "./components/ChatWidget";
import Home from "./pages/Home";
import AIWorkflows from "./pages/AIWorkflows";
import NotFound from "./pages/NotFound";
import Landing from "./omnisearchiq/pages/Landing";
import Pricing from "./omnisearchiq/pages/Pricing";
import { Toaster } from "./components/ui/toaster";
import { Toaster as SonnerToaster } from "sonner";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

// OmniSearchIQ (SaaS module)
import { AuthProvider } from "./omnisearchiq/context/AuthContext";
import { ThemeProvider } from "./omnisearchiq/context/ThemeContext";
import ProtectedRoute from "./omnisearchiq/components/ProtectedRoute";
import AppShell from "./omnisearchiq/components/AppShell";
import { Login, Signup, ForgotPassword, ResetPassword } from "./omnisearchiq/pages/Auth";
import Onboarding from "./omnisearchiq/pages/Onboarding";
import WebsiteAudit from "./omnisearchiq/pages/WebsiteAudit";
import Dashboard from "./omnisearchiq/pages/Dashboard";
import Admin from "./omnisearchiq/pages/Admin";
import {
  CompetitorResearch, SEOStrategy,
  ProgressView, ReportsView, AccountView,
} from "./omnisearchiq/pages/Features";
import ContentStrategyPage from "./omnisearchiq/pages/ContentStrategyPage";
import ContentStrategyV2 from "./omnisearchiq/pages/ContentStrategyV2";
import SEOStrategyV2 from "./omnisearchiq/pages/SEOStrategyV2";
import CompetitorResearchV2 from "./omnisearchiq/pages/CompetitorResearchV2";
import EvidenceInspector from "./omnisearchiq/pages/EvidenceInspector";

const ScrollToTop = () => {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo({ top: 0 });
  }, [pathname]);
  return null;
};

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 5 * 60 * 1000, gcTime: 30 * 60 * 1000, refetchOnWindowFocus: false, retry: 1 },
  },
});

// Marketing site (existing) — untouched.
const MarketingSite = () => (
  <>
    <Navbar />
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/ai-workflows" element={<AIWorkflows />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
    <Footer />
    <ChatWidget />
  </>
);

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <ScrollToTop />
        <AuthProvider>
          <ThemeProvider>
            <QueryClientProvider client={queryClient}>
            <Routes>
              {/* OmniSearchIQ public product landing page (no auth) */}
              <Route path="/omnisearchiq" element={<Landing />} />
              <Route path="/pricing" element={<Pricing />} />

              {/* OmniSearchIQ auth */}
              <Route path="/login" element={<Login />} />
              <Route path="/signup" element={<Signup />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/reset-password" element={<ResetPassword />} />

              {/* OmniSearchIQ app shell (scoped theme root) */}
              <Route
                path="/app"
                element={
                  <ProtectedRoute>
                    <div id="osq-root" className="osq-dark">
                      <AppShell />
                    </div>
                  </ProtectedRoute>
                }
              >
                <Route index element={<Dashboard />} />
                <Route path="onboarding" element={<Onboarding />} />
                <Route path="audit" element={<WebsiteAudit />} />
                <Route path="content-strategy" element={<ContentStrategyV2 />} />
                <Route path="content-strategy-legacy" element={<ContentStrategyPage />} />
                <Route path="competitors" element={<CompetitorResearchV2 />} />
                <Route path="seo-strategy" element={<SEOStrategyV2 />} />
                <Route path="seo-strategy-legacy" element={<SEOStrategy />} />
                <Route path="progress" element={<ProgressView />} />
                <Route path="reports" element={<ReportsView />} />
                <Route path="account" element={<AccountView />} />
                <Route path="evidence" element={<ProtectedRoute adminOnly><EvidenceInspector /></ProtectedRoute>} />
                {/* aliases — keep old routes working, mapped into new IA */}
                <Route path="intelligence" element={<Navigate to="/app/audit" replace />} />
                <Route path="strategy" element={<Navigate to="/app/seo-strategy" replace />} />
                <Route path="content" element={<Navigate to="/app/content-strategy" replace />} />
                <Route path="*" element={<Navigate to="/app" replace />} />
              </Route>

              {/* Admin (scoped theme root) */}
              <Route
                path="/admin"
                element={
                  <ProtectedRoute adminOnly>
                    <div id="osq-root" className="osq-dark">
                      <AppShell />
                    </div>
                  </ProtectedRoute>
                }
              >
                <Route index element={<Admin />} />
              </Route>

              {/* Existing marketing site */}
              <Route path="/*" element={<MarketingSite />} />
            </Routes>
            <Toaster />
            <SonnerToaster position="bottom-right" theme="dark" richColors />
            </QueryClientProvider>
          </ThemeProvider>
        </AuthProvider>
      </BrowserRouter>
    </div>
  );
}

export default App;
