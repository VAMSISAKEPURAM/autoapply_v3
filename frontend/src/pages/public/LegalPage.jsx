import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldCheck, FileText, RefreshCcw, Mail } from 'lucide-react';
import { MarketingLayout } from '@/layouts/MarketingLayout';
import { Badge } from '@/components/common/Badge';

const LEGAL_CONTENT = {
  terms: {
    badge: 'Terms of Service',
    title: 'Terms & Conditions',
    icon: FileText,
    updated: 'November 2026',
    sections: [
      {
        heading: '1. Service Description',
        body: 'AutoApply AI provides desktop automation software for resume parsing, AI-based job relevance scoring, and assisted job application workflows. Resumes, portal session cookies, and job records remain stored locally on your device; only account authentication, subscription entitlements, and payment verification records are stored in our cloud database.',
      },
      {
        heading: '2. Acceptable Use & Third-Party Portals',
        body: 'You are responsible for ensuring your use of AutoApply AI complies with the terms of service of any third-party job portal (such as Naukri, LinkedIn, Indeed, Foundit, Shine, or Instahyre). AutoApply AI does not bypass CAPTCHAs, OTPs, or platform security controls and requires you to authenticate directly.',
      },
      {
        heading: '3. Subscriptions & Usage Limits',
        body: 'Free accounts are limited to 10 automated applications per day (resetting at 00:00 IST). Pro accounts unlock unlimited daily applications and 24/7 background scheduling upon verified payment or valid license activation.',
      },
    ],
  },
  privacy: {
    badge: 'Privacy Policy',
    title: 'Privacy & Data Protection',
    icon: ShieldCheck,
    updated: 'November 2026',
    sections: [
      {
        heading: '1. Data Stored in the Cloud',
        body: 'We store only your account name, email address, securely hashed password (Argon2id), subscription tier, daily application count, and Razorpay payment verification metadata.',
      },
      {
        heading: '2. Data Stored Locally on Your Device',
        body: 'Your uploaded resumes, extracted skills, target preferences, job portal session cookies, discovered job listings, application screenshots, and Excel reports are stored locally on your computer and are never sold or shared with third parties.',
      },
      {
        heading: '3. Payment Security',
        body: 'All payments are processed through Razorpay. We do not collect or store raw credit/debit card numbers, UPI PINs, or netbanking passwords.',
      },
      {
        heading: '4. Third-Party Processors, Your Rights & Grievance Officer (DPDP Act 2023)',
        body: 'When AI job ranking or screening Q&A is used, job descriptions and resume snippets are processed via Groq LLM API. Under India’s Digital Personal Data Protection Act, 2023 (DPDP Act) and IT Rules, you have the right to access, correct, or permanently delete your account data at any time. For data erasure or privacy grievances, contact our Grievance Officer at support@autoapplyai.in (response within 24–48 business hours).',
      },
    ],
  },
  refunds: {
    badge: 'Refund & Cancellation Policy',
    title: 'Refunds & Cancellations',
    icon: RefreshCcw,
    updated: 'November 2026',
    sections: [
      {
        heading: '1. Subscription Cancellation',
        body: 'You may cancel your subscription or stop using the Pro tier at any time from your workspace Subscription page or by contacting support.',
      },
      {
        heading: '2. Refund Eligibility',
        body: 'If you experience a verified billing error, duplicate charge, or technical failure preventing Pro activation within 7 days of purchase, contact support with your Razorpay Payment ID and Order ID for a full refund to your original payment method within 5–7 business days.',
      },
      {
        heading: '3. Test Verification Charges',
        body: 'The ₹1.00 verification charge shown during test/verification mode is used solely to validate Razorpay order creation and cryptographic signature verification.',
      },
    ],
  },
  contact: {
    badge: 'Support & Business Info',
    title: 'Contact Us',
    icon: Mail,
    updated: 'November 2026',
    sections: [
      {
        heading: '1. Customer & Billing Support',
        body: 'For billing inquiries, Razorpay order verification issues, license key assistance, or technical support, reach out to our team with your registered account email and Order ID.',
      },
      {
        heading: '2. Support Channels',
        body: 'Email: support@autoapplyai.in | Response Time: Within 24–48 business hours (Monday to Saturday, 10:00 AM – 6:00 PM IST).',
      },
    ],
  },
};

export function LegalPage({ type = 'terms' }) {
  const doc = LEGAL_CONTENT[type] || LEGAL_CONTENT.terms;
  const Icon = doc.icon;

  return (
    <MarketingLayout>
      <section className="pt-16 pb-10 border-b border-white/[0.06] grid-backdrop">
        <div className="max-w-4xl mx-auto px-4 sm:px-6">
          <Badge tone="primary" className="mb-3">{doc.badge}</Badge>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-[#7567FF]/15 border border-[#7567FF]/30 flex items-center justify-center text-[#A78BFA]">
              <Icon className="w-5 h-5" />
            </div>
            <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
              {doc.title}
            </h1>
          </div>
          <p className="mt-3 text-xs font-mono text-slate-400">Last updated: {doc.updated}</p>
        </div>
      </section>

      <section className="py-12">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 space-y-6">
          {doc.sections.map((sec) => (
            <div key={sec.heading} className="surface-card p-6 space-y-2">
              <h2 className="text-base font-bold text-white">{sec.heading}</h2>
              <p className="text-sm text-slate-300 leading-relaxed">{sec.body}</p>
            </div>
          ))}

          <div className="pt-4 flex flex-wrap gap-4 text-xs text-slate-400">
            <Link to="/terms" className="hover:text-white">Terms of Service</Link>
            <Link to="/privacy" className="hover:text-white">Privacy Policy</Link>
            <Link to="/refunds" className="hover:text-white">Refund &amp; Cancellation</Link>
            <Link to="/contact" className="hover:text-white">Contact Us</Link>
          </div>
        </div>
      </section>
    </MarketingLayout>
  );
}
