import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  Clock,
  Cpu,
  FileSpreadsheet,
  Globe,
  Layers,
  Lock,
  MessageSquare,
  Play,
  ShieldCheck,
  Sparkles,
  Target,
  Terminal,
  Zap,
} from 'lucide-react';
import { MarketingLayout } from '@/layouts/MarketingLayout';
import { HeroDemo } from '@/components/marketing/HeroDemo';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { useAuth } from '@/context/AuthContext';

const PLATFORMS = [
  { name: 'Naukri.com', tag: 'India #1 Portal', color: 'from-blue-500/20 to-cyan-500/10 border-blue-500/25' },
  { name: 'LinkedIn', tag: 'Easy Apply & Direct', color: 'from-sky-500/20 to-indigo-500/10 border-sky-500/25' },
  { name: 'Indeed', tag: 'Global Aggregator', color: 'from-indigo-500/20 to-purple-500/10 border-indigo-500/25' },
  { name: 'Foundit', tag: 'Tech & Enterprise', color: 'from-purple-500/20 to-pink-500/10 border-purple-500/25' },
  { name: 'Shine.com', tag: 'Fast-Track Roles', color: 'from-amber-500/20 to-orange-500/10 border-amber-500/25' },
  { name: 'Instahyre', tag: 'Curated Startups', color: 'from-emerald-500/20 to-teal-500/10 border-emerald-500/25' },
];

const CORE_FEATURES = [
  {
    icon: Cpu,
    title: 'Groq LLM Fit Scoring',
    desc: 'Evaluates every job description against your resume with 0–100 relevance scoring and clear justification.',
    accent: 'text-[#A78BFA] bg-[#7567FF]/15 border-[#7567FF]/30',
  },
  {
    icon: MessageSquare,
    title: 'Automated Screening Q&A',
    desc: 'Answers recruiter screening forms, experience sliders, CTC fields, and notice period prompts from your verified profile.',
    accent: 'text-[#35C8F4] bg-[#35C8F4]/15 border-[#35C8F4]/30',
  },
  {
    icon: Clock,
    title: '24/7 Master Agent Daemon',
    desc: 'Runs scheduled hourly discovery, scoring, and application cycles continuously in the background.',
    accent: 'text-[#22C58B] bg-[#22C58B]/15 border-[#22C58B]/30',
  },
  {
    icon: ShieldCheck,
    title: 'Human-Like Stealth Engine',
    desc: 'Playwright browser automation with randomized delays, realistic input cadence, and local encrypted session cookies.',
    accent: 'text-[#F5B942] bg-[#F5B942]/15 border-[#F5B942]/30',
  },
  {
    icon: Terminal,
    title: 'Live Execution Console',
    desc: 'Stream real-time scraping, scoring, and submission logs with category filters and emergency stop control.',
    accent: 'text-[#35C8F4] bg-[#35C8F4]/15 border-[#35C8F4]/30',
  },
  {
    icon: FileSpreadsheet,
    title: 'Audit Trail & Excel Export',
    desc: 'Every submitted application is tracked in SQLite with status history, screenshot proof, and 1-click Excel export.',
    accent: 'text-[#22C58B] bg-[#22C58B]/15 border-[#22C58B]/30',
  },
];

const STEPS = [
  { num: '01', title: 'Create Account', desc: 'Choose Free or Pro and initialize your isolated workspace.' },
  { num: '02', title: 'Upload Resume', desc: 'Drop PDF, DOCX, or TXT to extract skills, experience, and targets.' },
  { num: '03', title: 'Connect Portals', desc: 'Sign in once via visible browser for OTP/CAPTCHA session capture.' },
  { num: '04', title: 'Run AI Agent', desc: 'Execute Scrape, Groq Fit Score, and Auto-Apply or start the 24/7 daemon.' },
  { num: '05', title: 'Track & Export', desc: 'Review qualified roles, inspect proof, and download Excel reports.' },
];

export function LandingPage() {
  const { authenticated } = useAuth();
  const navigate = useNavigate();

  const handleStart = () => {
    navigate(authenticated ? '/app/overview' : '/register');
  };

  return (
    <MarketingLayout>
      {/* 1. Hero Section */}
      <section className="relative overflow-hidden pt-16 pb-24 lg:pt-24 lg:pb-32 grid-backdrop">
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[900px] h-[420px] bg-gradient-to-b from-[#7567FF]/15 via-[#35C8F4]/5 to-transparent blur-3xl pointer-events-none" />

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="text-center max-w-4xl mx-auto"
          >
            <Badge tone="primary" dot pulse className="mb-6">
              6 Verified Job Portals • Groq LLM Fit Scoring • 24/7 Automation
            </Badge>

            <h1 className="text-4xl sm:text-6xl lg:text-[64px] font-extrabold tracking-tight text-white leading-[1.06]">
              Your AI Career Agent.{' '}
              <span className="text-gradient-brand">Discover. Match. Apply.</span>
            </h1>

            <p className="mt-6 text-base sm:text-lg text-slate-300 max-w-2xl mx-auto leading-relaxed">
              Let intelligent automation handle repetitive job applications while you focus on preparing for your next opportunity.
            </p>

            <div className="mt-9 flex flex-col sm:flex-row items-center justify-center gap-3.5">
              <Button size="lg" onClick={handleStart} icon={Zap}>
                Start Applying Free
              </Button>
              <Button
                size="lg"
                variant="secondary"
                onClick={() => navigate('/how-it-works')}
                icon={Play}
              >
                Explore How It Works
              </Button>
            </div>

            <div className="mt-8 flex flex-wrap items-center justify-center gap-x-6 gap-y-2.5 text-xs sm:text-sm text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-[#22C58B]" /> Six supported job platforms
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-[#22C58B]" /> AI-powered job matching
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-[#22C58B]" /> Automated screening assistance
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-[#22C58B]" /> Application tracking
              </span>
            </div>
          </motion.div>

          <div className="mt-14">
            <HeroDemo />
          </div>
        </div>
      </section>

      {/* 2. Platform Compatibility Showcase */}
      <section className="py-20 border-t border-white/[0.06] bg-[#0D1220]/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-10">
            <div>
              <p className="text-xs font-mono uppercase tracking-widest text-[#35C8F4] mb-2">
                Multi-Portal Architecture
              </p>
              <h2 className="text-2xl sm:text-3xl font-bold text-white">
                Six recruitment ecosystems, one unified agent
              </h2>
            </div>
            <Link
              to="/features"
              className="text-sm font-medium text-[#A78BFA] hover:text-white inline-flex items-center gap-1.5"
            >
              Inspect portal adapters <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3.5">
            {PLATFORMS.map((p) => (
              <div
                key={p.name}
                className={`p-4 rounded-xl bg-gradient-to-br ${p.color} border backdrop-blur-sm transition-transform hover:-translate-y-0.5`}
              >
                <div className="flex items-center justify-between mb-3">
                  <Globe className="w-4 h-4 text-slate-200" />
                  <span className="w-2 h-2 rounded-full bg-[#22C58B]" />
                </div>
                <div className="text-sm font-semibold text-white">{p.name}</div>
                <div className="text-[11px] text-slate-400 mt-0.5">{p.tag}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 3. Intelligent Automation Features */}
      <section className="py-24 border-t border-white/[0.06]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <p className="text-xs font-mono uppercase tracking-widest text-[#A78BFA] mb-2">
              Core Capabilities
            </p>
            <h2 className="text-3xl sm:text-4xl font-bold text-white">
              Built like an autonomous engineering pipeline
            </h2>
            <p className="text-slate-400 mt-3 text-sm sm:text-base">
              Every stage from resume parsing to screening Q&amp;A and Excel reporting is observable, controllable, and backed by real execution logs.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {CORE_FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.title} className="surface-card-hover p-6 flex flex-col">
                  <div className={`w-10 h-10 rounded-xl border flex items-center justify-center mb-4 ${f.accent}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="text-base font-semibold text-white">{f.title}</h3>
                  <p className="text-sm text-slate-400 mt-2 leading-relaxed flex-1">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* 4. How the Platform Works + Workflow Visualization */}
      <section className="py-24 border-t border-white/[0.06] bg-[#0D1220]/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-12">
            <div>
              <p className="text-xs font-mono uppercase tracking-widest text-[#22C58B] mb-2">
                5-Step Execution Flow
              </p>
              <h2 className="text-3xl font-bold text-white">From resume upload to verified submission</h2>
            </div>
            <Button variant="secondary" size="sm" onClick={() => navigate('/how-it-works')} icon={ArrowRight}>
              Full Walkthrough
            </Button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {STEPS.map((s) => (
              <div key={s.num} className="surface-card p-5 relative overflow-hidden">
                <div className="text-xs font-mono font-bold text-[#7567FF] mb-3">STEP {s.num}</div>
                <h3 className="text-sm font-semibold text-white">{s.title}</h3>
                <p className="text-xs text-slate-400 mt-2 leading-relaxed">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5. Pricing Preview & Trust */}
      <section className="py-24 border-t border-white/[0.06]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-5 space-y-5">
              <p className="text-xs font-mono uppercase tracking-widest text-[#35C8F4]">
                Transparent Access
              </p>
              <h2 className="text-3xl font-bold text-white">
                Start free with 10 daily applications, or unlock 24/7 Pro
              </h2>
              <p className="text-sm text-slate-400 leading-relaxed">
                Test the complete autonomous pipeline on the Free tier. Upgrade to Pro using the ₹1.00 test verification checkout to enable unlimited applications and the hourly Master Agent.
              </p>
              <div className="space-y-2.5 pt-2">
                <div className="flex items-center gap-2.5 text-sm text-slate-300">
                  <Lock className="w-4 h-4 text-[#7567FF]" /> Zero portal passwords stored on servers
                </div>
                <div className="flex items-center gap-2.5 text-sm text-slate-300">
                  <ShieldCheck className="w-4 h-4 text-[#22C58B]" /> Cryptographic Razorpay HMAC verification
                </div>
                <div className="flex items-center gap-2.5 text-sm text-slate-300">
                  <Layers className="w-4 h-4 text-[#35C8F4]" /> Complete SQLite + Excel audit trail
                </div>
              </div>
              <div className="pt-2">
                <Button onClick={() => navigate('/pricing')} icon={ArrowRight}>
                  Compare Plans
                </Button>
              </div>
            </div>

            <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-5">
              <div className="surface-card p-6 flex flex-col">
                <div className="text-xs font-mono uppercase tracking-wider text-slate-400">Free Plan</div>
                <div className="mt-2 flex items-baseline gap-1.5">
                  <span className="text-3xl font-bold text-white">₹0</span>
                  <span className="text-xs text-slate-400">/ forever</span>
                </div>
                <ul className="mt-5 space-y-2.5 text-xs text-slate-300 flex-1">
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> 10 applications per day</li>
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> All 6 job portals</li>
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> Groq AI resume matching</li>
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> Excel reports</li>
                </ul>
                <Button
                  variant="secondary"
                  size="sm"
                  className="mt-6 w-full"
                  onClick={() => navigate('/register?plan=free')}
                >
                  Start Free
                </Button>
              </div>

              <div className="rounded-xl p-6 bg-gradient-to-b from-[#1A2140] to-[#121A2B] border border-[#7567FF]/45 shadow-glow-primary flex flex-col">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono uppercase tracking-wider text-[#A78BFA]">Pro Plan</span>
                  <Badge tone="primary">Test Verification</Badge>
                </div>
                <div className="mt-2 flex items-baseline gap-1.5">
                  <span className="text-3xl font-bold text-white">₹1.00</span>
                  <span className="text-xs text-slate-400">verification charge</span>
                </div>
                <ul className="mt-5 space-y-2.5 text-xs text-slate-200 flex-1">
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> Unlimited daily applications</li>
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> 24/7 Master Agent daemon</li>
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> Priority AI screening Q&amp;A</li>
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> Verified payment receipt</li>
                </ul>
                <Button
                  size="sm"
                  className="mt-6 w-full"
                  onClick={() => navigate('/register?plan=pro')}
                  icon={Sparkles}
                >
                  Unlock Pro (₹1 Test)
                </Button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 6. Final CTA */}
      <section className="py-20 border-t border-white/[0.06] bg-gradient-to-b from-[#0D1220] to-[#080B14]">
        <div className="max-w-4xl mx-auto px-4 text-center">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-[#7567FF]/15 border border-[#7567FF]/30 text-[#A78BFA] mb-5">
            <Bot className="w-6 h-6" />
          </div>
          <h2 className="text-3xl sm:text-4xl font-bold text-white">
            Deploy your autonomous job agent today
          </h2>
          <p className="text-slate-400 mt-3 max-w-xl mx-auto text-sm sm:text-base">
            Configure your resume, connect your portals, and let AutoApply AI discover, score, and apply with full transparency.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Button size="lg" onClick={handleStart} icon={Target}>
              Launch Workspace
            </Button>
            <Button size="lg" variant="secondary" onClick={() => navigate('/faq')}>
              Read FAQ
            </Button>
          </div>
        </div>
      </section>
    </MarketingLayout>
  );
}
