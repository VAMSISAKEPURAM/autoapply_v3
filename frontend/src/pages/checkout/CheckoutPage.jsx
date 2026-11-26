import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  CheckCircle2,
  CreditCard,
  Lock,
  ShieldCheck,
  Sparkles,
  UserCheck,
} from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { api } from '@/services/apiClient';

const PRO_BENEFITS = [
  'Unlimited automated job applications (no 10/day cap)',
  '24/7 Master Agent hourly background daemon',
  'All 6 job portals: Naukri, LinkedIn, Indeed, Foundit, Shine, Instahyre',
  'Groq LLM neural fit scoring & automated screening Q&A',
  'Excel application audit reports & status tracking',
];

export function CheckoutPage() {
  const { user, entitlement, authenticated, loading, refreshAuth, logout } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();

  const [paying, setPaying] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!loading && !authenticated) {
      navigate('/register?plan=pro', { replace: true });
    }
  }, [loading, authenticated, navigate]);

  useEffect(() => {
    if (!loading && entitlement?.isPro) {
      navigate('/app/subscription', { replace: true });
    }
  }, [loading, entitlement, navigate]);

  const handlePay = async () => {
    setError('');
    setPaying(true);

    try {
      const orderData = await api.payments.createOrder('pro');
      if (!orderData?.order_id) {
        throw new Error('Failed to create Razorpay order.');
      }

      // If Razorpay SDK is loaded and real key is configured, open Razorpay Checkout
      if (window.Razorpay && !orderData.is_mock) {
        const options = {
          key: orderData.key_id,
          amount: orderData.amount,
          currency: orderData.currency || 'INR',
          name: 'AutoApply AI',
          description: 'Pro Tier Activation (₹1.00 Test Verification)',
          order_id: orderData.order_id,
          prefill: {
            name: user?.name || '',
            email: user?.email || '',
          },
          theme: {
            color: '#7567FF',
          },
          handler: async (response) => {
            setVerifying(true);
            try {
              const verifyRes = await api.payments.verify({
                razorpay_order_id: response.razorpay_order_id,
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_signature: response.razorpay_signature,
                plan: 'pro',
              });
              if (verifyRes?.success) {
                await refreshAuth();
                toast('Pro tier verified and activated!', 'success');
                navigate('/app/overview', { replace: true });
              } else {
                setError(verifyRes?.message || 'Payment verification failed.');
              }
            } catch (err) {
              setError(err.message || 'Cryptographic verification failed.');
            } finally {
              setVerifying(false);
              setPaying(false);
            }
          },
          modal: {
            ondismiss: () => {
              setPaying(false);
              toast('Checkout cancelled.', 'info');
            },
          },
        };

        const rzp = new window.Razorpay(options);
        rzp.on('payment.failed', (resp) => {
          setError(resp?.error?.description || 'Payment failed in Razorpay.');
          setPaying(false);
        });
        rzp.open();
      } else {
        // Test/mock order path when Razorpay keys are not configured on backend;
        // still goes through backend /api/payments/verify!
        setVerifying(true);
        const testPaymentId = `pay_test_${Date.now()}`;
        const verifyRes = await api.payments.verify({
          razorpay_order_id: orderData.order_id,
          razorpay_payment_id: testPaymentId,
          razorpay_signature: `mock_sig_${orderData.order_id}_${testPaymentId}`,
          plan: 'pro',
        });
        if (verifyRes?.success) {
          await refreshAuth();
          toast('Pro tier verified and activated!', 'success');
          navigate('/app/overview', { replace: true });
        } else {
          setError(verifyRes?.message || 'Backend verification rejected the test payment.');
        }
        setVerifying(false);
        setPaying(false);
      }
    } catch (err) {
      setError(err.message || 'Could not initiate checkout.');
      setPaying(false);
      setVerifying(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#080B14] flex items-center justify-center text-sm text-slate-400">
        Verifying session...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#080B14] text-slate-100 flex flex-col">
      <header className="glass-header px-6 py-4 flex items-center justify-between">
        <BrandLogo to="/landing" />
        <Link
          to="/app/overview"
          className="inline-flex items-center gap-1.5 text-xs sm:text-sm text-slate-300 hover:text-white transition-colors"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Workspace
        </Link>
      </header>

      <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-12 grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left: Pro Benefits & Account Info */}
        <div className="lg:col-span-7 space-y-6">
          <div>
            <Badge tone="primary" className="mb-3">Pro Tier Activation</Badge>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">
              Unlock Autonomous Pro Agent
            </h1>
            <p className="mt-2 text-sm text-slate-400 leading-relaxed">
              Complete the ₹1.00 test verification payment to activate unlimited applications and the 24/7 Master Agent scheduler.
            </p>
          </div>

          <div className="surface-card p-5 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-10 h-10 rounded-xl bg-[#7567FF]/15 border border-[#7567FF]/30 flex items-center justify-center text-[#A78BFA] shrink-0">
                <UserCheck className="w-5 h-5" />
              </div>
              <div className="min-w-0">
                <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400">
                  Signed In Account
                </div>
                <div className="text-sm font-semibold text-white truncate">
                  {user?.name} ({user?.email})
                </div>
              </div>
            </div>
            <Button
              variant="ghost"
              size="xs"
              onClick={async () => {
                await logout();
                navigate('/login');
              }}
            >
              Switch
            </Button>
          </div>

          <div className="surface-card p-6 space-y-3.5">
            <h2 className="text-xs font-mono uppercase tracking-wider text-[#A78BFA]">
              Included with Pro
            </h2>
            <ul className="space-y-3">
              {PRO_BENEFITS.map((b) => (
                <li key={b} className="flex items-start gap-2.5 text-sm text-slate-200">
                  <CheckCircle2 className="w-4 h-4 text-[#22C58B] shrink-0 mt-0.5" />
                  <span>{b}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="flex items-center gap-2.5 text-xs text-slate-400">
            <ShieldCheck className="w-4 h-4 text-[#22C58B] shrink-0" />
            <span>
              Pro entitlement is activated only after server-side cryptographic HMAC signature verification.
            </span>
          </div>
        </div>

        {/* Right: Order Summary */}
        <div className="lg:col-span-5">
          <div className="rounded-2xl p-6 bg-gradient-to-b from-[#1A2140] to-[#121A2B] border border-[#7567FF]/45 shadow-glow-primary space-y-5">
            <div className="flex items-center justify-between pb-4 border-b border-white/[0.08]">
              <div>
                <h2 className="text-lg font-bold text-white">Order Summary</h2>
                <p className="text-xs text-slate-400">Razorpay Official Checkout</p>
              </div>
              <Sparkles className="w-5 h-5 text-[#A78BFA]" />
            </div>

            <div className="space-y-2.5 text-sm">
              <div className="flex justify-between text-slate-300">
                <span>AutoApply AI Pro Verification</span>
                <span className="font-mono">₹1.00</span>
              </div>
              <div className="flex justify-between text-slate-400 text-xs">
                <span>Payment Methods</span>
                <span>UPI / QR, Cards, Netbanking</span>
              </div>
              <div className="pt-3 border-t border-white/[0.08] flex justify-between items-baseline">
                <span className="font-semibold text-white">Total Payable</span>
                <span className="text-2xl font-extrabold font-mono text-white">₹1.00 INR</span>
              </div>
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-[#F16D78]/15 border border-[#F16D78]/30 text-xs text-[#F16D78]">
                {error}
              </div>
            )}

            <Button
              size="lg"
              className="w-full"
              loading={paying || verifying}
              onClick={handlePay}
              icon={CreditCard}
            >
              {verifying
                ? 'Verifying Signature...'
                : paying
                ? 'Opening Razorpay...'
                : 'Pay ₹1.00 & Activate Pro'}
            </Button>

            <Button
              variant="secondary"
              size="sm"
              className="w-full"
              onClick={() => navigate('/app/overview')}
            >
              Continue with Free Plan (10/day)
            </Button>

            <div className="flex items-center justify-center gap-1.5 text-[11px] text-slate-400">
              <Lock className="w-3 h-3" /> Secured by Razorpay 256-bit Encryption
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
