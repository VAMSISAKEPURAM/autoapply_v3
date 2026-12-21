import React, { useState, useEffect, useCallback } from 'react';
import {
  Briefcase,
  Search,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Image as ImageIcon,
  Sparkles,
  Download,
  RefreshCw,
} from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { Drawer } from '@/components/common/Drawer';
import { EmptyState } from '@/components/common/EmptyState';
import { Skeleton } from '@/components/common/Skeleton';
import { useToast } from '@/context/ToastContext';
import { api } from '@/services/apiClient';

const STATUS_OPTIONS = ['Discovered', 'Scored', 'Qualified', 'Applied', 'Already Applied', 'Skipped', 'Failed'];
const PLATFORM_OPTIONS = [
  'naukri',
  'linkedin',
  'indeed',
  'foundit',
  'cutshort',
  'instahyre',
  'wellfound',
  'himalayas',
  'turing',
  'uplers',
];

export function JobsPage() {
  const { toast } = useToast();

  const [jobs, setJobs] = useState([]);
  const [stats, setStats] = useState({});
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);

  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [platform, setPlatform] = useState('all');
  const [status, setStatus] = useState('all');
  const [minScore, setMinScore] = useState('');

  const [selectedJob, setSelectedJob] = useState(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 350);
    return () => clearTimeout(t);
  }, [search]);

  const loadJobs = useCallback(async () => {
    setLoading(true);
    try {
      const [jobsRes, statsRes] = await Promise.all([
        api.jobs.list({
          page,
          page_size: 20,
          platform,
          status,
          min_score: minScore === '' ? null : Number(minScore),
          search: debouncedSearch,
        }),
        api.jobs.stats(),
      ]);
      setJobs(jobsRes?.jobs || []);
      setTotal(jobsRes?.total ?? 0);
      setTotalPages(jobsRes?.total_pages ?? 1);
      setStats(statsRes || {});
    } catch (err) {
      toast(err.message || 'Failed to load jobs.', 'error');
    } finally {
      setLoading(false);
    }
  }, [page, platform, status, minScore, debouncedSearch, toast]);

  useEffect(() => {
    loadJobs();
  }, [loadJobs]);

  const handleStatusChange = async (jobId, newStatus) => {
    try {
      await api.jobs.updateStatus(jobId, newStatus);
      toast(`Status updated to "${newStatus}".`, 'success');
      setJobs((prev) => prev.map((j) => (j.id === jobId ? { ...j, status: newStatus } : j)));
      if (selectedJob?.id === jobId) {
        setSelectedJob((prev) => ({ ...prev, status: newStatus }));
      }
      const statsRes = await api.jobs.stats();
      setStats(statsRes || {});
    } catch (err) {
      toast(err.message || 'Failed to update job status.', 'error');
    }
  };

  const totalJobsCount = stats?.cumulative_total ?? stats?.total ?? total;
  const appliedCount = stats?.cumulative_applied ?? stats?.applied_count ?? 0;
  const qualifiedCount = stats?.cumulative_qualified ?? stats?.qualified_count ?? 0;
  const avgScore = stats?.cumulative_avg_score ?? stats?.avg_score ?? null;

  const lastCycleTotal = stats?.last_cycle_total ?? stats?.total ?? 0;
  const lastCycleApplied = stats?.last_cycle_applied ?? stats?.applied_count ?? 0;
  const lastCycleQualified = stats?.last_cycle_qualified ?? stats?.qualified_count ?? 0;
  const lastCycleAvg = stats?.last_cycle_avg_score ?? stats?.avg_score ?? null;

  const statusTone = (st) => {
    const low = (st || '').toLowerCase();
    if (low === 'applied') return 'success';
    if (low === 'failed') return 'error';
    if (low === 'qualified' || low === 'scored') return 'cyan';
    if (low === 'skipped' || low === 'external redirect') return 'warning';
    return 'neutral';
  };

  return (
    <div className="space-y-6">
      {/* Top KPI Strip: Cumulative (All Excel + DB) side-by-side with Last Cycle */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="surface-card p-4">
          <div className="text-xs text-slate-400">Total Jobs (All-Time)</div>
          <div className="text-2xl font-bold font-mono text-white mt-1">{totalJobsCount}</div>
          <div className="text-[11px] font-mono text-slate-400 mt-1">Last cycle: {lastCycleTotal}</div>
        </div>
        <div className="surface-card p-4">
          <div className="text-xs text-slate-400">Total Applied (All-Time)</div>
          <div className="text-2xl font-bold font-mono text-[#22C58B] mt-1">{appliedCount}</div>
          <div className="text-[11px] font-mono text-slate-400 mt-1">Across all reports</div>
        </div>
        <div className="surface-card p-4 border-[#22C58B]/30">
          <div className="text-xs text-slate-400">Applied in Last Cycle</div>
          <div className="text-2xl font-bold font-mono text-[#22C58B] mt-1">{lastCycleApplied}</div>
          <div className="text-[11px] font-mono text-[#22C58B]/80 mt-1">Current cycle</div>
        </div>
        <div className="surface-card p-4">
          <div className="text-xs text-slate-400">AI Qualified (≥75%)</div>
          <div className="text-2xl font-bold font-mono text-[#35C8F4] mt-1">{qualifiedCount}</div>
          <div className="text-[11px] font-mono text-slate-400 mt-1">Last cycle: {lastCycleQualified}</div>
        </div>
        <div className="surface-card p-4">
          <div className="text-xs text-slate-400">Avg Fit Score</div>
          <div className="text-2xl font-bold font-mono text-[#A78BFA] mt-1">
            {avgScore !== null ? `${avgScore}%` : '—'}
          </div>
          <div className="text-[11px] font-mono text-slate-400 mt-1">
            {lastCycleAvg !== null ? `Last cycle: ${lastCycleAvg}%` : 'All scored'}
          </div>
        </div>
      </div>

      {/* Filters Bar */}
      <div className="surface-panel p-4 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search job title, company, or city..."
            className="input-field pl-10"
          />
        </div>

        <select
          value={platform}
          onChange={(e) => {
            setPlatform(e.target.value);
            setPage(1);
          }}
          className="input-field w-auto min-w-[140px]"
        >
          <option value="all">All Platforms</option>
          {PLATFORM_OPTIONS.map((p) => (
            <option key={p} value={p}>{p.charAt(0).toUpperCase() + p.slice(1)}</option>
          ))}
        </select>

        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
          className="input-field w-auto min-w-[140px]"
        >
          <option value="all">All Statuses</option>
          {STATUS_OPTIONS.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>

        <input
          type="number"
          min="0"
          max="100"
          value={minScore}
          onChange={(e) => {
            setMinScore(e.target.value);
            setPage(1);
          }}
          placeholder="Min Score %"
          className="input-field w-28"
        />

        <Button variant="secondary" size="sm" onClick={loadJobs} icon={RefreshCw}>
          Refresh
        </Button>

        <a
          href={api.jobs.exportExcelUrl}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-medium bg-[#22C58B]/15 hover:bg-[#22C58B]/25 text-[#22C58B] border border-[#22C58B]/30 transition-colors"
        >
          <Download className="w-4 h-4" /> Download Latest Excel
        </a>
      </div>

      {/* Jobs Table */}
      {loading ? (
        <div className="surface-card p-6 space-y-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-12 w-full" />
          ))}
        </div>
      ) : jobs.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No jobs match your filters"
          description="Try clearing your search filters or run the AI agent in Automation Center to discover new postings."
        />
      ) : (
        <div className="surface-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead className="bg-[#0D1220] border-b border-white/[0.08] text-[11px] font-mono uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="py-3.5 px-4">Job Title</th>
                  <th className="py-3.5 px-4">Company</th>
                  <th className="py-3.5 px-4">Platform</th>
                  <th className="py-3.5 px-4">Location</th>
                  <th className="py-3.5 px-4">AI Fit</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4">Proof</th>
                  <th className="py-3.5 px-4">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06] text-sm">
                {jobs.map((job) => (
                  <tr
                    key={job.id}
                    onClick={() => setSelectedJob(job)}
                    className="hover:bg-white/[0.03] cursor-pointer transition-colors"
                  >
                    <td className="py-3.5 px-4 font-medium text-white max-w-[240px] truncate">
                      {job.title}
                    </td>
                    <td className="py-3.5 px-4 text-slate-300 max-w-[160px] truncate">
                      {job.company || '—'}
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="text-xs font-mono uppercase text-[#35C8F4]">
                        {job.platform || '—'}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-xs text-slate-400 max-w-[140px] truncate">
                      {job.location || '—'}
                    </td>
                    <td className="py-3.5 px-4 font-mono text-xs">
                      {typeof job.relevance_score === 'number' ? (
                        <span
                          className={
                            job.relevance_score >= 75 ? 'text-[#22C58B] font-semibold' : 'text-slate-300'
                          }
                        >
                          {job.relevance_score}%
                        </span>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4" onClick={(e) => e.stopPropagation()}>
                      <select
                        value={
                          STATUS_OPTIONS.find(
                            (opt) => opt.toLowerCase() === (job.status || 'Discovered').toLowerCase()
                          ) || job.status || 'Discovered'
                        }
                        onChange={(e) => handleStatusChange(job.id, e.target.value)}
                        className="bg-[#0D1220] border border-white/[0.1] rounded-lg px-2 py-1 text-xs text-slate-200 focus:outline-none focus:border-[#7567FF]"
                      >
                        {STATUS_OPTIONS.map((s) => (
                          <option key={s} value={s}>{s}</option>
                        ))}
                      </select>
                    </td>
                    <td className="py-3.5 px-4 text-xs">
                      {job.screenshot_path ? (
                        <span className="inline-flex items-center gap-1 text-[#22C58B]">
                          <ImageIcon className="w-3.5 h-3.5" /> Saved
                        </span>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-xs font-mono text-slate-400 whitespace-nowrap">
                      {(job.applied_at || job.created_at || '').slice(0, 10) || '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="px-4 py-3 border-t border-white/[0.08] bg-[#0D1220]/70 flex items-center justify-between text-xs text-slate-400">
            <span>
              Showing page <strong className="text-white">{page}</strong> of{' '}
              <strong className="text-white">{totalPages}</strong> ({total} total)
            </span>
            <div className="flex items-center gap-2">
              <Button
                variant="secondary"
                size="xs"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                icon={ChevronLeft}
              >
                Prev
              </Button>
              <Button
                variant="secondary"
                size="xs"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                icon={ChevronRight}
              >
                Next
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Job Detail Drawer */}
      <Drawer
        open={Boolean(selectedJob)}
        onClose={() => setSelectedJob(null)}
        title={selectedJob?.title || 'Job Details'}
        subtitle={`${selectedJob?.company || 'Company'} • ${selectedJob?.platform || ''}`}
      >
        {selectedJob && (
          <div className="space-y-5 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={statusTone(selectedJob.status)}>{selectedJob.status || 'Discovered'}</Badge>
              {typeof selectedJob.relevance_score === 'number' && (
                <Badge tone="primary">Fit Score: {selectedJob.relevance_score}%</Badge>
              )}
              {selectedJob.location && <Badge tone="neutral">{selectedJob.location}</Badge>}
            </div>

            {selectedJob.url && (
              <a
                href={selectedJob.url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-xs text-[#35C8F4] hover:underline"
              >
                Open Original Posting <ExternalLink className="w-3.5 h-3.5" />
              </a>
            )}

            {selectedJob.match_reason && (
              <div className="p-4 rounded-xl bg-[#7567FF]/10 border border-[#7567FF]/25 space-y-1.5">
                <div className="text-xs font-semibold text-[#A78BFA] inline-flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5" /> AI Matching Explanation
                </div>
                <p className="text-xs text-slate-200 leading-relaxed">{selectedJob.match_reason}</p>
              </div>
            )}

            {selectedJob.screenshot_path && (
              <div className="p-4 rounded-xl bg-[#080B14] border border-white/[0.08] space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono text-slate-400">Submission Proof</span>
                  <a
                    href={`/screenshots/${selectedJob.screenshot_path.split(/[/\\]/).pop()}`}
                    target="_blank"
                    rel="noreferrer"
                    className="text-xs text-[#35C8F4] hover:underline inline-flex items-center gap-1"
                  >
                    Open Full Image <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
                <img
                  src={`/screenshots/${selectedJob.screenshot_path.split(/[/\\]/).pop()}`}
                  alt={`Application proof for ${selectedJob.title}`}
                  className="w-full rounded-lg border border-white/[0.08] object-cover max-h-56"
                  onError={(e) => {
                    e.currentTarget.style.display = 'none';
                  }}
                />
                <div className="text-[11px] font-mono text-[#22C58B] break-all">
                  {selectedJob.screenshot_path}
                </div>
              </div>
            )}

            <div>
              <div className="text-xs font-mono uppercase tracking-wider text-slate-400 mb-2">
                Job Description
              </div>
              <div className="p-4 rounded-xl bg-[#080B14] border border-white/[0.06] text-xs text-slate-300 leading-relaxed whitespace-pre-wrap max-h-96 overflow-y-auto">
                {selectedJob.description || 'No description stored for this posting.'}
              </div>
            </div>
          </div>
        )}
      </Drawer>
    </div>
  );
}
