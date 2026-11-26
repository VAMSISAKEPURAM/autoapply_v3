import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  UserCircle,
  Globe,
  Bot,
  Briefcase,
  BarChart3,
  CreditCard,
  Settings,
  LogOut,
  ChevronLeft,
  ChevronRight,
  X,
} from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { Badge } from '@/components/common/Badge';
import { useAuth } from '@/context/AuthContext';

const WORKSPACE_NAV = [
  { to: '/app/overview', label: 'Overview', icon: LayoutDashboard },
  { to: '/app/profile', label: 'My Profile', icon: UserCircle },
  { to: '/app/platforms', label: 'Job Platforms', icon: Globe },
  { to: '/app/automation', label: 'Automation Center', icon: Bot },
  { to: '/app/jobs', label: 'Job Discoveries', icon: Briefcase },
  { to: '/app/analytics', label: 'Analytics', icon: BarChart3 },
];

const ACCOUNT_NAV = [
  { to: '/app/subscription', label: 'Subscription & Plans', icon: CreditCard },
  { to: '/app/settings', label: 'Settings', icon: Settings },
];

export function AppSidebar({ collapsed, onToggleCollapse, mobileOpen, onCloseMobile }) {
  const { user, entitlement, logout } = useAuth();
  const isPro = Boolean(entitlement?.isPro);

  const renderLink = (item) => {
    const Icon = item.icon;
    return (
      <NavLink
        key={item.to}
        to={item.to}
        onClick={onCloseMobile}
        title={collapsed ? item.label : undefined}
        className={({ isActive }) =>
          `group relative flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
            isActive
              ? 'bg-[#7567FF]/15 text-white border border-[#7567FF]/30 shadow-sm'
              : 'text-slate-400 hover:text-white hover:bg-white/[0.05] border border-transparent'
          } ${collapsed ? 'justify-center px-2' : ''}`
        }
      >
        <Icon className="w-4 h-4 shrink-0" />
        {!collapsed && <span className="truncate">{item.label}</span>}
      </NavLink>
    );
  };

  const sidebarContent = (
    <div className="flex flex-col h-full bg-[#0D1220] border-r border-white/[0.08]">
      {/* Top Brand */}
      <div className={`h-16 flex items-center px-4 border-b border-white/[0.08] ${collapsed ? 'justify-center' : 'justify-between'}`}>
        <BrandLogo to="/app/overview" compact={collapsed} />
        <button
          onClick={onToggleCollapse}
          className="hidden lg:inline-flex p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.06] transition-colors"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
        <button
          onClick={onCloseMobile}
          className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.06]"
          aria-label="Close navigation"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* Navigation Groups */}
      <div className="flex-1 overflow-y-auto px-3 py-5 space-y-6">
        <div>
          {!collapsed && (
            <div className="px-3 mb-2 text-[10px] font-mono uppercase tracking-widest text-slate-500">
              Workspace
            </div>
          )}
          <nav className="space-y-1">{WORKSPACE_NAV.map(renderLink)}</nav>
        </div>

        <div>
          {!collapsed && (
            <div className="px-3 mb-2 text-[10px] font-mono uppercase tracking-widest text-slate-500">
              Account
            </div>
          )}
          <nav className="space-y-1">{ACCOUNT_NAV.map(renderLink)}</nav>
        </div>
      </div>

      {/* Footer User Card */}
      <div className="p-3 border-t border-white/[0.08] bg-[#080B14]/50">
        {!collapsed ? (
          <div className="p-3 rounded-xl bg-[#121A2B] border border-white/[0.07] space-y-2.5">
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <div className="text-xs font-semibold text-white truncate">{user?.name || 'Candidate'}</div>
                <div className="text-[11px] text-slate-400 truncate">{user?.email || ''}</div>
              </div>
              <Badge tone={isPro ? 'primary' : 'neutral'}>{isPro ? 'PRO' : 'FREE'}</Badge>
            </div>
            <button
              onClick={logout}
              className="w-full flex items-center justify-center gap-1.5 py-1.5 rounded-lg text-xs font-medium text-slate-300 hover:text-white bg-white/[0.04] hover:bg-[#F16D78]/15 hover:text-[#F16D78] transition-colors"
            >
              <LogOut className="w-3.5 h-3.5" /> Sign Out
            </button>
          </div>
        ) : (
          <button
            onClick={logout}
            title="Sign Out"
            className="w-full flex items-center justify-center p-2.5 rounded-xl text-slate-400 hover:text-[#F16D78] hover:bg-[#F16D78]/10 transition-colors"
          >
            <LogOut className="w-4 h-4" />
          </button>
        )}
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Sidebar */}
      <aside
        className={`hidden lg:block shrink-0 transition-all duration-200 ${
          collapsed ? 'w-[74px]' : 'w-64'
        }`}
      >
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/65 backdrop-blur-sm" onClick={onCloseMobile} />
          <aside className="relative z-10 w-64 h-full">{sidebarContent}</aside>
        </div>
      )}
    </>
  );
}
