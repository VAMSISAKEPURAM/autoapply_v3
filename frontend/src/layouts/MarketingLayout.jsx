import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { Menu, X, ArrowRight, ShieldCheck, Lock, Clock } from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { Button } from '@/components/common/Button';
import { useAuth } from '@/context/AuthContext';

const NAV_LINKS = [
  { to: '/landing', label: 'Product' },
  { to: '/features', label: 'Features' },
  { to: '/how-it-works', label: 'How It Works' },
  { to: '/tutorials', label: 'Tutorials' },
  { to: '/pricing', label: 'Pricing' },
  { to: '/faq', label: 'FAQ' },
];

export function MarketingLayout({ children }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { authenticated } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen flex flex-col bg-[#080B14] text-slate-100">
      {/* Sticky Header */}
      <header className="sticky top-0 z-40 glass-header">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <BrandLogo to="/landing" />

          <nav className="hidden lg:flex items-center gap-1">
            {NAV_LINKS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `px-3.5 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'text-white bg-white/[0.08]'
                      : 'text-slate-400 hover:text-white hover:bg-white/[0.04]'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden lg:flex items-center gap-3">
            {authenticated ? (
              <Button onClick={() => navigate('/app/overview')} icon={ArrowRight} size="sm">
                Open Workspace
              </Button>
            ) : (
              <>
                <Button variant="ghost" size="sm" onClick={() => navigate('/login')}>
                  Sign In
                </Button>
                <Button size="sm" onClick={() => navigate('/register')} icon={ArrowRight}>
                  Get Started
                </Button>
              </>
            )}
          </div>

          <button
            onClick={() => setMobileOpen((v) => !v)}
            className="lg:hidden p-2 rounded-lg text-slate-300 hover:text-white hover:bg-white/[0.06]"
            aria-label="Toggle navigation"
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {/* Mobile Drawer */}
        {mobileOpen && (
          <div className="lg:hidden border-t border-white/[0.08] bg-[#0D1220] px-4 py-4 space-y-2">
            {NAV_LINKS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `block px-3.5 py-2.5 rounded-xl text-sm font-medium ${
                    isActive ? 'bg-[#7567FF]/15 text-white' : 'text-slate-300 hover:bg-white/[0.04]'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
            <div className="pt-3 border-t border-white/[0.08] flex flex-col gap-2">
              {authenticated ? (
                <Button onClick={() => { setMobileOpen(false); navigate('/app/overview'); }}>
                  Open Workspace
                </Button>
              ) : (
                <>
                  <Button variant="secondary" onClick={() => { setMobileOpen(false); navigate('/login'); }}>
                    Sign In
                  </Button>
                  <Button onClick={() => { setMobileOpen(false); navigate('/register'); }}>
                    Get Started Free
                  </Button>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      {/* Professional Footer */}
      <footer className="border-t border-white/[0.08] bg-[#080B14] pt-16 pb-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-10 pb-12 border-b border-white/[0.08]">
            <div className="md:col-span-1 space-y-4">
              <BrandLogo to="/landing" />
              <p className="text-sm text-slate-400 leading-relaxed">
                Autonomous AI job discovery, Groq LLM fit scoring, and stealth multi-portal applications with full audit trails.
              </p>
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-300 mb-4">Product</h4>
              <ul className="space-y-2.5 text-sm text-slate-400">
                <li><Link to="/features" className="hover:text-white transition-colors">Features</Link></li>
                <li><Link to="/how-it-works" className="hover:text-white transition-colors">How It Works</Link></li>
                <li><Link to="/tutorials" className="hover:text-white transition-colors">Tutorials</Link></li>
                <li><Link to="/pricing" className="hover:text-white transition-colors">Pricing</Link></li>
              </ul>
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-300 mb-4">Supported Portals</h4>
              <ul className="space-y-2.5 text-sm text-slate-400">
                <li>Naukri.com</li>
                <li>LinkedIn Jobs</li>
                <li>Indeed</li>
                <li>Foundit, Shine & Instahyre</li>
              </ul>
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-300 mb-4">Legal &amp; Support</h4>
              <ul className="space-y-2.5 text-sm text-slate-400">
                <li><Link to="/terms" className="hover:text-white transition-colors">Terms of Service</Link></li>
                <li><Link to="/privacy" className="hover:text-white transition-colors">Privacy Policy</Link></li>
                <li><Link to="/refunds" className="hover:text-white transition-colors">Refund &amp; Cancellation</Link></li>
                <li><Link to="/contact" className="hover:text-white transition-colors">Contact Support</Link></li>
              </ul>
            </div>
          </div>

          <div className="pt-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500">
            <p>© {new Date().getFullYear()} AutoApply AI. All rights reserved.</p>
            <div className="flex flex-wrap items-center gap-5">
              <span className="inline-flex items-center gap-1.5 text-slate-400">
                <ShieldCheck className="w-3.5 h-3.5 text-[#22C58B]" /> Zero Password Storage
              </span>
              <span className="inline-flex items-center gap-1.5 text-slate-400">
                <Lock className="w-3.5 h-3.5 text-[#7567FF]" /> Encrypted Session Cookies
              </span>
              <span className="inline-flex items-center gap-1.5 text-slate-400">
                <Clock className="w-3.5 h-3.5 text-[#35C8F4]" /> Daily Quota Reset 00:00 IST
              </span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
