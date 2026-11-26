import React, { useState } from 'react';
import { ChevronDown, Search } from 'lucide-react';
import { MarketingLayout } from '@/layouts/MarketingLayout';
import { Badge } from '@/components/common/Badge';

const FAQ_CATEGORIES = [
  'All',
  'General',
  'Accounts',
  'Job Platforms',
  'Automation',
  'AI Matching',
  'Payments',
  'Privacy and Security',
];

const FAQS = [
  {
    category: 'General',
    q: 'What is AutoApply AI?',
    a: 'AutoApply AI is an autonomous job application SaaS platform that parses your resume, discovers jobs across 6 major portals, scores fit using Groq LLM, answers screening questions, and logs every application to SQLite and Excel.',
  },
  {
    category: 'Job Platforms',
    q: 'Which job platforms are supported?',
    a: 'AutoApply AI supports Naukri, LinkedIn, Indeed, Foundit, Shine, and Instahyre with dedicated browser automation adapters.',
  },
  {
    category: 'Job Platforms',
    q: 'How do I connect my job portal accounts?',
    a: 'From the Job Platforms page in your workspace, click Launch Login on any portal. A visible Chrome window opens so you can log in manually and complete any OTP or CAPTCHA. The backend then saves your session cookies locally.',
  },
  {
    category: 'Privacy and Security',
    q: 'Are my portal passwords stored on your servers?',
    a: 'No. We never ask for or store your job portal passwords. Authentication happens directly in the visible browser window and only session cookies are persisted locally.',
  },
  {
    category: 'AI Matching',
    q: 'How does Groq LLM fit scoring work?',
    a: 'Each discovered job description is evaluated against your uploaded resume text using Groq (openai/gpt-oss-120b), producing a 0–100 relevance score and reasoning. Only jobs meeting your threshold are queued for application.',
  },
  {
    category: 'Automation',
    q: 'How does the AI answer employer screening questions?',
    a: 'Screening prompts (experience years, current/expected CTC, notice period, and role-specific questions) are answered using your verified candidate profile and resume data.',
  },
  {
    category: 'Accounts',
    q: 'How does the Free plan daily limit work?',
    a: 'Free accounts can submit up to 10 automated applications per day. Your quota automatically replenishes at 00:00 IST every night.',
  },
  {
    category: 'Payments',
    q: 'Why is the Pro tier priced at ₹1.00?',
    a: 'The ₹1.00 charge is a Razorpay test verification amount used to validate real order creation and cryptographic HMAC signature verification before activating Pro entitlements.',
  },
  {
    category: 'Automation',
    q: 'What is the 24/7 Master Agent?',
    a: 'Available on Pro, the 24/7 Master Agent runs an hourly background scheduler that automatically scrapes new postings, scores them with Groq, applies to qualified matches, and updates your Excel report.',
  },
];

export function FaqPage() {
  const [category, setCategory] = useState('All');
  const [query, setQuery] = useState('');
  const [openIdx, setOpenIdx] = useState(0);

  const filtered = FAQS.filter((item) => {
    const matchCat = category === 'All' || item.category === category;
    const matchQuery =
      !query.trim() ||
      item.q.toLowerCase().includes(query.toLowerCase()) ||
      item.a.toLowerCase().includes(query.toLowerCase());
    return matchCat && matchQuery;
  });

  return (
    <MarketingLayout>
      <section className="pt-16 pb-10 border-b border-white/[0.06] grid-backdrop">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 text-center">
          <Badge tone="cyan" className="mb-4">Knowledge Base</Badge>
          <h1 className="text-4xl sm:text-5xl font-extrabold text-white tracking-tight">
            Frequently Asked Questions
          </h1>
          <p className="mt-3 text-slate-400 text-base">
            Everything you need to know about portal sessions, Groq scoring, quotas, and Razorpay verification.
          </p>

          <div className="mt-7 max-w-lg mx-auto relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search questions..."
              className="input-field pl-10"
            />
          </div>

          <div className="mt-5 flex flex-wrap justify-center gap-2">
            {FAQ_CATEGORIES.map((cat) => (
              <button
                key={cat}
                onClick={() => setCategory(cat)}
                className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition-colors ${
                  category === cat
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

      <section className="py-14">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 space-y-3">
          {filtered.length === 0 ? (
            <div className="surface-card p-8 text-center text-sm text-slate-400">
              No matching questions found for &ldquo;{query}&rdquo;.
            </div>
          ) : (
            filtered.map((item, idx) => {
              const isOpen = openIdx === idx;
              return (
                <div key={item.q} className="surface-card overflow-hidden">
                  <button
                    type="button"
                    aria-expanded={isOpen}
                    onClick={() => setOpenIdx(isOpen ? -1 : idx)}
                    className="w-full px-5 py-4 flex items-center justify-between gap-4 text-left hover:bg-white/[0.02] transition-colors"
                  >
                    <div>
                      <span className="text-[11px] font-mono text-[#A78BFA] block mb-0.5">
                        {item.category}
                      </span>
                      <span className="text-sm sm:text-base font-semibold text-white">{item.q}</span>
                    </div>
                    <ChevronDown
                      className={`w-4 h-4 text-slate-400 shrink-0 transition-transform duration-200 ${
                        isOpen ? 'rotate-180 text-white' : ''
                      }`}
                    />
                  </button>
                  {isOpen && (
                    <div className="px-5 pb-4 pt-1 text-sm text-slate-300 leading-relaxed border-t border-white/[0.05]">
                      {item.a}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </section>
    </MarketingLayout>
  );
}
