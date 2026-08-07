import React from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, ChevronRight } from "lucide-react";
import { WORKFLOW_NODES } from "../../mock/mock";
import { Reveal, Icon } from "../../lib/helpers";

const WorkflowPreview = () => {
  const navigate = useNavigate();

  return (
    <section className="relative section-pad overflow-hidden">
      <div className="glow-blob" style={{ background: "#34E3A6", width: 400, height: 400, top: -60, left: "30%", opacity: 0.12 }} />
      <div className="container-x relative z-10">
        <Reveal className="text-center max-w-2xl mx-auto">
          <span className="chip">AI Workflows</span>
          <h2 className="mt-5 text-3xl md:text-5xl font-bold">
            Automations that <span className="gradient-text">work while you sleep</span>
          </h2>
          <p className="mt-4 text-slate-400 text-lg">
            A single lead flows through capture, AI qualification, multi-channel follow-up and booking — untouched by human hands.
          </p>
        </Reveal>

        {/* Flow */}
        <Reveal delay={120}>
          <div className="mt-14 glass rounded-3xl p-6 md:p-10">
            <div className="flex flex-col lg:flex-row items-stretch lg:items-center gap-4 lg:gap-2">
              {WORKFLOW_NODES.map((n, i) => (
                <React.Fragment key={n.id}>
                  <div className="flex-1 group">
                    <div className="glass-hover rounded-2xl border border-white/8 bg-white/[0.03] p-5 h-full relative">
                      <span
                        className="flex h-11 w-11 items-center justify-center rounded-xl mb-3"
                        style={{ background: `${n.color}22`, border: `1px solid ${n.color}44` }}
                      >
                        <Icon name={n.icon} className="h-5 w-5" style={{ color: n.color }} />
                      </span>
                      <p className="text-xs uppercase tracking-wider text-slate-500">Step {n.id}</p>
                      <p className="font-semibold text-white mt-0.5">{n.title}</p>
                      <p className="text-sm text-slate-400 mt-1">{n.sub}</p>
                    </div>
                  </div>
                  {i < WORKFLOW_NODES.length - 1 && (
                    <div className="hidden lg:flex items-center justify-center px-1 text-[#34E3A6]/60">
                      <ChevronRight className="h-6 w-6" />
                    </div>
                  )}
                </React.Fragment>
              ))}
            </div>

            <div className="mt-8 flex flex-col sm:flex-row items-center justify-between gap-4 pt-6 border-t border-white/10">
              <p className="text-slate-400 text-sm">
                <span className="text-[#34E3A6] font-semibold">60+ pre-built templates</span> ready to deploy in minutes.
              </p>
              <button onClick={() => navigate("/ai-workflows")} className="btn-primary text-sm">
                Explore AI Workflows <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
};

export default WorkflowPreview;
