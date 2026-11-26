import React from 'react';
import { useLocation, useNavigate, Link } from 'react-router-dom';
import { Menu, Bell, ChevronRight, Sparkles, ExternalLink } from 'lucide-react';
import { Badge } from '@/components/common/Badge';
import { useAuth } from '@/context/AuthContext';

const ROUTE_META = {
  '/app/overview': { title: 'Command Overview', crumb: 'Overview' },
  '/app/profile': { title: 'Candidate Profile & Resume', crumb: 'My Profile' },
  '/app/platforms': { title: 'Connected Job Platforms', crumb: 'Job Platforms' },
  '/app/automation': { title: 'Automation Control Center', crumb: 'Automation Center' },
  '/app/jobs': { title: 'Job Discoveries & Tracker', crumb: 'Job Discoveries' },
  '/app/analytics': { title: 'Pipeline Analytics', crumb: 'Analytics' },
  '/app/subscription': { title: 'Subscription & Licensing', crumb: 'Subscription' },
  '/app/settings': { title: 'Workspace Settings', crumb: 'Settings' },
};

export function AppHeader({ onOpenMobile, engineStatus, quotaAlert }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, entitlement } = useAuth();

  const meta = ROUTE_META[location.pathname] || { title: 'Workspace', crumb: 'App' };
  const isRunning = Boolean(engineStatus?.is_running || engineStatus?.engine?.isRunning);
  const isPro = Boolean(entitlement?.isPro);
  const remaining = entitlement?.remainingToday;
  const limit = entitlement?.dailyLimit;

  return (
    <header className="sticky top-0 z-30 h-16 glass-header px-4 sm:px-6 flex items-center justify-between gap-4">
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onOpenMobile}
          className="lg:hidden p-2 rounded-lg text-slate-300 hover:text-white hover:bg-white/[0.06]"
          aria-label="Open menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="min-w-0">
          <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
            <Link to="/app/overview" className="hover:text-white transition-colors">
              Workspace
            </Link>
            <ChevronRight className="w-3 h-3" />
            <span className="text-slate-200 truncate">{meta.crumb}</span>
          </div>
          <h1 className="text-sm sm:text-base font-semibold text-white truncate">{meta.title}</h1>
        </div>
      </div>

      <div className="flex items-center gap-2.5 sm:gap-3">
        {/* Engine Status */}
        <Badge tone={isRunning ? 'warning' : 'success'} dot pulse={isRunning} className="hidden sm:inline-flex">
          {isRunning
            ? `Running: ${engineStatus?.current_action || 'Agent'}`
            : 'Engine Ready'}
        </Badge>

        {/* Daily Quota Pill */}
        <button
          onClick={() => navigate('/app/subscription')}
          className="hidden md:inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-mono bg-[#121A2B] border border-white/[0.08] hover:border-white/[0.18] text-slate-200 transition-colors"
        >
          {isPro ? (
            <>
              <Sparkles className="w-3.5 h-3.5 text-[#A78BFA]" />
              <span>PRO • Unlimited</span>
            </>
          ) : (
            <span>
              Quota: <strong className="text-[#35C8F4]">{remaining ?? 10}</strong>/{limit ?? 10}
            </span>
          )}
        </button>

        {/* Alert indicator */}
        {quotaAlert && (
          <button
            onClick={() => navigate('/app/subscription')}
            title={quotaAlert.message || 'Quota alert'}
            className="p-2 rounded-xl bg-[#F5B942]/15 border border-[#F5B942]/30 text-[#F5B942]"
          >
            <Bell className="w-4 h-4" />
          </button>
        )}

        {/* Public site link */}
        <Link
          to="/landing"
          title="View Public Landing"
          className="hidden sm:inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs text-slate-400 hover:text-white hover:bg-white/[0.06] transition-colors"
        >
          <ExternalLink className="w-3.5 h-3.5" />
          <span className="hidden xl:inline">Site</span>
        </Link>

        {/* User Avatar */}
        <button
          onClick={() => navigate('/app/profile')}
          className="w-8 h-8 rounded-full bg-gradient-to-br from-[#7567FF] to-[#35C8F4] flex items-center justify-center text-xs font-bold text-white uppercase shrink-0"
          title={user?.name || 'Profile'}
        >
          {(user?.name || 'U').slice(0, 1)}
        </button>
      </div>
    </header>
  );
}
