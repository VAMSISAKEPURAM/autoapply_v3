import React from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Info, Sparkles, ArrowRight } from 'lucide-react';
import { MarketingLayout } from '@/layouts/MarketingLayout';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { useAuth } from '@/context/AuthContext';

const FREE_FEATURES = [
  '10 applications every 24 hours (rolling 24h reset)',
  'Hourly automated agent scheduler (every 1 hour)',
  'All six supported platforms (Naukri, LinkedIn, Indeed, Foundit, Shine, Instahyre)',
  'Groq LLM AI resume matching & fit scoring',
  'Automated recruiter screening question assistance',
  'Application tracking & status management',
  'Styled Excel audit reports (.xlsx)',
];

const PRO_FEATURES = [
  'Unlimited daily applications (no daily cap)',
  '24/7 Master Agent hourly background scheduler',
  'All six supported platforms enabled',
  'Priority AI screening assistance & automation',
  'Pro membership badge & entitlement',
  'Cryptographic payment verification & history',
];

export function PricingPage() {
  const { authenticated, entitlement } = useAuth();
  const navigate = useNavigate();

  const handleSelectFree = () => {
    if (authenticated) {
      navigate('/app/overview');
    } else {
      navigate('/register?plan=free');
    }
  };

  const handleSelectPro = () => {
    if (authenticated) {
      if (entitlement?.isPro) {
        navigate('/app/subscription');
      } else {
        navigate('/checkout');
      }
    } else {
      navigate('/register?plan=pro');
    }
  };

  return (
    <MarketingLayout>
      <section className="pt-16 pb-12 border-b border-white/[0.06] grid-backdrop">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 text-center">
          <Badge tone="primary" className="mb-4">Plans & Verification</Badge>
          <h1 className="text-4xl sm:text-5xl font-extrabold text-white tracking-tight">
            Simple, transparent access
          </h1>
          <p className="mt-4 text-slate-400 text-base">
            Start applying free with 10 daily applications, or verify Pro access for unlimited 24/7 autonomous execution.
          </p>
        </div>
      </section>

      <section className="py-16">
        <div className="max-w-5xl mx-auto px-4 sm:px-6">
          {/* Important notice about ₹1 test amount */}
          <div className="mb-10 p-4 rounded-xl bg-[#35C8F4]/10 border border-[#35C8F4]/25 flex items-start gap-3">
            <Info className="w-5 h-5 text-[#35C8F4] shrink-0 mt-0.5" />
            <div className="text-xs sm:text-sm text-slate-200 leading-relaxed">
              <strong className="text-white">Test Verification Pricing Notice:</strong> The{' '}
              <span className="font-mono text-[#35C8F4]">₹1.00</span> Pro charge is a Razorpay payment verification test amount used to validate cryptographic HMAC order activation, not a recurring commercial subscription rate.
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Free Plan */}
            <div className="surface-card p-8 flex flex-col">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono uppercase tracking-wider text-slate-400">Free Plan</span>
                <Badge tone="neutral">Starter</Badge>
              </div>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-4xl font-extrabold text-white">₹0</span>
                <span className="text-sm text-slate-400">/ Forever</span>
              </div>
              <p className="mt-3 text-sm text-slate-400">
                Full access to AI resume parsing, Groq scoring, and all 6 job portals with a 10 applications/day cap.
              </p>

              <ul className="mt-7 space-y-3 text-sm text-slate-200 flex-1">
                {FREE_FEATURES.map((f) => (
                  <li key={f} className="flex items-start gap-2.5">
                    <CheckCircle2 className="w-4 h-4 text-[#22C58B] shrink-0 mt-0.5" />
                    <span>{f}</span>
                  </li>
                ))}
              </ul>

              <Button
                variant="secondary"
                size="lg"
                className="mt-8 w-full"
                onClick={handleSelectFree}
                icon={ArrowRight}
              >
                {authenticated ? 'Go to Workspace' : 'Get Started Free'}
              </Button>
            </div>

            {/* Pro Plan */}
            <div className="rounded-2xl p-8 bg-gradient-to-b from-[#1A2140] to-[#121A2B] border border-[#7567FF]/50 shadow-glow-primary flex flex-col">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono uppercase tracking-wider text-[#A78BFA]">Pro Plan</span>
                <Badge tone="primary">Recommended</Badge>
              </div>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-4xl font-extrabold text-white">₹1.00</span>
                <span className="text-sm text-slate-300">test verification amount</span>
              </div>
              <p className="mt-3 text-sm text-slate-300">
                Remove daily limits and unlock the 24/7 Master Agent hourly daemon with verified Razorpay activation.
              </p>

              <ul className="mt-7 space-y-3 text-sm text-slate-100 flex-1">
                {PRO_FEATURES.map((f) => (
                  <li key={f} className="flex items-start gap-2.5">
                    <CheckCircle2 className="w-4 h-4 text-[#22C58B] shrink-0 mt-0.5" />
                    <span>{f}</span>
                  </li>
                ))}
              </ul>

              <Button
                size="lg"
                className="mt-8 w-full"
                onClick={handleSelectPro}
                icon={Sparkles}
              >
                {entitlement?.isPro
                  ? 'Pro Active — Manage Plan'
                  : authenticated
                  ? 'Proceed to ₹1.00 Checkout'
                  : 'Upgrade to Pro (₹1 Test)'}
              </Button>
            </div>
          </div>
        </div>
      </section>
    </MarketingLayout>
  );
}
