import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, ArrowRight, Play, Zap, Bot, MessageSquare, CalendarCheck, TrendingUp, Plus } from "lucide-react";
import { WORKFLOW_NODES, WORKFLOW_TEMPLATES } from "../mock/mock";
import { Reveal, Icon } from "../lib/helpers";

const HOW = [
  { icon: "MousePointer2", title: "Choose a trigger", desc: "Start from an ad, form, call, or CRM event." },
  { icon: "Bot", title: "Add AI steps", desc: "Qualify, personalize and route with conversation AI." },
  { icon: "Send", title: "Act across channels", desc: "SMS, WhatsApp, email, voice — automatically." },
  { icon: "LineChart", title: "Measure & optimize", desc: "Every run reports back to your pipeline." },
];

const AIWorkflows = () => {
  const navigate = useNavigate();
  const [running, setRunning] = useState(false);
  const [step, setStep] = useState(-1);

  const runDemo = () => {
    if (running) return;
    setRunning(true);
    setStep(0);
    let i = 0;
    const t = setInterval(() => {
      i += 1;
      if (i >= WORKFLOW_NODES.length) {
        clearInterval(t);
        setTimeout(() => { setRunning(false); setStep(-1); }, 1500);
        return;
      }
      setStep(i);
    }, 800);
  };

  return (
    <main className="pt-32">
      {/* Hero */}
      <section className="relative overflow-hidden pb-16">
        <div className="absolute inset-0 grid-bg" />
        <div className="glow-blob" style={{ background: "#00D5F4", width: 460, height: 460, top: -160, right: -80 }} />
        <div className="container-x relative z-10 text-center max-w-3xl mx-auto">
          <Reveal>
            <span className="chip mx-auto"><Sparkles className="h-3.5 w-3.5" /> AI Workflows</span>
          </Reveal>
          <Reveal delay={80}>
            <h1 className="mt-6 text-4xl md:text-6xl font-bold leading-[1.05]">
              Build <span className="gradient-text">autonomous growth</span> engines
            </h1>
          </Reveal>
          <Reveal delay={160}>
            <p className="mt-6 text-lg text-slate-300/90">
              Drag-and-drop AI workflows that capture, qualify and convert leads across every channel — running 24/7 without lifting a finger.
            </p>
          </Reveal>
          <Reveal delay={240}>
            <div className="mt-8 flex flex-wrap gap-4 justify-center">
              <button onClick={runDemo} className="btn-primary">
                <Play className="h-4 w-4" /> {running ? "Running…" : "Run live demo"}
              </button>
              <button onClick={() => navigate("/#contact")} className="btn-ghost">
                Talk to an expert <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </Reveal>
        </div>
      </section>

      {/* Interactive builder */}
      <section className="relative pb-8">
        <div className="container-x">
          <Reveal>
            <div className="glass rounded-3xl p-6 md:p-10">
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-2">
                  <span className="h-3 w-3 rounded-full bg-red-400/70" />
                  <span className="h-3 w-3 rounded-full bg-yellow-400/70" />
                  <span className="h-3 w-3 rounded-full bg-[#00D5F4]/70" />
                  <span className="ml-3 text-sm text-slate-400">Speed-to-Lead workflow</span>
                </div>
                <button onClick={runDemo} className="text-sm text-[#00D5F4] flex items-center gap-1.5 hover:opacity-80">
                  <Play className="h-4 w-4" /> Run
                </button>
              </div>

              <div className="flex flex-col lg:flex-row items-stretch gap-3">
                {WORKFLOW_NODES.map((n, i) => (
                  <React.Fragment key={n.id}>
                    <div className="flex-1">
                      <div
                        className="rounded-2xl border p-5 h-full transition-all duration-500"
                        style={{
                          background: step === i ? `${n.color}18` : "rgba(255,255,255,0.03)",
                          borderColor: step >= i && step !== -1 ? `${n.color}66` : "rgba(255,255,255,0.08)",
                          transform: step === i ? "scale(1.03)" : "scale(1)",
                          boxShadow: step === i ? `0 12px 40px -10px ${n.color}55` : "none",
                        }}
                      >
                        <span
                          className="flex h-11 w-11 items-center justify-center rounded-xl mb-3"
                          style={{ background: `${n.color}22`, border: `1px solid ${n.color}44` }}
                        >
                          <Icon name={n.icon} className="h-5 w-5" style={{ color: n.color }} />
                        </span>
                        <p className="text-xs uppercase tracking-wider text-slate-500">Step {n.id}</p>
                        <p className="font-semibold text-white mt-0.5">{n.title}</p>
                        <p className="text-sm text-slate-400 mt-1">{n.sub}</p>
                        {step > i && step !== -1 && (
                          <span className="mt-3 inline-flex items-center gap-1 text-xs text-[#00D5F4]">
                            <Icon name="Check" className="h-3.5 w-3.5" /> Done
                          </span>
                        )}
                      </div>
                    </div>
                    {i < WORKFLOW_NODES.length - 1 && (
                      <div className="hidden lg:flex items-center text-slate-600">
                        <Plus className="h-4 w-4" />
                      </div>
                    )}
                  </React.Fragment>
                ))}
              </div>
            </div>
          </Reveal>
        </div>
      </section>

      {/* How it works */}
      <section className="section-pad">
        <div className="container-x">
          <Reveal className="text-center max-w-2xl mx-auto">
            <span className="chip">How it works</span>
            <h2 className="mt-5 text-3xl md:text-5xl font-bold">From idea to <span className="gradient-text">automation</span> in minutes</h2>
          </Reveal>
          <div className="mt-12 grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {HOW.map((h, i) => (
              <Reveal key={h.title} delay={i * 70}>
                <div className="glass glass-hover rounded-2xl p-6 h-full relative">
                  <span className="absolute top-5 right-5 text-4xl font-display font-bold text-white/5">{i + 1}</span>
                  <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-[#00D5F4]/18 to-[#3D74F5]/10 border border-white/8 mb-4">
                    <Icon name={h.icon} className="h-5 w-5 text-[#00D5F4]" />
                  </span>
                  <h3 className="font-semibold text-lg">{h.title}</h3>
                  <p className="mt-2 text-sm text-slate-400 leading-relaxed">{h.desc}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* Templates */}
      <section className="section-pad pt-0">
        <div className="container-x">
          <Reveal className="text-center max-w-2xl mx-auto">
            <span className="chip">Template library</span>
            <h2 className="mt-5 text-3xl md:text-5xl font-bold">60+ ready-to-launch <span className="gradient-text">workflows</span></h2>
            <p className="mt-4 text-slate-400 text-lg">Deploy proven automations in a click — then customize to your brand.</p>
          </Reveal>
          <div className="mt-12 grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {WORKFLOW_TEMPLATES.map((t, i) => (
              <Reveal key={t.name} delay={i * 60}>
                <div className="group glass glass-hover rounded-2xl p-6 h-full cursor-pointer">
                  <div className="flex items-center justify-between">
                    <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-[#00D5F4]/18 to-[#3D74F5]/10 border border-white/8">
                      <Icon name={t.icon} className="h-5 w-5 text-[#00D5F4]" />
                    </span>
                    <span className="text-xs text-slate-500">{t.runs}</span>
                  </div>
                  <h3 className="mt-4 font-semibold text-lg group-hover:text-[#00D5F4] transition-colors">{t.name}</h3>
                  <p className="mt-2 text-sm text-slate-400 leading-relaxed">{t.desc}</p>
                  <div className="mt-4 flex items-center gap-1.5 text-sm font-medium text-[#00D5F4] opacity-0 group-hover:opacity-100 transition-opacity">
                    Use template <ArrowRight className="h-4 w-4" />
                  </div>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="pb-24">
        <div className="container-x">
          <Reveal>
            <div className="relative overflow-hidden rounded-3xl glass p-10 md:p-16 text-center">
              <div className="glow-blob" style={{ background: "#00D5F4", width: 360, height: 360, top: -80, left: "35%", opacity: 0.16 }} />
              <div className="relative z-10">
                <h2 className="text-3xl md:text-5xl font-bold">Ready to <span className="gradient-text">automate your growth?</span></h2>
                <p className="mt-4 text-slate-300 text-lg max-w-xl mx-auto">Let our squad build your first AI workflow — free during your growth audit.</p>
                <button onClick={() => navigate("/#contact")} className="btn-primary mt-8 mx-auto">
                  Book a free AI audit <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          </Reveal>
        </div>
      </section>
    </main>
  );
};

export default AIWorkflows;
