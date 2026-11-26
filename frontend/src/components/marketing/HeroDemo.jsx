import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  Activity,
  CheckCircle2,
  Cpu,
  Globe,
  Sparkles,
  Terminal,
  MessageSquare,
} from 'lucide-react';
import { Badge } from '@/components/common/Badge';

const DEMO_LOGS = [
  { tag: 'ENGINE', color: 'text-[#A78BFA]', text: 'Multi-portal scheduler initialized across 6 adapters' },
  { tag: 'SCRAPE', color: 'text-[#35C8F4]', text: 'Naukri & LinkedIn: 24 matching postings discovered' },
  { tag: 'GROQ', color: 'text-[#F5B942]', text: 'Evaluating JD #1042 against candidate resume (llama-3.3-70b)' },
  { tag: 'SCORE', color: 'text-[#22C58B]', text: 'Lead GenAI Engineer @ TechFlow -> 94% Fit (Qualified)' },
  { tag: 'APPLY', color: 'text-[#22C58B]', text: 'Screening Q&A resolved & application submitted + screenshot saved' },
];

const PORTALS = [
  { name: 'Naukri', active: true },
  { name: 'LinkedIn', active: true },
  { name: 'Indeed', active: true },
  { name: 'Foundit', active: true },
  { name: 'Shine', active: true },
  { name: 'Instahyre', active: true },
];

export function HeroDemo() {
  const [visibleCount, setVisibleCount] = useState(3);

  useEffect(() => {
    const timer = setInterval(() => {
      setVisibleCount((prev) => (prev >= DEMO_LOGS.length ? 2 : prev + 1));
    }, 2200);
    return () => clearInterval(timer);
  }, []);

  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, delay: 0.15 }}
      className="relative rounded-2xl border border-white/[0.1] bg-[#0D1220]/95 shadow-2xl overflow-hidden"
    >
      {/* Subtle top glow */}
      <div className="absolute -top-24 left-1/2 -translate-x-1/2 w-2/3 h-32 bg-[#7567FF]/20 blur-3xl pointer-events-none" />

      {/* Browser / App Chrome */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-white/[0.08] bg-[#121A2B]/90">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-[#F16D78]/80" />
          <span className="w-2.5 h-2.5 rounded-full bg-[#F5B942]/80" />
          <span className="w-2.5 h-2.5 rounded-full bg-[#22C58B]/80" />
          <span className="ml-3 text-xs font-mono text-slate-400 bg-[#080B14] px-3 py-1 rounded-md border border-white/[0.06]">
            autoapply.ai/app/automation
          </span>
        </div>
        <Badge tone="success" dot pulse>
          Autonomous Engine Active
        </Badge>
      </div>

      {/* Connected Portals Strip */}
      <div className="px-5 py-3 border-b border-white/[0.06] bg-[#080B14]/60 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <Globe className="w-3.5 h-3.5 text-[#35C8F4]" />
          <span>Connected Portals</span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {PORTALS.map((p) => (
            <span
              key={p.name}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-medium bg-[#151F33] text-slate-200 border border-white/[0.07]"
            >
              <span className="w-1.5 h-1.5 rounded-full bg-[#22C58B]" />
              {p.name}
            </span>
          ))}
        </div>
      </div>

      {/* Workspace Grid */}
      <div className="p-5 grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Left: Job Discovery + Fit Score */}
        <div className="lg:col-span-7 space-y-4">
          <div className="p-4 rounded-xl bg-[#151F33]/90 border border-white/[0.08] space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono uppercase tracking-wider text-[#35C8F4]">
                    LinkedIn • Remote
                  </span>
                  <Badge tone="success">Qualified</Badge>
                </div>
                <h4 className="text-base font-semibold text-white mt-1">
                  Senior AI / LLM Engineer
                </h4>
                <p className="text-xs text-slate-400">TechFlow Systems • Bengaluru / Remote</p>
              </div>
              <div className="text-right shrink-0">
                <div className="text-2xl font-bold font-mono text-[#22C58B]">94%</div>
                <div className="text-[10px] uppercase tracking-wider text-slate-400">Groq Fit Score</div>
              </div>
            </div>

            <div className="w-full h-1.5 rounded-full bg-[#080B14] overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: '94%' }}
                transition={{ duration: 1.2, ease: 'easeOut' }}
                className="h-full rounded-full bg-gradient-to-r from-[#7567FF] to-[#22C58B]"
              />
            </div>

            <div className="p-3 rounded-lg bg-[#0D1220] border border-white/[0.06] text-xs text-slate-300 leading-relaxed flex items-start gap-2.5">
              <Sparkles className="w-4 h-4 text-[#A78BFA] shrink-0 mt-0.5" />
              <span>
                Strong alignment in Python, FastAPI, PyTorch, and production LLM orchestration. Experience matches 3+ years requirement.
              </span>
            </div>
          </div>

          {/* Screening QA Box */}
          <div className="p-4 rounded-xl bg-[#121A2B] border border-white/[0.08] flex items-start gap-3">
            <div className="w-8 h-8 rounded-lg bg-[#7567FF]/15 border border-[#7567FF]/30 flex items-center justify-center text-[#A78BFA] shrink-0">
              <MessageSquare className="w-4 h-4" />
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-slate-300">Automated Screening Q&A</span>
                <span className="text-[11px] font-mono text-[#22C58B] inline-flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3" /> Verified from Resume
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-1">
                &ldquo;How many years of experience do you have with Python &amp; LLMs?&rdquo;
              </p>
              <div className="mt-1.5 inline-block px-2.5 py-1 rounded-md bg-[#080B14] border border-white/[0.08] text-xs font-mono text-[#35C8F4]">
                Answer: 3 Years (Notice: 15 Days)
              </div>
            </div>
          </div>
        </div>

        {/* Right: Execution Progress + Live Terminal */}
        <div className="lg:col-span-5 flex flex-col gap-4">
          <div className="p-4 rounded-xl bg-[#151F33]/90 border border-white/[0.08]">
            <div className="flex items-center justify-between text-xs mb-2">
              <span className="text-slate-300 font-medium inline-flex items-center gap-1.5">
                <Activity className="w-3.5 h-3.5 text-[#7567FF]" /> Pipeline Progress
              </span>
              <span className="font-mono text-slate-400">Apply Phase</span>
            </div>
            <div className="grid grid-cols-4 gap-1.5 text-center text-[11px] font-mono">
              <div className="py-1.5 rounded-lg bg-[#22C58B]/15 text-[#22C58B] border border-[#22C58B]/25">
                Scrape
              </div>
              <div className="py-1.5 rounded-lg bg-[#22C58B]/15 text-[#22C58B] border border-[#22C58B]/25">
                Score
              </div>
              <div className="py-1.5 rounded-lg bg-[#7567FF]/20 text-[#A78BFA] border border-[#7567FF]/40">
                Apply
              </div>
              <div className="py-1.5 rounded-lg bg-[#080B14] text-slate-500 border border-white/[0.06]">
                Export
              </div>
            </div>
          </div>

          <div className="flex-1 p-4 rounded-xl bg-[#080B14] border border-white/[0.08] font-mono text-[11.5px] flex flex-col">
            <div className="flex items-center justify-between pb-2.5 mb-2.5 border-b border-white/[0.06] text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <Terminal className="w-3.5 h-3.5 text-[#35C8F4]" /> execution.log
              </span>
              <span className="inline-flex items-center gap-1 text-[10px] text-[#22C58B]">
                <Cpu className="w-3 h-3" /> STREAMING
              </span>
            </div>
            <div className="space-y-2 flex-1">
              {DEMO_LOGS.slice(0, visibleCount).map((log, idx) => (
                <motion.div
                  key={idx}
                  initial={{ opacity: 0, x: -6 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="leading-relaxed"
                >
                  <span className={`${log.color} font-semibold`}>[{log.tag}]</span>{' '}
                  <span className="text-slate-300">{log.text}</span>
                </motion.div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
