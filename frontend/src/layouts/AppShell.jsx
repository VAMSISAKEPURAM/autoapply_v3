import React, { useState, useEffect } from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { AppSidebar } from '@/components/layout/AppSidebar';
import { AppHeader } from '@/components/layout/AppHeader';
import { useAuth } from '@/context/AuthContext';
import { api } from '@/services/apiClient';

export function AppShell() {
  const { authenticated, loading } = useAuth();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [engineStatus, setEngineStatus] = useState(null);
  const [quotaAlert, setQuotaAlert] = useState(null);

  useEffect(() => {
    if (!authenticated) return;
    let active = true;

    const poll = async () => {
      try {
        const [st, qa] = await Promise.allSettled([
          api.agent.status(),
          api.subscription.quotaAlert(),
        ]);
        if (!active) return;
        if (st.status === 'fulfilled') setEngineStatus(st.value);
        if (qa.status === 'fulfilled') setQuotaAlert(qa.value?.alert || null);
      } catch {
        // ignore transient polling errors
      }
    };

    poll();
    const timer = setInterval(poll, 5000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [authenticated]);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#080B14] flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 rounded-full border-2 border-[#7567FF] border-t-transparent animate-spin" />
          <span className="text-xs font-mono text-slate-400">Initializing AutoApply AI...</span>
        </div>
      </div>
    );
  }

  if (!authenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="min-h-screen flex bg-[#080B14] text-slate-100">
      <AppSidebar
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((v) => !v)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />
      <div className="flex-1 flex flex-col min-w-0">
        <AppHeader
          onOpenMobile={() => setMobileOpen(true)}
          engineStatus={engineStatus}
          quotaAlert={quotaAlert}
        />
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          <Outlet context={{ engineStatus, setEngineStatus, quotaAlert }} />
        </main>
      </div>
    </div>
  );
}
