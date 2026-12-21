import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, KeyRound, Sparkles, CreditCard, Clock } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { api } from '@/services/apiClient';

export function SubscriptionPage() {
  const { entitlement, refreshAuth } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();

  const [licenseKey, setLicenseKey] = useState('');
  const [activating, setActivating] = useState(false);

  useEffect(() => {
    refreshAuth();
  }, [refreshAuth]);

  const isPro = Boolean(entitlement?.isPro);
  const usedToday = entitlement?.usedToday ?? 0;
  const dailyLimit = isPro ? 'Unlimited' : entitlement?.dailyLimit ?? 10;
  const remaining = isPro ? 'Unlimited' : entitlement?.remainingToday ?? 10;
  const usagePct = isPro
    ? 100
    : Math.min(100, Math.round((usedToday / Math.max(1, Number(dailyLimit) || 10)) * 100));

  const handleActivateLicense = async (e) => {
    e.preventDefault();
    if (!licenseKey.trim()) {
      toast('Please enter a license key.', 'warning');
      return;
    }
    setActivating(true);
    try {
      const res = await api.subscription.activateLicense(licenseKey.trim());
      toast(res?.message || 'License key activated!', 'success');
      setLicenseKey('');
      await refreshAuth();
    } catch (err) {
      toast(err.message || 'Invalid license key.', 'error');
    } finally {
      setActivating(false);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl">
      {/* Current Plan Overview */}
      <div className="surface-panel p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2.5">
            <h2 className="text-xl font-bold text-white">
              {isPro ? 'Pro Autonomous Plan' : 'Free Starter Plan'}
            </h2>
            <Badge tone={isPro ? 'primary' : 'neutral'} dot>
              {isPro ? 'PRO ACTIVE' : 'FREE TIER'}
            </Badge>
          </div>
          <p className="text-sm text-slate-400">
            {isPro
              ? 'Unlimited daily applications and 24/7 Master Agent scheduling enabled.'
              : 'Hourly agent runs active. Up to 10 automated applications every 24 hours (rolling 24h reset).'}
          </p>
        </div>

        {!isPro && (
          <Button onClick={() => navigate('/checkout')} icon={Sparkles}>
            Upgrade to Pro (₹1.00 Test)
          </Button>
        )}
      </div>

      {/* Daily Usage Meter */}
      <div className="surface-card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-white">Daily Application Quota</h3>
            <p className="text-xs text-slate-400 mt-0.5 inline-flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-[#35C8F4]" />
              Next reset: {entitlement?.nextResetTime || '00:00 IST'}
            </p>
          </div>
          <div className="text-right font-mono">
            <div className="text-lg font-bold text-white">
              {usedToday} / {dailyLimit}
            </div>
            <div className="text-xs text-[#35C8F4]">
              Remaining: {remaining}
            </div>
          </div>
        </div>

        <div className="w-full h-2.5 rounded-full bg-[#080B14] overflow-hidden border border-white/[0.06]">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              isPro
                ? 'bg-gradient-to-r from-[#7567FF] to-[#22C58B]'
                : usagePct >= 90
                ? 'bg-[#F16D78]'
                : 'bg-[#35C8F4]'
            }`}
            style={{ width: `${usagePct}%` }}
          />
        </div>
      </div>

      {/* Plan Comparison & License Activation */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 surface-card p-6 space-y-4">
          <h3 className="text-base font-bold text-white">Plan Comparison</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl bg-[#0D1220] border border-white/[0.08] space-y-2.5">
              <div className="text-xs font-mono text-slate-400">FREE PLAN</div>
              <div className="text-2xl font-bold text-white">₹0</div>
              <ul className="space-y-1.5 text-xs text-slate-300">
                <li className="flex items-center gap-1.5"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> 10 applications / day</li>
                <li className="flex items-center gap-1.5"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> All 6 job portals</li>
                <li className="flex items-center gap-1.5"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> Groq AI fit scoring</li>
                <li className="flex items-center gap-1.5"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> Excel reports</li>
              </ul>
            </div>

            <div className="p-4 rounded-xl bg-[#1A2140]/80 border border-[#7567FF]/40 space-y-2.5">
              <div className="text-xs font-mono text-[#A78BFA]">PRO PLAN</div>
              <div className="text-2xl font-bold text-white">₹1.00 <span className="text-xs font-normal text-slate-400">test</span></div>
              <ul className="space-y-1.5 text-xs text-slate-200">
                <li className="flex items-center gap-1.5"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> Unlimited applications</li>
                <li className="flex items-center gap-1.5"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> 24/7 Master Agent daemon</li>
                <li className="flex items-center gap-1.5"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> Priority AI screening</li>
                <li className="flex items-center gap-1.5"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> Verified Razorpay receipt</li>
              </ul>
            </div>
          </div>

          {!isPro && (
            <Button size="sm" onClick={() => navigate('/checkout')} icon={CreditCard}>
              Proceed to Razorpay Checkout (₹1.00)
            </Button>
          )}
        </div>

        <div className="lg:col-span-5 surface-card p-6 space-y-4">
          <div className="flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-[#A78BFA]" />
            <h3 className="text-base font-bold text-white">Activate License Key</h3>
          </div>
          <p className="text-xs text-slate-400 leading-relaxed">
            Have an offline or LemonSqueezy license key? Enter it below to unlock Pro entitlements immediately.
          </p>
          <form onSubmit={handleActivateLicense} className="space-y-3">
            <input
              type="text"
              value={licenseKey}
              onChange={(e) => setLicenseKey(e.target.value)}
              placeholder="XXXX-XXXX-XXXX-XXXX"
              className="input-field font-mono"
            />
            <Button type="submit" size="sm" loading={activating} className="w-full">
              Activate License
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
}
