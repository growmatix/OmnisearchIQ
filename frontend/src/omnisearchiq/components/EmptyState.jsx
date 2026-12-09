import React from "react";

// Reusable empty state — honest "nothing here yet", never fake data/progress.
export const EmptyState = ({ icon: Icon, title, description, action, locked }) => (
  <div className="osq-card rounded-2xl p-10 md:p-14 text-center flex flex-col items-center">
    <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#3D74F5]/12 border border-[#3D74F5]/25 mb-5">
      {Icon ? <Icon className="h-7 w-7 text-[#7AA2FF]" /> : null}
    </span>
    <h3 className="text-xl font-display font-bold">{title}</h3>
    <p className="mt-2 osq-muted max-w-md">{description}</p>
    {locked && (
      <span className="mt-4 text-xs uppercase tracking-wide px-3 py-1 rounded-full bg-[#8256F5]/15 text-[#8256F5] border border-[#8256F5]/30">
        Available after your first audit
      </span>
    )}
    {action}
  </div>
);

export const PageHeader = ({ title, subtitle, right }) => (
  <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-6">
    <div>
      <h1 className="text-2xl md:text-3xl font-display font-bold">{title}</h1>
      {subtitle && <p className="osq-muted mt-1">{subtitle}</p>}
    </div>
    {right}
  </div>
);

export default EmptyState;
