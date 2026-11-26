import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FileText,
  User,
  Briefcase,
  Cpu,
  Sliders,
  DollarSign,
  Link2,
  UploadCloud,
  Save,
  Eye,
  ArrowRight,
  Plus,
  X,
  CheckCircle2,
} from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { Modal } from '@/components/common/Modal';
import { Skeleton } from '@/components/common/Skeleton';
import { useToast } from '@/context/ToastContext';
import { api } from '@/services/apiClient';

const SECTIONS = [
  { id: 'resume', label: 'Resume & AI Parsing', icon: FileText },
  { id: 'personal', label: 'Personal Info', icon: User },
  { id: 'experience', label: 'Experience', icon: Briefcase },
  { id: 'skills', label: 'Skills & Tech', icon: Cpu },
  { id: 'preferences', label: 'Job Preferences', icon: Sliders },
  { id: 'compensation', label: 'Compensation', icon: DollarSign },
  { id: 'social', label: 'Social & Links', icon: Link2 },
];

export function ProfilePage() {
  const { toast } = useToast();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState('resume');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [reviewOpen, setReviewOpen] = useState(false);

  const [config, setConfig] = useState(null);
  const [resumeText, setResumeText] = useState('');
  const [resumeMeta, setResumeMeta] = useState({});
  const [uploadedFilename, setUploadedFilename] = useState('');

  const [newSkill, setNewSkill] = useState('');
  const [newRole, setNewRole] = useState('');
  const [newLocation, setNewLocation] = useState('');

  const loadProfile = useCallback(async () => {
    try {
      const [cfgRes, resRes] = await Promise.all([api.config.get(), api.resume.get()]);
      setConfig(cfgRes || {});
      setResumeText(resRes?.content || resRes?.text || '');
      setResumeMeta(resRes?.metadata || {});
    } catch (err) {
      toast(err.message || 'Failed to load profile configuration.', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  const updateCand = (field, value) => {
    setConfig((prev) => ({
      ...prev,
      candidate: { ...(prev?.candidate || {}), [field]: value },
    }));
  };

  const updateFilters = (field, value) => {
    setConfig((prev) => ({
      ...prev,
      filters: { ...(prev?.filters || {}), [field]: value },
    }));
  };

  const handleSaveConfig = async (goNext = false) => {
    if (!config) return;
    setSaving(true);
    try {
      const syncedConfig = {
        ...config,
        search: {
          ...(config.search || {}),
          keywords: config.candidate?.target_roles || config.search?.keywords || [],
          locations: config.candidate?.preferred_locations || config.search?.locations || [],
          experience_years: config.candidate?.experience_years ?? 0,
        },
        filters: {
          ...(config.filters || {}),
          target_domains: config.candidate?.target_roles || config.filters?.target_domains || [],
          target_skills: config.candidate?.skills || config.filters?.target_skills || [],
        },
      };
      await api.config.save(syncedConfig);
      setConfig(syncedConfig);
      toast('Profile & preferences saved.', 'success');
      if (goNext) navigate('/app/platforms');
    } catch (err) {
      toast(err.message || 'Failed to save configuration.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleSaveResumeText = async () => {
    setSaving(true);
    try {
      await api.resume.saveText(resumeText);
      toast('Resume text saved to storage.', 'success');
    } catch (err) {
      toast(err.message || 'Failed to save resume text.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleFileUpload = async (file) => {
    if (!file) return;
    setUploading(true);
    try {
      const res = await api.resume.upload(file);
      setUploadedFilename(res.filename || file.name);
      setResumeText(res.text || res.content || '');
      setResumeMeta(res.metadata || {});
      toast(`Resume "${res.filename || file.name}" parsed successfully.`, 'success');
      const updatedCfg = await api.config.get();
      setConfig(updatedCfg || {});
    } catch (err) {
      toast(err.message || 'Resume upload failed.', 'error');
    } finally {
      setUploading(false);
    }
  };

  const addArrayItem = (field, value, setter) => {
    const trimmed = value.trim();
    if (!trimmed) return;
    const current = config?.candidate?.[field] || [];
    if (!current.includes(trimmed)) {
      updateCand(field, [...current, trimmed]);
    }
    setter('');
  };

  const removeArrayItem = (field, value) => {
    const current = config?.candidate?.[field] || [];
    updateCand(
      field,
      current.filter((item) => item !== value)
    );
  };

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  const cand = config?.candidate || {};
  const filters = config?.filters || {};

  return (
    <div className="space-y-6">
      {/* Segmented Section Tabs */}
      <div className="flex items-center gap-1.5 overflow-x-auto pb-2 border-b border-white/[0.08]">
        {SECTIONS.map((s) => {
          const Icon = s.icon;
          const active = activeTab === s.id;
          return (
            <button
              key={s.id}
              onClick={() => setActiveTab(s.id)}
              className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-medium whitespace-nowrap transition-all ${
                active
                  ? 'bg-[#7567FF]/20 text-white border border-[#7567FF]/40'
                  : 'text-slate-400 hover:text-white hover:bg-white/[0.05] border border-transparent'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {s.label}
            </button>
          );
        })}
      </div>

      {/* Section 1: Resume & AI Parsing */}
      {activeTab === 'resume' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 space-y-5">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                const file = e.dataTransfer.files?.[0];
                if (file) handleFileUpload(file);
              }}
              className={`p-8 rounded-2xl border-2 border-dashed text-center transition-all ${
                dragOver
                  ? 'border-[#7567FF] bg-[#7567FF]/10'
                  : 'border-white/[0.12] bg-[#121A2B]/80 hover:border-white/[0.22]'
              }`}
            >
              <div className="w-12 h-12 rounded-2xl bg-[#7567FF]/15 border border-[#7567FF]/30 flex items-center justify-center text-[#A78BFA] mx-auto mb-4">
                <UploadCloud className="w-6 h-6" />
              </div>
              <h3 className="text-base font-semibold text-white">
                {uploading ? 'Parsing Resume...' : 'Drop your resume here'}
              </h3>
              <p className="text-xs text-slate-400 mt-1.5">
                Supports PDF, DOCX, and TXT formats. Automatically extracts skills and experience.
              </p>
              <label className="mt-5 inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#7567FF] hover:bg-[#6758F5] text-white text-xs font-semibold cursor-pointer transition-colors">
                <span>Browse File</span>
                <input
                  type="file"
                  accept=".pdf,.docx,.txt"
                  className="hidden"
                  onChange={(e) => handleFileUpload(e.target.files?.[0])}
                />
              </label>
              {uploadedFilename && (
                <div className="mt-4 inline-flex items-center gap-1.5 text-xs text-[#22C58B]">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Loaded: {uploadedFilename}
                </div>
              )}
            </div>

            {/* Extracted Insights */}
            <div className="surface-card p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono uppercase tracking-wider text-slate-400">
                  Extracted Insights
                </span>
                <Badge tone="cyan">{resumeMeta?.experience_years ?? cand.experience_years ?? 0} Yrs</Badge>
              </div>
              <div className="text-sm font-semibold text-white">
                {resumeMeta?.name || cand.name || 'Candidate Name'}
              </div>
              <div className="text-xs text-slate-400">
                {resumeMeta?.email || cand.email || 'No email detected'}
              </div>
              <div className="flex flex-wrap gap-1.5 pt-2">
                {(resumeMeta?.skills || cand.skills || []).slice(0, 14).map((skill) => (
                  <span
                    key={skill}
                    className="px-2 py-0.5 rounded-md text-[11px] bg-[#0D1220] border border-white/[0.08] text-slate-300"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <div className="lg:col-span-7 surface-card p-5 flex flex-col">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h3 className="text-sm font-semibold text-white">Plain-Text Resume Editor</h3>
                <p className="text-xs text-slate-400">Used by Groq LLM for job relevance scoring</p>
              </div>
              <Button size="sm" onClick={handleSaveResumeText} loading={saving} icon={Save}>
                Save Resume Text
              </Button>
            </div>
            <textarea
              value={resumeText}
              onChange={(e) => setResumeText(e.target.value)}
              rows={16}
              placeholder="Paste or upload your resume text..."
              className="input-field font-mono text-xs leading-relaxed flex-1 resize-y"
            />
          </div>
        </div>
      )}

      {/* Section 2: Personal Information */}
      {activeTab === 'personal' && (
        <div className="surface-card p-6 max-w-2xl space-y-4">
          <h3 className="text-base font-semibold text-white">Personal Information</h3>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Full Legal Name</label>
            <input
              type="text"
              value={cand.name || ''}
              onChange={(e) => updateCand('name', e.target.value)}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Primary Email</label>
            <input
              type="email"
              value={cand.email || ''}
              onChange={(e) => updateCand('email', e.target.value)}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Phone Number</label>
            <input
              type="text"
              value={cand.phone || ''}
              onChange={(e) => updateCand('phone', e.target.value)}
              className="input-field"
            />
          </div>
        </div>
      )}

      {/* Section 3: Professional Experience */}
      {activeTab === 'experience' && (
        <div className="surface-card p-6 max-w-2xl space-y-5">
          <h3 className="text-base font-semibold text-white">Professional Experience</h3>
          <div>
            <div className="flex justify-between text-xs mb-2">
              <span className="text-slate-300">Total Experience</span>
              <span className="font-mono text-[#35C8F4]">{cand.experience_years ?? 0} Years</span>
            </div>
            <input
              type="range"
              min="0"
              max="20"
              value={cand.experience_years ?? 0}
              onChange={(e) => updateCand('experience_years', Number(e.target.value))}
              className="w-full accent-[#7567FF]"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Min Experience Filter (Yrs)
              </label>
              <input
                type="number"
                min="0"
                max="20"
                value={filters.experience_min ?? 0}
                onChange={(e) => updateFilters('experience_min', Number(e.target.value))}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Max Experience Filter (Yrs)
              </label>
              <input
                type="number"
                min="1"
                max="99"
                value={filters.experience_max ?? 99}
                onChange={(e) => updateFilters('experience_max', Number(e.target.value))}
                className="input-field"
              />
            </div>
          </div>

          <div className="space-y-3 pt-2">
            <label className="flex items-center gap-2.5 text-sm text-slate-200 cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(filters.include_entry_level_0_to_2)}
                onChange={(e) => updateFilters('include_entry_level_0_to_2', e.target.checked)}
                className="rounded border-white/20 bg-[#0D1220] text-[#7567FF]"
              />
              Include Fresher / Entry-Level roles (0–2 Years)
            </label>
            <label className="flex items-center gap-2.5 text-sm text-slate-200 cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(filters.strict_experience_match)}
                onChange={(e) => updateFilters('strict_experience_match', e.target.checked)}
                className="rounded border-white/20 bg-[#0D1220] text-[#7567FF]"
              />
              Strict Experience Matching
            </label>
          </div>
        </div>
      )}

      {/* Section 4: Skills & Technologies */}
      {activeTab === 'skills' && (
        <div className="surface-card p-6 max-w-3xl space-y-4">
          <h3 className="text-base font-semibold text-white">Skills &amp; Technologies</h3>
          <div className="flex gap-2">
            <input
              type="text"
              value={newSkill}
              onChange={(e) => setNewSkill(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addArrayItem('skills', newSkill, setNewSkill))}
              placeholder="Add a skill (e.g. FastAPI, PyTorch, React)"
              className="input-field"
            />
            <Button
              size="sm"
              onClick={() => addArrayItem('skills', newSkill, setNewSkill)}
              icon={Plus}
            >
              Add
            </Button>
          </div>
          <div className="flex flex-wrap gap-2 pt-2">
            {(cand.skills || []).map((skill) => (
              <span
                key={skill}
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-[#7567FF]/15 text-[#A78BFA] border border-[#7567FF]/30"
              >
                {skill}
                <button onClick={() => removeArrayItem('skills', skill)} className="hover:text-white">
                  <X className="w-3 h-3" />
                </button>
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Section 5: Job Preferences */}
      {activeTab === 'preferences' && (
        <div className="surface-card p-6 max-w-3xl space-y-6">
          <div>
            <h3 className="text-base font-semibold text-white mb-3">Target Job Roles</h3>
            <div className="flex gap-2 mb-3">
              <input
                type="text"
                value={newRole}
                onChange={(e) => setNewRole(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addArrayItem('target_roles', newRole, setNewRole))}
                placeholder="Add target role (e.g. GenAI Engineer)"
                className="input-field"
              />
              <Button size="sm" onClick={() => addArrayItem('target_roles', newRole, setNewRole)} icon={Plus}>
                Add
              </Button>
            </div>
            <div className="flex flex-wrap gap-2">
              {(cand.target_roles || []).map((r) => (
                <span
                  key={r}
                  className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs bg-[#35C8F4]/15 text-[#35C8F4] border border-[#35C8F4]/30"
                >
                  {r}
                  <button onClick={() => removeArrayItem('target_roles', r)} className="hover:text-white">
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>
          </div>

          <div>
            <h3 className="text-base font-semibold text-white mb-3">Preferred Locations</h3>
            <div className="flex gap-2 mb-3">
              <input
                type="text"
                value={newLocation}
                onChange={(e) => setNewLocation(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addArrayItem('preferred_locations', newLocation, setNewLocation))}
                placeholder="Add city or Remote"
                className="input-field"
              />
              <Button size="sm" onClick={() => addArrayItem('preferred_locations', newLocation, setNewLocation)} icon={Plus}>
                Add
              </Button>
            </div>
            <div className="flex flex-wrap gap-2">
              {(cand.preferred_locations || []).map((loc) => (
                <span
                  key={loc}
                  className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs bg-[#22C58B]/15 text-[#22C58B] border border-[#22C58B]/30"
                >
                  {loc}
                  <button onClick={() => removeArrayItem('preferred_locations', loc)} className="hover:text-white">
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>
          </div>

          <div className="space-y-3 pt-2 border-t border-white/[0.08]">
            <label className="flex items-center gap-2.5 text-sm text-slate-200 cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(filters.prioritize_remote)}
                onChange={(e) => updateFilters('prioritize_remote', e.target.checked)}
              />
              Prioritize Remote Roles
            </label>
            <label className="flex items-center gap-2.5 text-sm text-slate-200 cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(filters.strict_location_match)}
                onChange={(e) => updateFilters('strict_location_match', e.target.checked)}
              />
              Strict Location Matching
            </label>
          </div>
        </div>
      )}

      {/* Section 6: Compensation & Notice Period */}
      {activeTab === 'compensation' && (
        <div className="surface-card p-6 max-w-2xl space-y-4">
          <h3 className="text-base font-semibold text-white">Compensation &amp; Notice Period</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Expected CTC (LPA)</label>
              <input
                type="number"
                step="0.5"
                value={cand.preferred_salary_lpa ?? ''}
                onChange={(e) => updateCand('preferred_salary_lpa', Number(e.target.value))}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Current CTC (LPA)</label>
              <input
                type="number"
                step="0.5"
                value={cand.current_salary_lpa ?? ''}
                onChange={(e) => updateCand('current_salary_lpa', Number(e.target.value))}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Min Acceptable (LPA)</label>
              <input
                type="number"
                step="0.5"
                value={cand.min_salary_lpa ?? ''}
                onChange={(e) => updateCand('min_salary_lpa', Number(e.target.value))}
                className="input-field"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Notice Period</label>
            <select
              value={cand.notice_period_days ?? 15}
              onChange={(e) => updateCand('notice_period_days', Number(e.target.value))}
              className="input-field"
            >
              <option value={0}>Immediate</option>
              <option value={15}>15 Days</option>
              <option value={30}>30 Days</option>
              <option value={60}>60 Days</option>
              <option value={90}>90 Days</option>
            </select>
          </div>
        </div>
      )}

      {/* Section 7: Social & Portfolio Links */}
      {activeTab === 'social' && (
        <div className="surface-card p-6 max-w-2xl space-y-4">
          <h3 className="text-base font-semibold text-white">Social &amp; Portfolio Links</h3>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">LinkedIn URL</label>
            <input
              type="url"
              value={cand.linkedin_url || ''}
              onChange={(e) => updateCand('linkedin_url', e.target.value)}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">GitHub URL</label>
            <input
              type="url"
              value={cand.github_url || ''}
              onChange={(e) => updateCand('github_url', e.target.value)}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Portfolio URL</label>
            <input
              type="url"
              value={cand.portfolio_url || ''}
              onChange={(e) => updateCand('portfolio_url', e.target.value)}
              className="input-field"
            />
          </div>
        </div>
      )}

      {/* Persistent Action Footer */}
      <div className="surface-panel p-4 flex flex-wrap items-center justify-between gap-3">
        <Button variant="secondary" size="sm" onClick={() => setReviewOpen(true)} icon={Eye}>
          Review Profile
        </Button>
        <div className="flex flex-wrap items-center gap-2.5">
          <Button variant="secondary" size="sm" onClick={() => handleSaveConfig(false)} loading={saving} icon={Save}>
            Save Changes
          </Button>
          <Button size="sm" onClick={() => handleSaveConfig(true)} loading={saving} icon={ArrowRight}>
            Save &amp; Continue to Platforms
          </Button>
        </div>
      </div>

      {/* Review Profile Modal */}
      <Modal
        open={reviewOpen}
        onClose={() => setReviewOpen(false)}
        title="Candidate Profile Review"
        subtitle="Audit your extracted resume data and search preferences"
      >
        <div className="space-y-4 text-sm">
          <div className="grid grid-cols-2 gap-3 p-4 rounded-xl bg-[#0D1220] border border-white/[0.06]">
            <div><span className="text-xs text-slate-400">Name:</span> <div className="font-medium text-white">{cand.name || '—'}</div></div>
            <div><span className="text-xs text-slate-400">Email:</span> <div className="font-medium text-white">{cand.email || '—'}</div></div>
            <div><span className="text-xs text-slate-400">Phone:</span> <div className="font-medium text-white">{cand.phone || '—'}</div></div>
            <div><span className="text-xs text-slate-400">Experience:</span> <div className="font-medium text-white">{cand.experience_years ?? 0} Years</div></div>
          </div>
          <div>
            <div className="text-xs text-slate-400 mb-1.5">Target Roles</div>
            <div className="flex flex-wrap gap-1.5">
              {(cand.target_roles || []).map((r) => <Badge key={r} tone="cyan">{r}</Badge>)}
            </div>
          </div>
          <div>
            <div className="text-xs text-slate-400 mb-1.5">Resume Preview ({resumeText.length} chars)</div>
            <pre className="p-3 rounded-xl bg-[#080B14] border border-white/[0.06] text-xs font-mono text-slate-300 max-h-48 overflow-y-auto whitespace-pre-wrap">
              {resumeText || 'No resume text saved yet.'}
            </pre>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" size="sm" onClick={() => setReviewOpen(false)}>Edit More</Button>
            <Button size="sm" onClick={() => { setReviewOpen(false); handleSaveConfig(true); }}>Save &amp; Continue</Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
