import React from "react";
import { SERVICE_MARQUEE } from "../../mock/mock";
import { Icon } from "../../lib/helpers";

const Pill = ({ item }) => (
  <div className="flex items-center gap-2.5 rounded-full glass px-6 py-3 whitespace-nowrap">
    <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[#3D74F5]/12 border border-[#3D74F5]/25">
      <Icon name={item.icon} className="h-4 w-4 text-[#7AA2FF]" />
    </span>
    <span className="text-sm font-display font-semibold text-slate-200 tracking-tight">{item.label}</span>
  </div>
);

const ServiceMarquee = () => {
  const row = [...SERVICE_MARQUEE, ...SERVICE_MARQUEE];
  return (
    <section className="relative py-6 border-y border-white/8 bg-[#09142A]/60 overflow-hidden">
      <div className="[mask-image:linear-gradient(90deg,transparent,#000_10%,#000_90%,transparent)] space-y-3">
        <div className="flex gap-3 w-max animate-marquee">
          {row.map((it, i) => (
            <Pill key={`a-${i}`} item={it} />
          ))}
        </div>
        <div className="flex gap-3 w-max animate-marquee-reverse">
          {row.map((it, i) => (
            <Pill key={`b-${i}`} item={it} />
          ))}
        </div>
      </div>
    </section>
  );
};

export default ServiceMarquee;
