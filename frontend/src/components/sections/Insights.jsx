import React from "react";
import { ArrowUpRight, Calendar } from "lucide-react";
import { INSIGHTS } from "../../mock/mock";
import { Reveal } from "../../lib/helpers";

const Insights = () => {
  return (
    <section id="insights" className="relative section-pad">
      <div className="container-x relative z-10">
        <Reveal className="flex flex-col md:flex-row md:items-end justify-between gap-6">
          <div className="max-w-2xl">
            <span className="chip">Insights & blog</span>
            <h2 className="mt-5 text-3xl md:text-5xl font-bold">
              Latest <span className="gradient-text">insights</span> from the squad
            </h2>
          </div>
          <button className="btn-ghost text-sm self-start md:self-auto">
            View all articles <ArrowUpRight className="h-4 w-4" />
          </button>
        </Reveal>

        <div className="mt-12 grid md:grid-cols-3 gap-6">
          {INSIGHTS.map((post, i) => (
            <Reveal key={post.title} delay={i * 80}>
              <article className="group glass glass-hover rounded-3xl overflow-hidden h-full cursor-pointer">
                <div className="relative overflow-hidden h-48">
                  <img
                    src={post.image}
                    alt={post.title}
                    className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-110"
                    loading="lazy"
                  />
                  <span className="absolute top-4 left-4 chip !bg-[#060A16]/70 backdrop-blur">
                    {post.tag}
                  </span>
                </div>
                <div className="p-6">
                  <p className="flex items-center gap-2 text-xs text-slate-500">
                    <Calendar className="h-3.5 w-3.5" /> {post.date}
                  </p>
                  <h3 className="mt-3 text-lg font-semibold leading-snug group-hover:text-[#34E3A6] transition-colors">
                    {post.title}
                  </h3>
                  <p className="mt-2.5 text-sm text-slate-400 leading-relaxed">{post.excerpt}</p>
                  <div className="mt-4 flex items-center gap-1.5 text-sm font-medium text-[#34E3A6]">
                    Read more <ArrowUpRight className="h-4 w-4 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
                  </div>
                </div>
              </article>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Insights;
