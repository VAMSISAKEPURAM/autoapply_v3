import React, { useState } from 'react';
import { Play, Pause, Clock, CheckCircle2, Film, Layers } from 'lucide-react';
import { MarketingLayout } from '@/layouts/MarketingLayout';
import { Badge } from '@/components/common/Badge';

const CATEGORIES = [
  'All',
  'Getting Started',
  'Resume Configuration',
  'Connecting Job Platforms',
  'Running Automation',
  'Understanding AI Scores',
  'Pro Master Agent',
];

const TUTORIALS = [
  {
    id: 'tut-1',
    category: 'Getting Started',
    title: 'Workspace Walkthrough & Account Setup',
    duration: '04:15',
    progress: 100,
    description:
      'Tour the AutoApply AI workspace, daily quota meter, and 3-step onboarding flow from account creation to your first run.',
    videoUrl: null,
  },
  {
    id: 'tut-2',
    category: 'Resume Configuration',
    title: 'Parsing PDF/DOCX Resumes & Target Preferences',
    duration: '05:30',
    progress: 65,
    description:
      'Upload your resume, inspect extracted skills and experience metadata, and configure target roles, cities, CTC, and notice period.',
    videoUrl: null,
  },
  {
    id: 'tut-3',
    category: 'Connecting Job Platforms',
    title: 'Interactive Browser Login & Session Capture',
    duration: '03:45',
    progress: 40,
    description:
      'Launch visible Chromium login windows for Naukri, LinkedIn, Indeed, Foundit, Shine, and Instahyre to save encrypted session cookies.',
    videoUrl: null,
  },
  {
    id: 'tut-4',
    category: 'Running Automation',
    title: 'Full Pipeline vs. Modular Scrape, Rank & Apply',
    duration: '06:10',
    progress: 20,
    description:
      'Learn when to use Scrape Only, Groq AI Score, or Apply Qualified, plus how to monitor the live execution terminal and emergency stop.',
    videoUrl: null,
  },
  {
    id: 'tut-5',
    category: 'Understanding AI Scores',
    title: 'How Groq LLM Evaluates Candidate Fit (0–100)',
    duration: '04:50',
    progress: 0,
    description:
      'Understand how openai/gpt-oss-120b compares job descriptions to your resume text and how minimum score thresholds filter noise.',
    videoUrl: null,
  },
  {
    id: 'tut-6',
    category: 'Pro Master Agent',
    title: 'Configuring the 24/7 Hourly Background Daemon',
    duration: '05:05',
    progress: 0,
    description:
      'Activate the 24/7 Master Agent on Pro, monitor cycle phases, trigger immediate out-of-band cycles, and export Excel audit reports.',
    videoUrl: null,
  },
];

export function TutorialsPage() {
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [activeTutorial, setActiveTutorial] = useState(TUTORIALS[0]);
  const [isPlaying, setIsPlaying] = useState(false);

  const filtered =
    selectedCategory === 'All'
      ? TUTORIALS
      : TUTORIALS.filter((t) => t.category === selectedCategory);

  return (
    <MarketingLayout>
      <section className="pt-16 pb-10 border-b border-white/[0.06] grid-backdrop">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <Badge tone="primary" className="mb-3">Video Learning Center</Badge>
          <h1 className="text-3xl sm:text-5xl font-extrabold text-white tracking-tight">
            Master AutoApply AI step by step
          </h1>
          <p className="mt-3 text-slate-400 max-w-2xl text-sm sm:text-base">
            Structured walkthroughs covering resume parsing, portal session capture, Groq LLM scoring, and 24/7 autonomous scheduling.
          </p>

          <div className="mt-7 flex flex-wrap gap-2">
            {CATEGORIES.map((cat) => (
              <button
                key={cat}
                onClick={() => setSelectedCategory(cat)}
                className={`px-3.5 py-1.5 rounded-xl text-xs font-medium border transition-colors ${
                  selectedCategory === cat
                    ? 'bg-[#7567FF] text-white border-[#7567FF]'
                    : 'bg-[#121A2B] text-slate-300 border-white/[0.08] hover:border-white/[0.18]'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>
      </section>

      <section className="py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-8">
          {/* Active Video Player */}
          <div className="lg:col-span-7 space-y-4">
            <div className="surface-panel overflow-hidden">
              <div className="relative aspect-video bg-[#080B14] flex flex-col items-center justify-center p-6 text-center border-b border-white/[0.08]">
                {activeTutorial.videoUrl ? (
                  <video src={activeTutorial.videoUrl} controls className="w-full h-full object-cover" />
                ) : (
                  <>
                    <div className="w-16 h-16 rounded-2xl bg-[#7567FF]/20 border border-[#7567FF]/40 flex items-center justify-center text-[#A78BFA] mb-4">
                      <Film className="w-7 h-7" />
                    </div>
                    <Badge tone="cyan" className="mb-2">{activeTutorial.category}</Badge>
                    <h2 className="text-lg sm:text-xl font-bold text-white max-w-md">
                      {activeTutorial.title}
                    </h2>
                    <p className="text-xs text-slate-400 mt-2 max-w-md">
                      Interactive walkthrough player ready. Configure video asset URL in tutorial registry to stream recorded screencasts.
                    </p>
                    <button
                      onClick={() => setIsPlaying((p) => !p)}
                      className="mt-5 inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#7567FF] hover:bg-[#6758F5] text-white text-xs font-semibold transition-colors"
                    >
                      {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                      {isPlaying ? 'Pause Preview' : 'Play Walkthrough Preview'}
                    </button>
                  </>
                )}
              </div>

              <div className="p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-xs text-slate-400 font-mono">
                    <Clock className="w-3.5 h-3.5 text-[#35C8F4]" />
                    Duration: {activeTutorial.duration}
                  </div>
                  <div className="text-xs font-mono text-slate-400">
                    Progress: {activeTutorial.progress}%
                  </div>
                </div>
                <div className="w-full h-1.5 rounded-full bg-[#080B14] overflow-hidden">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-[#7567FF] to-[#22C58B] transition-all duration-300"
                    style={{ width: `${isPlaying ? Math.max(activeTutorial.progress, 45) : activeTutorial.progress}%` }}
                  />
                </div>
                <p className="text-sm text-slate-300 leading-relaxed pt-1">
                  {activeTutorial.description}
                </p>
              </div>
            </div>
          </div>

          {/* Tutorial Playlist */}
          <div className="lg:col-span-5 space-y-3">
            <div className="flex items-center justify-between text-xs font-mono uppercase tracking-wider text-slate-400 mb-2">
              <span className="inline-flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5 text-[#A78BFA]" /> Modules ({filtered.length})
              </span>
            </div>

            {filtered.map((tut) => {
              const active = tut.id === activeTutorial.id;
              return (
                <button
                  key={tut.id}
                  onClick={() => {
                    setActiveTutorial(tut);
                    setIsPlaying(false);
                  }}
                  className={`w-full text-left p-4 rounded-xl border transition-all ${
                    active
                      ? 'bg-[#151F33] border-[#7567FF]/50 shadow-glow-primary'
                      : 'bg-[#121A2B]/80 border-white/[0.08] hover:border-white/[0.16]'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] font-mono text-[#35C8F4]">{tut.category}</span>
                    <span className="text-[11px] font-mono text-slate-400 inline-flex items-center gap-1">
                      <Clock className="w-3 h-3" /> {tut.duration}
                    </span>
                  </div>
                  <h3 className="text-sm font-semibold text-white mt-1.5">{tut.title}</h3>
                  <p className="text-xs text-slate-400 mt-1 line-clamp-2">{tut.description}</p>
                  <div className="mt-3 flex items-center justify-between text-[11px]">
                    <span className="text-slate-500">Completion</span>
                    <span className="inline-flex items-center gap-1 text-[#22C58B] font-mono">
                      {tut.progress === 100 && <CheckCircle2 className="w-3 h-3" />}
                      {tut.progress}%
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </section>
    </MarketingLayout>
  );
}
