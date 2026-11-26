import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bot,
  Clock,
  Cpu,
  FileSpreadsheet,
  FileText,
  Globe,
  MessageSquare,
  Search,
  ArrowRight,
  CheckCircle2,
} from 'lucide-react';
import { MarketingLayout } from '@/layouts/MarketingLayout';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';

const FEATURE_CATEGORIES = [
  {
    id: 'resume',
    icon: FileText,
    badge: 'Ingestion',
    title: 'AI Resume Intelligence',
    summary: 'Parse PDF, DOCX, and TXT resumes into structured candidate profiles automatically.',
    technical:
      'Extracts candidate name, contact details, total experience, technical skills cloud, and raw plain-text content synced directly to settings.yaml and resume.txt.',
    highlights: ['PDF, DOCX & TXT drag-and-drop', 'Automatic skills & experience extraction', 'Live plain-text editor with instant sync'],
  },
  {
    id: 'discovery',
    icon: Search,
    badge: 'Scraping',
    title: 'Smart Job Discovery',
    summary: 'Multi-portal Playwright scrapers search across your target roles, locations, and experience bands.',
    technical:
      'Respects strict experience matching, fresher eligibility (0–2 yrs), remote prioritization, and maximum job age filters before persisting deduplicated listings to SQLite.',
    highlights: ['Role & city keyword matching', 'Strict city & remote priority toggles', 'Deduplicated SQLite job store'],
  },
  {
    id: 'groq',
    icon: Cpu,
    badge: 'LLM Scoring',
    title: 'Groq AI Matching Engine',
    summary: 'High-speed openai/gpt-oss-120b evaluation scores every job description from 0 to 100.',
    technical:
      'Compares full job requirements against your resume text to generate an objective fit score and human-readable justification, filtering out irrelevant listings below your threshold.',
    highlights: ['0–100 integer relevance scoring', 'Configurable qualification threshold', 'Transparent AI match reasoning'],
  },
  {
    id: 'screening',
    icon: MessageSquare,
    badge: 'Screening Q&A',
    title: 'Automated Screening Answers',
    summary: 'Handles employer screening modals, numeric inputs, dropdowns, and radio prompts accurately.',
    technical:
      'Uses your verified CTC, notice period, experience years, and resume context to answer recruiter questions without hallucinating credentials.',
    highlights: ['Numeric, radio, checkbox & text fields', 'Grounded in your saved profile', 'Zero fabricated experience claims'],
  },
  {
    id: 'platforms',
    icon: Globe,
    badge: '6 Portals',
    title: 'Multi-Platform Integration',
    summary: 'Unified adapters for Naukri, LinkedIn, Indeed, Foundit, Shine, and Instahyre.',
    technical:
      'Interactive visible browser login lets you complete OTP/CAPTCHA challenges manually while capturing encrypted session cookies locally—never storing your portal passwords.',
    highlights: ['6 dedicated portal adapters', '1-click visible browser login', 'Per-platform session reset'],
  },
  {
    id: 'engine',
    icon: Bot,
    badge: 'Execution',
    title: 'Autonomous Application Engine',
    summary: 'Run the full Scrape → Score → Apply pipeline or trigger individual modules on demand.',
    technical:
      'Spawns isolated background processes with real-time stdout streaming, category log filtering, and an emergency stop control for immediate termination.',
    highlights: ['Full pipeline or modular runs', 'Dry-run simulation support', 'Emergency subprocess stop'],
  },
  {
    id: 'daemon',
    icon: Clock,
    badge: 'Pro 24/7',
    title: '24/7 Master Agent',
    summary: 'Continuous hourly background scheduler that discovers and applies around the clock.',
    technical:
      'Thread-safe background daemon tracks current cycle phase, next scheduled run countdown, completed cycle count, and supports out-of-band manual cycle triggers.',
    highlights: ['Hourly automated cycles', 'Trigger cycle now override', 'Live phase & countdown telemetry'],
  },
  {
    id: 'analytics',
    icon: BarChart3,
    badge: 'Telemetry',
    title: 'Application Analytics',
    summary: 'Inspect your pipeline funnel, score distribution, and platform breakdown from real database records.',
    technical:
      'Aggregates live counts across Discovered, Scored, Qualified, and Applied stages alongside per-platform performance metrics.',
    highlights: ['Real-time pipeline funnel', 'AI score distribution charts', 'Platform conversion breakdown'],
  },
  {
    id: 'excel',
    icon: FileSpreadsheet,
    badge: 'Reporting',
    title: 'Excel Reporting',
    summary: 'Generate styled Excel workbooks of every tracked job and application status.',
    technical:
      'Exports job_applications.xlsx directly from the SQLite database with timestamps, fit scores, platform tags, and submission notes.',
    highlights: ['1-click .xlsx download', 'Synced with manual status edits', 'Complete audit history'],
  },
];

export function FeaturesPage() {
  const [activeId, setActiveId] = useState(FEATURE_CATEGORIES[0].id);
  const navigate = useNavigate();

  return (
    <MarketingLayout>
      <section className="pt-16 pb-12 border-b border-white/[0.06] grid-backdrop">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <Badge tone="cyan" className="mb-4">Platform Architecture</Badge>
          <h1 className="text-4xl sm:text-5xl font-extrabold text-white tracking-tight">
            Every module engineered for autonomous precision
          </h1>
          <p className="mt-4 text-slate-400 max-w-2xl mx-auto text-base">
            Explore the nine core subsystems powering AutoApply AI—from resume parsing and Groq LLM scoring to 24/7 scheduling and Excel auditing.
          </p>
        </div>
      </section>

      <section className="py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
          {FEATURE_CATEGORIES.map((feat, idx) => {
            const Icon = feat.icon;
            const isEven = idx % 2 === 0;
            const isSelected = activeId === feat.id;

            return (
              <div
                key={feat.id}
                onMouseEnter={() => setActiveId(feat.id)}
                className={`rounded-2xl border p-6 sm:p-8 transition-all duration-200 ${
                  isSelected
                    ? 'bg-[#151F33] border-[#7567FF]/40 shadow-glow-primary'
                    : 'bg-[#121A2B]/80 border-white/[0.08]'
                }`}
              >
                <div className={`grid grid-cols-1 lg:grid-cols-12 gap-8 items-center`}>
                  <div className={`lg:col-span-7 space-y-4 ${isEven ? '' : 'lg:order-2'}`}>
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-xl bg-[#7567FF]/15 border border-[#7567FF]/30 flex items-center justify-center text-[#A78BFA]">
                        <Icon className="w-5 h-5" />
                      </div>
                      <Badge tone="primary">{feat.badge}</Badge>
                    </div>
                    <h2 className="text-2xl font-bold text-white">{feat.title}</h2>
                    <p className="text-slate-300 text-sm sm:text-base leading-relaxed">{feat.summary}</p>
                    <p className="text-xs sm:text-sm text-slate-400 leading-relaxed font-mono bg-[#080B14]/80 p-4 rounded-xl border border-white/[0.06]">
                      {feat.technical}
                    </p>
                  </div>

                  <div className={`lg:col-span-5 ${isEven ? '' : 'lg:order-1'}`}>
                    <div className="p-5 rounded-xl bg-[#0D1220] border border-white/[0.08] space-y-3">
                      <div className="text-xs font-mono uppercase tracking-wider text-slate-400">
                        Key Capabilities
                      </div>
                      {feat.highlights.map((h) => (
                        <div
                          key={h}
                          className="flex items-center gap-2.5 p-3 rounded-lg bg-[#151F33]/80 border border-white/[0.06] text-sm text-slate-200"
                        >
                          <CheckCircle2 className="w-4 h-4 text-[#22C58B] shrink-0" />
                          <span>{h}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}

          <div className="pt-6 text-center">
            <Button size="lg" onClick={() => navigate('/register')} icon={ArrowRight}>
              Create Free Account
            </Button>
          </div>
        </div>
      </section>
    </MarketingLayout>
  );
}
