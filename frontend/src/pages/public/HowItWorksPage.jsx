import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  UserPlus,
  FileUp,
  Globe,
  Bot,
  BarChart3,
  ArrowRight,
  CheckCircle2,
} from 'lucide-react';
import { MarketingLayout } from '@/layouts/MarketingLayout';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';

const WORKFLOW_STEPS = [
  {
    step: '01',
    icon: UserPlus,
    title: 'Create your account',
    desc: 'Register with your name and email on the Free plan (10 applications/day) or select Pro (₹1.00 test verification) for unlimited 24/7 automation.',
    detail: 'HTTP-only cookie session • Isolated workspace state',
  },
  {
    step: '02',
    icon: FileUp,
    title: 'Upload and configure your resume',
    desc: 'Drag and drop your PDF, DOCX, or TXT resume. AutoApply AI extracts skills, experience, and contact info, then lets you fine-tune target roles, cities, CTC, and notice period.',
    detail: 'Synced to settings.yaml & resume.txt',
  },
  {
    step: '03',
    icon: Globe,
    title: 'Connect your job platforms',
    desc: 'Launch the interactive visible Chrome window for Naukri, LinkedIn, Indeed, Foundit, Shine, or Instahyre. Complete OTP or 2FA once—cookies are saved locally.',
    detail: 'Zero portal passwords stored on our servers',
  },
  {
    step: '04',
    icon: Bot,
    title: 'Configure and execute the AI agent',
    desc: 'Run the Full Pipeline or trigger individual Scrape, Groq AI Score, and Auto-Apply modules. Pro users can activate the 24/7 Master Agent for hourly background cycles.',
    detail: 'Live streaming terminal + Emergency Stop',
  },
  {
    step: '05',
    icon: BarChart3,
    title: 'Monitor applications and review reports',
    desc: 'Track every discovered, scored, and applied job in the Job Discoveries table, inspect submission proof, update statuses, and export styled Excel reports.',
    detail: 'SQLite persistence + job_applications.xlsx',
  },
];

export function HowItWorksPage() {
  const navigate = useNavigate();

  return (
    <MarketingLayout>
      <section className="pt-16 pb-12 border-b border-white/[0.06] grid-backdrop">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 text-center">
          <Badge tone="success" className="mb-4">5-Step Workflow</Badge>
          <h1 className="text-4xl sm:text-5xl font-extrabold text-white tracking-tight">
            How AutoApply AI works
          </h1>
          <p className="mt-4 text-slate-400 text-base">
            Go from raw resume to an autonomous multi-portal application pipeline in five structured steps.
          </p>
        </div>
      </section>

      <section className="py-16">
        <div className="max-w-4xl mx-auto px-4 sm:px-6">
          <div className="relative space-y-6 before:hidden sm:before:block before:absolute before:left-[27px] before:top-8 before:bottom-8 before:w-px before:bg-white/[0.1]">
            {WORKFLOW_STEPS.map((item) => {
              const Icon = item.icon;
              return (
                <div key={item.step} className="relative flex flex-col sm:flex-row gap-5">
                  <div className="w-14 h-14 rounded-2xl bg-[#151F33] border border-[#7567FF]/40 flex items-center justify-center text-[#A78BFA] shrink-0 z-10 shadow-glow-primary">
                    <Icon className="w-6 h-6" />
                  </div>
                  <div className="flex-1 surface-card p-6">
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                      <span className="text-xs font-mono font-bold text-[#35C8F4]">
                        STEP {item.step}
                      </span>
                      <span className="inline-flex items-center gap-1.5 text-xs text-slate-400">
                        <CheckCircle2 className="w-3.5 h-3.5 text-[#22C58B]" /> {item.detail}
                      </span>
                    </div>
                    <h2 className="text-xl font-bold text-white">{item.title}</h2>
                    <p className="mt-2 text-sm text-slate-300 leading-relaxed">{item.desc}</p>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="mt-12 text-center flex flex-wrap justify-center gap-3">
            <Button size="lg" onClick={() => navigate('/register')} icon={ArrowRight}>
              Start Step 1 Now
            </Button>
            <Button size="lg" variant="secondary" onClick={() => navigate('/tutorials')}>
              Watch Tutorials
            </Button>
          </div>
        </div>
      </section>
    </MarketingLayout>
  );
}
