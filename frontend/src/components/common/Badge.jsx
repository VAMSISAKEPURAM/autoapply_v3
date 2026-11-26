import React from 'react';

const TONES = {
  neutral: 'bg-white/[0.06] text-slate-300 border-white/[0.08]',
  primary: 'bg-[#7567FF]/15 text-[#A78BFA] border-[#7567FF]/30',
  cyan: 'bg-[#35C8F4]/15 text-[#35C8F4] border-[#35C8F4]/30',
  success: 'bg-[#22C58B]/15 text-[#22C58B] border-[#22C58B]/30',
  warning: 'bg-[#F5B942]/15 text-[#F5B942] border-[#F5B942]/30',
  error: 'bg-[#F16D78]/15 text-[#F16D78] border-[#F16D78]/30',
};

export function Badge({ children, tone = 'neutral', dot = false, pulse = false, className = '' }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium border ${
        TONES[tone] || TONES.neutral
      } ${className}`}
    >
      {dot && (
        <span className="relative flex h-1.5 w-1.5">
          {pulse && (
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-current opacity-75" />
          )}
          <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-current" />
        </span>
      )}
      {children}
    </span>
  );
}
