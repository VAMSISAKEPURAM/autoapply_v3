import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Eye, EyeOff, Lock, Mail, User, ArrowRight, CheckCircle2, Cpu, ShieldCheck } from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';

export function AuthPage({ mode = 'login' }) {
  const isRegister = mode === 'register';
  const [searchParams] = useSearchParams();
  const initialPlan = searchParams.get('plan') === 'pro' ? 'pro' : 'free';

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [plan, setPlan] = useState(initialPlan);
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const { authenticated, login, register } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();

  useEffect(() => {
    if (authenticated) {
      navigate('/app/overview', { replace: true });
    }
  }, [authenticated, navigate]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (isRegister && !name.trim()) {
      setError('Please enter your full name.');
      return;
    }
    if (!email.trim() || !email.includes('@')) {
      setError('Please enter a valid email address.');
      return;
    }
    if (password.length < 6) {
      setError('Password must be at least 6 characters.');
      return;
    }

    setSubmitting(true);
    try {
      if (isRegister) {
        await register(name.trim(), email.trim(), password, plan);
        toast('Account created! Welcome to AutoApply AI.', 'success');
        if (plan === 'pro') {
          navigate('/checkout', { replace: true });
        } else {
          navigate('/app/overview', { replace: true });
        }
      } else {
        await login(email.trim(), password);
        toast('Signed in successfully.', 'success');
        navigate('/app/overview', { replace: true });
      }
    } catch (err) {
      setError(err.message || 'Authentication failed. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-[#080B14] text-slate-100">
      {/* Left Column: Brand & AI Automation Illustration */}
      <div className="hidden lg:flex lg:col-span-5 relative flex-col justify-between p-10 bg-gradient-to-br from-[#0D1220] via-[#10172A] to-[#080B14] border-r border-white/[0.08] overflow-hidden">
        <div className="absolute -top-28 -left-28 w-96 h-96 rounded-full bg-[#7567FF]/15 blur-3xl pointer-events-none" />
        <div className="absolute -bottom-28 -right-28 w-96 h-96 rounded-full bg-[#35C8F4]/10 blur-3xl pointer-events-none" />

        <div className="relative z-10">
          <BrandLogo to="/landing" />
        </div>

        <div className="relative z-10 space-y-6 my-auto">
          <Badge tone="primary" dot>Autonomous Career Infrastructure</Badge>
          <h1 className="text-3xl font-extrabold text-white leading-tight">
            Let AI handle the repetitive job hunt while you prepare for interviews.
          </h1>
          <p className="text-sm text-slate-400 leading-relaxed">
            Parse your resume, connect up to 6 job portals securely, score roles with Groq LLM, and track every application with Excel audit logs.
          </p>

          {/* Abstract AI Pipeline Visual */}
          <div className="p-5 rounded-2xl bg-[#121A2B]/90 border border-white/[0.08] space-y-3">
            <div className="flex items-center justify-between text-xs font-mono text-slate-400">
              <span className="inline-flex items-center gap-1.5 text-[#A78BFA]">
                <Cpu className="w-3.5 h-3.5" /> Pipeline Ready
              </span>
              <span className="text-[#22C58B]">HTTP-Only Auth</span>
            </div>
            <div className="space-y-2 text-xs text-slate-300">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#22C58B]" /> 6 Verified Job Portal Adapters
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#22C58B]" /> Groq Neural Fit Scoring (0–100)
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#22C58B]" /> Zero Portal Passwords Stored
              </div>
            </div>
          </div>
        </div>

        <div className="relative z-10 flex items-center gap-2 text-xs text-slate-500">
          <ShieldCheck className="w-4 h-4 text-[#22C58B]" />
          <span>Encrypted session cookies • Instant workspace initialization</span>
        </div>
      </div>

      {/* Right Column: Auth Form */}
      <div className="lg:col-span-7 flex flex-col justify-center items-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-6">
          <div className="lg:hidden mb-4">
            <BrandLogo to="/landing" />
          </div>

          <div>
            <h2 className="text-2xl sm:text-3xl font-bold text-white">
              {isRegister ? 'Create your account' : 'Welcome back'}
            </h2>
            <p className="text-sm text-slate-400 mt-1.5">
              {isRegister
                ? 'Start your autonomous job search workspace in seconds.'
                : 'Sign in to access your AutoApply AI workspace.'}
            </p>
          </div>

          {isRegister && (
            <div className="p-1.5 rounded-xl bg-[#0D1220] border border-white/[0.08] grid grid-cols-2 gap-1.5">
              <button
                type="button"
                onClick={() => setPlan('free')}
                className={`py-2 px-3 rounded-lg text-xs font-semibold transition-all ${
                  plan === 'free'
                    ? 'bg-[#151F33] text-white border border-white/[0.12]'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                Free Plan (₹0)
              </button>
              <button
                type="button"
                onClick={() => setPlan('pro')}
                className={`py-2 px-3 rounded-lg text-xs font-semibold transition-all ${
                  plan === 'pro'
                    ? 'bg-[#7567FF]/25 text-[#A78BFA] border border-[#7567FF]/40'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                Pro Plan (₹1 Test)
              </button>
            </div>
          )}

          {error && (
            <div className="p-3.5 rounded-xl bg-[#F16D78]/10 border border-[#F16D78]/30 text-xs sm:text-sm text-[#F16D78]">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {isRegister && (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Full Name
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Rahul Sharma"
                    className="input-field pl-10"
                    required
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="candidate@example.com"
                  className="input-field pl-10"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 6 characters"
                  className="input-field pl-10 pr-10"
                  required
                  minLength={6}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <Button type="submit" size="lg" loading={submitting} className="w-full" icon={ArrowRight}>
              {isRegister
                ? plan === 'pro'
                  ? 'Create Account & Continue to Checkout'
                  : 'Create Free Account'
                : 'Sign In to Workspace'}
            </Button>
          </form>

          <div className="text-center text-sm text-slate-400 pt-2">
            {isRegister ? (
              <>
                Already have an account?{' '}
                <Link to="/login" className="text-[#A78BFA] hover:text-white font-medium">
                  Sign In
                </Link>
              </>
            ) : (
              <>
                Don&apos;t have an account?{' '}
                <Link to="/register" className="text-[#A78BFA] hover:text-white font-medium">
                  Create Account
                </Link>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
