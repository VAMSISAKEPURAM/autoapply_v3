import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { MotionConfig } from 'framer-motion';
import { AuthProvider, useAuth } from '@/context/AuthContext';
import { ToastProvider } from '@/context/ToastContext';

import { LandingPage } from '@/pages/public/LandingPage';
import { FeaturesPage } from '@/pages/public/FeaturesPage';
import { HowItWorksPage } from '@/pages/public/HowItWorksPage';
import { TutorialsPage } from '@/pages/public/TutorialsPage';
import { PricingPage } from '@/pages/public/PricingPage';
import { FaqPage } from '@/pages/public/FaqPage';
import { LegalPage } from '@/pages/public/LegalPage';

import { AuthPage } from '@/pages/auth/AuthPage';
import { CheckoutPage } from '@/pages/checkout/CheckoutPage';

import { AppShell } from '@/layouts/AppShell';
import { OverviewPage } from '@/pages/app/OverviewPage';
import { ProfilePage } from '@/pages/app/ProfilePage';
import { PlatformsPage } from '@/pages/app/PlatformsPage';
import { AutomationPage } from '@/pages/app/AutomationPage';
import { JobsPage } from '@/pages/app/JobsPage';
import { AnalyticsPage } from '@/pages/app/AnalyticsPage';
import { SubscriptionPage } from '@/pages/app/SubscriptionPage';
import { SettingsPage } from '@/pages/app/SettingsPage';

function RootRedirect() {
  const { authenticated, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-[#080B14] flex items-center justify-center">
        <div className="w-8 h-8 rounded-full border-2 border-[#7567FF] border-t-transparent animate-spin" />
      </div>
    );
  }
  return <Navigate to={authenticated ? '/app/overview' : '/landing'} replace />;
}

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <AuthProvider>
        <ToastProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<RootRedirect />} />

              {/* Public Marketing Website */}
              <Route path="/landing" element={<LandingPage />} />
              <Route path="/features" element={<FeaturesPage />} />
              <Route path="/how-it-works" element={<HowItWorksPage />} />
              <Route path="/tutorials" element={<TutorialsPage />} />
              <Route path="/pricing" element={<PricingPage />} />
              <Route path="/faq" element={<FaqPage />} />
              <Route path="/terms" element={<LegalPage type="terms" />} />
              <Route path="/privacy" element={<LegalPage type="privacy" />} />
              <Route path="/refunds" element={<LegalPage type="refunds" />} />
              <Route path="/contact" element={<LegalPage type="contact" />} />

              {/* Authentication & Checkout */}
              <Route path="/login" element={<AuthPage mode="login" />} />
              <Route path="/register" element={<AuthPage mode="register" />} />
              <Route path="/checkout" element={<CheckoutPage />} />

              {/* Authenticated Application Workspace */}
              <Route path="/app" element={<AppShell />}>
                <Route index element={<Navigate to="/app/overview" replace />} />
                <Route path="overview" element={<OverviewPage />} />
                <Route path="profile" element={<ProfilePage />} />
                <Route path="platforms" element={<PlatformsPage />} />
                <Route path="automation" element={<AutomationPage />} />
                <Route path="jobs" element={<JobsPage />} />
                <Route path="analytics" element={<AnalyticsPage />} />
                <Route path="subscription" element={<SubscriptionPage />} />
                <Route path="settings" element={<SettingsPage />} />
              </Route>

              {/* Fallback */}
              <Route path="*" element={<Navigate to="/landing" replace />} />
            </Routes>
          </BrowserRouter>
        </ToastProvider>
      </AuthProvider>
    </MotionConfig>
  );
}
