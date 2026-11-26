import React from 'react';
import { Loader2 } from 'lucide-react';

const VARIANTS = {
  primary:
    'bg-gradient-to-r from-[#7567FF] to-[#8F7BFF] hover:from-[#6758F5] hover:to-[#826CF7] text-white shadow-glow-primary border border-[#968AFF]/30',
  secondary:
    'bg-[#151F33] hover:bg-[#1B2740] text-slate-100 border border-white/[0.1] hover:border-white/[0.18]',
  ghost:
    'bg-transparent hover:bg-white/[0.06] text-slate-300 hover:text-white border border-transparent',
  cyan:
    'bg-[#35C8F4]/15 hover:bg-[#35C8F4]/25 text-[#35C8F4] border border-[#35C8F4]/30',
  success:
    'bg-[#22C58B]/15 hover:bg-[#22C58B]/25 text-[#22C58B] border border-[#22C58B]/30',
  danger:
    'bg-[#F16D78]/15 hover:bg-[#F16D78]/25 text-[#F16D78] border border-[#F16D78]/30',
  dangerSolid:
    'bg-[#F16D78] hover:bg-[#e15965] text-white border border-[#F16D78]/40',
};

const SIZES = {
  xs: 'px-2.5 py-1.5 text-xs rounded-lg gap-1.5',
  sm: 'px-3.5 py-2 text-xs font-medium rounded-xl gap-1.5',
  md: 'px-4 py-2.5 text-sm font-medium rounded-xl gap-2',
  lg: 'px-6 py-3 text-sm font-semibold rounded-xl gap-2',
};

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  icon: Icon = null,
  className = '',
  type = 'button',
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center font-medium transition-all duration-150
        active:scale-[0.98] disabled:opacity-50 disabled:pointer-events-none cursor-pointer
        ${VARIANTS[variant] || VARIANTS.primary}
        ${SIZES[size] || SIZES.md}
        ${className}`}
      {...props}
    >
      {loading ? (
        <Loader2 className="w-4 h-4 animate-spin shrink-0" />
      ) : Icon ? (
        <Icon className="w-4 h-4 shrink-0" />
      ) : null}
      {children}
    </button>
  );
}
