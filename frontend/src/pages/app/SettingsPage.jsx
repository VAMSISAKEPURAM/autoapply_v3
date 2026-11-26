import React, { useState, useEffect } from 'react';
import { Save, ShieldCheck, RotateCcw, LogOut, Sliders, Cpu } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Skeleton } from '@/components/common/Skeleton';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { api } from '@/services/apiClient';

export function SettingsPage() {
  const { user, logout } = useAuth();
  const { toast } = useToast();

  const [config, setConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const cfg = await api.config.get();
        setConfig(cfg || {});
      } catch (err) {
        toast(err.message || 'Failed to load settings.', 'error');
      } finally {
        setLoading(false);
      }
    })();
  }, [toast]);

  const updateSection = (section, key, value) => {
    setConfig((prev) => ({
      ...prev,
      [section]: { ...(prev?.[section] || {}), [key]: value },
    }));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.config.save(config);
      toast('Workspace settings saved.', 'success');
    } catch (err) {
      toast(err.message || 'Failed to save settings.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleResetSessions = async () => {
    try {
      await api.platforms.reset('all');
      toast('All portal session cookies cleared.', 'success');
    } catch (err) {
      toast(err.message || 'Failed to reset sessions.', 'error');
    }
  };

  if (loading) {
    return <Skeleton className="h-96 w-full rounded-2xl" />;
  }

  const filters = config?.filters || {};
  const execution = config?.execution || {};
  const delays = config?.delays || {};
  const llm = config?.llm || {};

  return (
    <div className="space-y-6 max-w-4xl">
      {/* 1. Account Settings */}
      <div className="surface-card p-6 space-y-3">
        <h3 className="text-base font-bold text-white">Account Settings</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
          <div className="p-3.5 rounded-xl bg-[#0D1220] border border-white/[0.06]">
            <div className="text-xs text-slate-400">Account Name</div>
            <div className="font-semibold text-white mt-0.5">{user?.name || '—'}</div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#0D1220] border border-white/[0.06]">
            <div className="text-xs text-slate-400">Email Address</div>
            <div className="font-semibold text-white mt-0.5">{user?.email || '—'}</div>
          </div>
        </div>
      </div>

      {/* 2. Application Preferences */}
      <div className="surface-card p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Sliders className="w-4 h-4 text-[#35C8F4]" />
          <h3 className="text-base font-bold text-white">Application Preferences</h3>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Min AI Fit Score (%)
            </label>
            <input
              type="number"
              min="0"
              max="100"
              value={filters.min_relevance_score ?? 75}
              onChange={(e) => updateSection('filters', 'min_relevance_score', Number(e.target.value))}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Max Pages Per Run
            </label>
            <input
              type="number"
              min="1"
              max="20"
              value={filters.max_pages_per_run ?? 2}
              onChange={(e) => updateSection('filters', 'max_pages_per_run', Number(e.target.value))}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Max Applications Per Run
            </label>
            <input
              type="number"
              min="1"
              max="100"
              value={filters.max_applications_per_run ?? 20}
              onChange={(e) => updateSection('filters', 'max_applications_per_run', Number(e.target.value))}
              className="input-field"
            />
          </div>
        </div>
      </div>

      {/* 3. Automation Preferences */}
      <div className="surface-card p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Cpu className="w-4 h-4 text-[#A78BFA]" />
          <h3 className="text-base font-bold text-white">Automation &amp; LLM Preferences</h3>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Min Delay (sec)</label>
            <input
              type="number"
              step="0.5"
              value={delays.min_delay_sec ?? 3.5}
              onChange={(e) => updateSection('delays', 'min_delay_sec', Number(e.target.value))}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Max Delay (sec)</label>
            <input
              type="number"
              step="0.5"
              value={delays.max_delay_sec ?? 7}
              onChange={(e) => updateSection('delays', 'max_delay_sec', Number(e.target.value))}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Groq LLM Model</label>
            <input
              type="text"
              value={llm.model || 'openai/gpt-oss-120b'}
              onChange={(e) => updateSection('llm', 'model', e.target.value)}
              className="input-field font-mono text-xs"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-300 mb-1.5">
            Personal Groq API Key <span className="text-slate-500">(optional, stored locally on your PC)</span>
          </label>
          <input
            type="password"
            value={llm.api_key || ''}
            onChange={(e) => updateSection('llm', 'api_key', e.target.value)}
            placeholder="gsk_..."
            className="input-field font-mono text-xs"
          />
        </div>

        <div className="flex flex-wrap gap-6 pt-2">
          <label className="flex items-center gap-2 text-sm text-slate-200 cursor-pointer">
            <input
              type="checkbox"
              checked={Boolean(execution.headless)}
              onChange={(e) => updateSection('execution', 'headless', e.target.checked)}
            />
            Headless Browser Mode
          </label>
          <label className="flex items-center gap-2 text-sm text-slate-200 cursor-pointer">
            <input
              type="checkbox"
              checked={Boolean(execution.dry_run)}
              onChange={(e) => updateSection('execution', 'dry_run', e.target.checked)}
            />
            Dry-Run Simulation (No Live Submit)
          </label>
        </div>

        <div className="pt-2">
          <Button size="sm" onClick={handleSave} loading={saving} icon={Save}>
            Save Preferences
          </Button>
        </div>
      </div>

      {/* 4. Privacy, Security & Session Management */}
      <div className="surface-card p-6 space-y-4">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-[#22C58B]" />
          <h3 className="text-base font-bold text-white">Privacy, Security &amp; Sessions</h3>
        </div>
        <p className="text-xs text-slate-400 leading-relaxed">
          Authentication uses HTTP-only cookies. Job portal sessions are stored locally as browser cookie files and can be wiped at any time.
        </p>
        <div className="flex flex-wrap gap-3">
          <Button variant="danger" size="sm" onClick={handleResetSessions} icon={RotateCcw}>
            Reset All Portal Sessions
          </Button>
          <Button variant="secondary" size="sm" onClick={logout} icon={LogOut}>
            Sign Out of Workspace
          </Button>
        </div>
      </div>
    </div>
  );
}
