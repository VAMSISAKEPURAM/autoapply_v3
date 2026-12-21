import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate, useOutletContext } from 'react-router-dom';
import {
  Briefcase,
  CheckCircle2,
  Cpu,
  Download,
  FileUp,
  Globe,
  Play,
  Sparkles,
  Target,
  Activity,
  Clock,
  ArrowRight,
  RefreshCw,
} from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { Skeleton } from '@/components/common/Skeleton';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { api } from '@/services/apiClient';

export function OverviewPage() {
  const { user } = useAuth();
  const { engineStatus } = useOutletContext() || {};
  const { toast } = useToast();
  const navigate = useNavigate();

  const [stats, setStats] = useState(null);
  const [recentJobs, setRecentJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [runningAgent, setRunningAgent] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const [statsRes, jobsRes] = await Promise.all([
        api.jobs.stats(),
        api.jobs.list({ page: 1, page_size: 12 }),
      ]);
      setStats(statsRes || {});
      setRecentJobs(jobsRes?.jobs || []);
    } catch (err) {
      toast(err.message || 'Failed to load overview metrics.', 'error');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleRunFullAgent = async () => {
    setRunningAgent(true);
    try {
      const res = await api.agent.run('run');
      toast(res?.message || 'Full autonomous pipeline started.', 'success');
      navigate('/app/automation');
    } catch (err) {
      toast(err.message || 'Could not start agent.', 'error');
    } finally {
      setRunningAgent(false);
    }
  };

  // Cumulative (All Excel sheets + DB) & Last Cycle (Current DB) KPIs
  const totalJobs = stats?.cumulative_total ?? stats?.total ?? 0;
  const appliedCount = stats?.cumulative_applied ?? stats?.applied_count ?? 0;
  const qualifiedCount = stats?.cumulative_qualified ?? stats?.qualified_count ?? 0;
  const avgScore = stats?.cumulative_avg_score ?? stats?.avg_score ?? null;
  const scoredCount = stats?.cumulative_scored ?? stats?.scored_count ?? 0;

  const lastCycleTotal = stats?.last_cycle_total ?? stats?.total ?? 0;
  const lastCycleApplied = stats?.last_cycle_applied ?? stats?.applied_count ?? 0;
  const lastCycleQualified = stats?.last_cycle_qualified ?? stats?.qualified_count ?? 0;
  const lastCycleAvg = stats?.last_cycle_avg_score ?? stats?.avg_score ?? null;

  const isRunning = Boolean(engineStatus?.is_running || engineStatus?.engine?.isRunning);
  const scheduler = engineStatus?.scheduler || {};

  const kpis = [
    {
      label: 'Total Jobs Discovered',
      value: totalJobs,
      icon: Briefcase,
      tone: 'text-[#35C8F4] bg-[#35C8F4]/10 border-[#35C8F4]/25',
      sub: `Last cycle: ${lastCycleTotal}`,
    },
    {
      label: 'Applications Submitted',
      value: appliedCount,
      icon: CheckCircle2,
      tone: 'text-[#22C58B] bg-[#22C58B]/10 border-[#22C58B]/25',
      sub: `Applied in last cycle: ${lastCycleApplied}`,
    },
    {
      label: 'AI Qualified Jobs',
      value: qualifiedCount,
      icon: Sparkles,
      tone: 'text-[#A78BFA] bg-[#7567FF]/15 border-[#7567FF]/30',
      sub: `Last cycle: ${lastCycleQualified} (≥75%)`,
    },
    {
      label: 'Average Fit Score',
      value: avgScore !== null ? `${avgScore}%` : '—',
      icon: Target,
      tone: 'text-[#F5B942] bg-[#F5B942]/10 border-[#F5B942]/25',
      sub: lastCycleAvg !== null ? `Last cycle: ${lastCycleAvg}%` : scoredCount ? `From ${scoredCount} scored` : 'No scored jobs yet',
    },
  ];

  const pipelineStages = [
    { label: 'Discovered', count: totalJobs, color: 'bg-[#35C8F4]' },
    { label: 'Scored', count: scoredCount, color: 'bg-[#7567FF]' },
    { label: 'Qualified', count: qualifiedCount, color: 'bg-[#A78BFA]' },
    { label: 'Applied', count: appliedCount, color: 'bg-[#22C58B]' },
  ];

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="surface-panel p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-white">
            Welcome back, {user?.name || 'Candidate'}
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            Here is your job search activity and autonomous pipeline overview.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <Button variant="secondary" size="sm" onClick={loadData} icon={RefreshCw}>
            Refresh
          </Button>
          <Button size="sm" onClick={handleRunFullAgent} loading={runningAgent} icon={Play}>
            Run Full Agent
          </Button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {loading
          ? Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="surface-card p-5 space-y-3">
                <Skeleton className="h-4 w-28" />
                <Skeleton className="h-8 w-20" />
                <Skeleton className="h-3 w-24" />
              </div>
            ))
          : kpis.map((k) => {
              const Icon = k.icon;
              return (
                <div key={k.label} className="surface-card-hover p-5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-400">{k.label}</span>
                    <div className={`w-8 h-8 rounded-lg border flex items-center justify-center ${k.tone}`}>
                      <Icon className="w-4 h-4" />
                    </div>
                  </div>
                  <div className="mt-3 text-3xl font-bold font-mono text-white">{k.value}</div>
                  <div className="mt-1 text-xs text-slate-500">{k.sub}</div>
                </div>
              );
            })}
      </div>

      {/* Automation Status + Pipeline Visualization */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-6 surface-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Cpu className="w-4 h-4 text-[#A78BFA]" />
              <h3 className="text-sm font-semibold text-white">Automation Status</h3>
            </div>
            <Badge tone={isRunning ? 'warning' : 'success'} dot pulse={isRunning}>
              {isRunning ? 'Running' : 'Idle / Ready'}
            </Badge>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-[#0D1220] border border-white/[0.06]">
              <div className="text-slate-400">Master Agent</div>
              <div className="text-sm font-semibold text-white mt-1">
                {scheduler.isRunning ? 'Active (24/7)' : 'Standby'}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#0D1220] border border-white/[0.06]">
              <div className="text-slate-400">Current Phase</div>
              <div className="text-sm font-semibold text-[#35C8F4] mt-1 font-mono">
                {engineStatus?.current_action || scheduler.currentCycleStatus || 'idle'}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#0D1220] border border-white/[0.06]">
              <div className="text-slate-400">Last Execution</div>
              <div className="text-sm font-mono text-slate-200 mt-1">
                {engineStatus?.started_at || scheduler.lastCycleEnd || 'Not run yet'}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#0D1220] border border-white/[0.06]">
              <div className="text-slate-400">Completed Cycles</div>
              <div className="text-sm font-mono text-slate-200 mt-1">
                {scheduler.totalCyclesCompleted ?? 0} cycles
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between pt-1 text-xs text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-[#7567FF]" />
              Next Run: {scheduler.nextCycleTime || 'On demand'}
            </span>
            <button
              onClick={() => navigate('/app/automation')}
              className="text-[#A78BFA] hover:text-white inline-flex items-center gap-1 font-medium"
            >
              Open Control Center <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <div className="lg:col-span-6 surface-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-[#35C8F4]" />
              <h3 className="text-sm font-semibold text-white">Job Pipeline</h3>
            </div>
            <span className="text-xs text-slate-400">Discovered → Applied</span>
          </div>

          <div className="space-y-3 pt-1">
            {pipelineStages.map((stage) => {
              const pct = totalJobs > 0 ? Math.min(100, Math.round((stage.count / totalJobs) * 100)) : 0;
              return (
                <div key={stage.label} className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-slate-300 font-medium">{stage.label}</span>
                    <span className="font-mono text-slate-200">{stage.count}</span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-[#080B14] overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${stage.color}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Quick Actions & Recent Jobs */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-4 surface-card p-6 space-y-3">
          <h3 className="text-sm font-semibold text-white mb-2">Quick Actions</h3>
          <Button
            variant="secondary"
            size="sm"
            className="w-full justify-start"
            icon={FileUp}
            onClick={() => navigate('/app/profile')}
          >
            Upload &amp; Configure Resume
          </Button>
          <Button
            variant="secondary"
            size="sm"
            className="w-full justify-start"
            icon={Globe}
            onClick={() => navigate('/app/platforms')}
          >
            Connect Job Platforms
          </Button>
          <Button
            variant="secondary"
            size="sm"
            className="w-full justify-start"
            icon={Briefcase}
            onClick={() => navigate('/app/jobs')}
          >
            View Discovered Jobs
          </Button>
          <a
            href={api.jobs.exportExcelUrl}
            className="inline-flex items-center gap-2 w-full px-3.5 py-2 rounded-xl text-xs font-medium bg-[#22C58B]/15 hover:bg-[#22C58B]/25 text-[#22C58B] border border-[#22C58B]/30 transition-colors"
          >
            <Download className="w-4 h-4" /> Download Excel Report
          </a>
        </div>

        <div className="lg:col-span-8 surface-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white">Recent Job Activity</h3>
            <button
              onClick={() => navigate('/app/jobs')}
              className="text-xs text-[#A78BFA] hover:text-white inline-flex items-center gap-1"
            >
              View All <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          {recentJobs.length === 0 ? (
            <div className="py-10 text-center text-xs text-slate-400 border border-dashed border-white/[0.08] rounded-xl">
              No jobs discovered yet. Run the agent from Automation Center to populate your pipeline.
            </div>
          ) : (
            <div className="divide-y divide-white/[0.06]">
              {recentJobs.slice(0, 5).map((job) => (
                <div key={job.id} className="py-3 flex items-center justify-between gap-4">
                  <div className="min-w-0">
                    <div className="text-sm font-medium text-white truncate">{job.title}</div>
                    <div className="text-xs text-slate-400 truncate">
                      {job.company} • {job.platform} {job.location ? `• ${job.location}` : ''}
                    </div>
                  </div>
                  <div className="flex items-center gap-2.5 shrink-0">
                    {typeof job.relevance_score === 'number' && (
                      <span className="text-xs font-mono text-[#35C8F4]">
                        {job.relevance_score}%
                      </span>
                    )}
                    <Badge
                      tone={
                        job.status === 'Applied'
                          ? 'success'
                          : job.status === 'Failed'
                          ? 'error'
                          : 'neutral'
                      }
                    >
                      {job.status || 'Discovered'}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
