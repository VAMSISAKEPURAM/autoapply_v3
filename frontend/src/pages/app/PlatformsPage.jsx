import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Globe,
  KeyRound,
  RotateCcw,
  RefreshCw,
  ArrowRight,
  ShieldCheck,
  AlertCircle,
} from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { Skeleton } from '@/components/common/Skeleton';
import { useToast } from '@/context/ToastContext';
import { api } from '@/services/apiClient';

const PLATFORM_BRANDS = {
  naukri: { color: 'from-blue-500/20 to-cyan-500/5 border-blue-500/25', desc: 'India\'s largest recruitment marketplace' },
  linkedin: { color: 'from-sky-500/20 to-indigo-500/5 border-sky-500/25', desc: 'Easy Apply & direct corporate roles' },
  indeed: { color: 'from-indigo-500/20 to-purple-500/5 border-indigo-500/25', desc: 'Global job search aggregator' },
  foundit: { color: 'from-purple-500/20 to-pink-500/5 border-purple-500/25', desc: 'Enterprise & technology hiring' },
  cutshort: { color: 'from-amber-500/20 to-orange-500/5 border-amber-500/25', desc: 'Tech & startup hiring marketplace' },
  instahyre: { color: 'from-emerald-500/20 to-teal-500/5 border-emerald-500/25', desc: 'Curated tech & startup roles' },
  wellfound: { color: 'from-rose-500/20 to-pink-500/5 border-rose-500/25', desc: 'Remote startup & equity-backed roles' },
  himalayas: { color: 'from-cyan-500/20 to-sky-500/5 border-cyan-500/25', desc: 'Curated remote-first global companies' },
  turing: { color: 'from-violet-500/20 to-indigo-500/5 border-violet-500/25', desc: 'Vetted global remote engineering roles' },
  uplers: { color: 'from-teal-500/20 to-emerald-500/5 border-teal-500/25', desc: 'Global remote tech talent network' },
};

export function PlatformsPage() {
  const { toast } = useToast();
  const navigate = useNavigate();

  const [platforms, setPlatforms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [connectingCode, setConnectingCode] = useState(null);
  const [errorMap, setErrorMap] = useState({});

  const loadPlatforms = useCallback(async () => {
    try {
      const res = await api.platforms.list();
      setPlatforms(res?.platforms || []);
    } catch (err) {
      toast(err.message || 'Failed to load platform statuses.', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadPlatforms();
    const timer = setInterval(loadPlatforms, 6000);
    return () => clearInterval(timer);
  }, [loadPlatforms]);

  const handleLaunchLogin = async (code) => {
    setConnectingCode(code);
    setErrorMap((prev) => ({ ...prev, [code]: null }));
    try {
      const res = await api.platforms.launchLogin(code);
      toast(
        res?.message || `Browser launched for ${code}. Complete login and OTP in the Chrome window.`,
        'info',
        6000
      );
      setTimeout(loadPlatforms, 3000);
    } catch (err) {
      setErrorMap((prev) => ({ ...prev, [code]: err.message || 'Launch failed' }));
      toast(err.message || `Failed to launch login for ${code}.`, 'error');
    } finally {
      setConnectingCode(null);
    }
  };

  const handleReset = async (code) => {
    try {
      await api.platforms.reset(code);
      toast(
        code === 'all' ? 'All platform sessions reset.' : `${code} session reset.`,
        'success'
      );
      await loadPlatforms();
    } catch (err) {
      toast(err.message || 'Failed to reset session.', 'error');
    }
  };

  const connectedCount = platforms.filter((p) => p.connected).length;
  const availablePlatforms = platforms.filter((p) => !p.isRemote && p.category !== 'remote');
  const remotePlatforms = platforms.filter((p) => p.isRemote || p.category === 'remote');

  const renderPlatformCard = (p) => {
    const brand = PLATFORM_BRANDS[p.code] || {
      color: 'from-slate-500/20 to-slate-800/10 border-white/10',
      desc: 'Job portal integration',
    };
    const isConnecting = connectingCode === p.code;
    const errMsg = errorMap[p.code];

    const statusTone = errMsg
      ? 'error'
      : isConnecting
      ? 'warning'
      : p.connected
      ? 'success'
      : 'neutral';
    const statusLabel = errMsg
      ? 'Error'
      : isConnecting
      ? 'Connecting...'
      : p.connected
      ? 'Connected'
      : 'Disconnected';

    return (
      <div
        key={p.code}
        className={`rounded-2xl p-6 bg-gradient-to-br ${brand.color} border flex flex-col justify-between gap-5`}
      >
        <div>
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-[#080B14]/80 border border-white/[0.1] flex items-center justify-center text-white">
                <Globe className="w-5 h-5 text-[#35C8F4]" />
              </div>
              <div>
                <h3 className="text-base font-bold text-white">{p.displayName || p.name}</h3>
                <p className="text-xs text-slate-400">{brand.desc}</p>
              </div>
            </div>
            <Badge tone={statusTone} dot pulse={isConnecting}>
              {statusLabel}
            </Badge>
          </div>

          <div className="mt-4 p-3 rounded-xl bg-[#080B14]/60 border border-white/[0.06] text-xs font-mono text-slate-300 flex items-center justify-between">
            <span>Session Cookie</span>
            <span>
              {p.connected
                ? `${Math.max(1, Math.round((p.sessionSize || 0) / 1024))} KB saved`
                : 'Not captured'}
            </span>
          </div>

          {errMsg && (
            <div className="mt-2.5 flex items-center gap-1.5 text-xs text-[#F16D78]">
              <AlertCircle className="w-3.5 h-3.5 shrink-0" />
              <span className="truncate">{errMsg}</span>
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          <Button
            size="sm"
            className="flex-1"
            loading={isConnecting}
            onClick={() => handleLaunchLogin(p.code)}
            icon={KeyRound}
          >
            {p.connected ? 'Re-authenticate' : 'Launch Login'}
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => handleReset(p.code)}
            title="Reset Session"
            icon={RotateCcw}
          >
            Reset
          </Button>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      {/* Header & Summary */}
      <div className="surface-panel p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Connected Job Platforms</h2>
          <p className="text-sm text-slate-400 mt-1">
            Manage your recruitment platform sessions. Logins open a visible Chrome window for manual OTP/CAPTCHA completion—passwords are never stored.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <Badge tone={connectedCount > 0 ? 'success' : 'neutral'} dot>
            {connectedCount} of {platforms.length || 10} Connected
          </Badge>
          <Button variant="secondary" size="sm" onClick={loadPlatforms} icon={RefreshCw}>
            Refresh
          </Button>
          <Button variant="danger" size="sm" onClick={() => handleReset('all')} icon={RotateCcw}>
            Reset All
          </Button>
        </div>
      </div>

      {/* Security Callout */}
      <div className="p-4 rounded-xl bg-[#22C58B]/10 border border-[#22C58B]/25 flex items-center gap-3 text-xs sm:text-sm text-slate-200">
        <ShieldCheck className="w-5 h-5 text-[#22C58B] shrink-0" />
        <span>
          Sessions are captured as local browser cookies only. AutoApply AI never requests or stores your portal passwords.
        </span>
      </div>

      {/* Platform Cards Grid */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="surface-card p-6 space-y-4">
              <Skeleton className="h-6 w-32" />
              <Skeleton className="h-4 w-48" />
              <Skeleton className="h-10 w-full" />
            </div>
          ))}
        </div>
      ) : (
        <div className="space-y-8">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-white">Available Platforms</h3>
              <span className="text-xs text-slate-400">{availablePlatforms.length} platforms</span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
              {availablePlatforms.map(renderPlatformCard)}
            </div>
          </div>

          {remotePlatforms.length > 0 && (
            <div className="space-y-4">
              <div className="flex items-center justify-between border-t border-white/[0.08] pt-6">
                <div>
                  <h3 className="text-base font-semibold text-white">Remote</h3>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Global remote-first &amp; distributed tech job platforms
                  </p>
                </div>
                <span className="text-xs text-slate-400">{remotePlatforms.length} platforms</span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
                {remotePlatforms.map(renderPlatformCard)}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Footer Navigation */}
      <div className="flex justify-end">
        <Button onClick={() => navigate('/app/automation')} icon={ArrowRight}>
          Continue to Automation Center
        </Button>
      </div>
    </div>
  );
}
