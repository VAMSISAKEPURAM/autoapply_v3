import React from 'react';
import { Link } from 'react-router-dom';
import { Cpu } from 'lucide-react';

export function BrandLogo({ to = '/landing', compact = false }) {
  return (
    <Link to={to} className="inline-flex items-center gap-2.5 group focus:outline-none">
      <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#7567FF] to-[#35C8F4] p-[1px] shadow-glow-primary transition-transform group-hover:scale-105">
        <div className="w-full h-full rounded-[11px] bg-[#080B14] flex items-center justify-center">
          <Cpu className="w-4 h-4 text-[#A78BFA]" />
        </div>
      </div>
      {!compact && (
        <div className="flex flex-col">
          <span className="text-base font-bold tracking-tight text-white leading-none">
            AutoApply <span className="text-gradient-brand">AI</span>
          </span>
          <span className="text-[10px] font-mono uppercase tracking-widest text-slate-500 mt-0.5">
            Autonomous Agent
          </span>
        </div>
      )}
    </Link>
  );
}
