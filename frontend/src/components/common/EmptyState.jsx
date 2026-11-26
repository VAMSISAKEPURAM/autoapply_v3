import React from 'react';

export function EmptyState({ icon: Icon, title, description, action = null }) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-14 px-6 rounded-2xl border border-dashed border-white/[0.1] bg-[#0D1220]/60">
      {Icon && (
        <div className="w-12 h-12 rounded-2xl bg-[#7567FF]/10 border border-[#7567FF]/25 flex items-center justify-center text-[#A78BFA] mb-4">
          <Icon className="w-6 h-6" />
        </div>
      )}
      <h3 className="text-base font-semibold text-white">{title}</h3>
      {description && (
        <p className="text-sm text-slate-400 mt-1.5 max-w-md leading-relaxed">{description}</p>
      )}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
