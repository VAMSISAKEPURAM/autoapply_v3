import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useOutletContext } from 'react-router-dom';
import {
  Play,
  Square,
  Search,
  Cpu,
  Send,
  Zap,
  Clock,
  Terminal,
  Trash2,
  Pause,
  AlertOctagon,
  Activity,
} from 'lucide-react';
import { Button } from '@/components/common/Button';
import { Badge } from '@/components/common/Badge';
import { Modal } from '@/components/common/Modal';
import { useToast } from '@/context/ToastContext';
import { api } from '@/services/apiClient';

const MODULES = [
  {
    action: 'run',
    title: 'Full Pipeline',
    desc: 'Executes Scrape → Groq AI Score → Auto-Apply end-to-end.',
    icon: Zap,
    tone: 'primary',
  },
  {
    action: 'scrape',
    title: 'Job Scraping',
    desc: 'Discovers latest matching postings across connected portals.',
    icon: Search,
    tone: 'cyan',
  },
  {
    action: 'rank',
    title: 'AI Job Scoring',
    desc: 'Evaluates scraped jobs against your resume via Groq LLM.',
    icon: Cpu,
    tone: 'secondary',
  },
  {
    action: 'apply',
    title: 'Automated Applications',
    desc: 'Applies to qualified jobs and answers screening questions.',
    icon: Send,
    tone: 'success',
  },
];

const LOG_FILTERS = ['All', 'Scrape', 'Rank', 'Apply'];

export function AutomationPage() {
  const { engineStatus } = useOutletContext() || {};
  const { toast } = useToast();

  const [scheduler, setScheduler] = useState(null);
  const [logs, setLogs] = useState([]);
  const [logFilter, setLogFilter] = useState('All');
  const [paused, setPaused] = useState(false);
  const [autoScroll, setAutoScroll] = useState(true);
  const [busyAction, setBusyAction] = useState(null);
  const [stopConfirmOpen, setStopConfirmOpen] = useState(false);

  const terminalRef = useRef(null);
  const lastClearedTailRef = useRef(null);

  const fetchLogsAndScheduler = useCallback(async () => {
    try {
      const [schedRes, logsRes] = await Promise.all([
        api.scheduler.status(),
        paused ? Promise.resolve(null) : api.agent.logs(180),
      ]);
      setScheduler(schedRes || {});
      if (logsRes && Array.isArray(logsRes.logs)) {
        const incoming = logsRes.logs;
        if (lastClearedTailRef.current) {
          const idx = incoming.lastIndexOf(lastClearedTailRef.current);
          if (idx !== -1) {
            setLogs(incoming.slice(idx + 1));
          } else {
            setLogs(incoming);
          }
        } else {
          setLogs(incoming);
        }
      }
    } catch {
      // keep silent on background poll
    }
  }, [paused]);

  useEffect(() => {
    fetchLogsAndScheduler();
    const timer = setInterval(fetchLogsAndScheduler, 2500);
    return () => clearInterval(timer);
  }, [fetchLogsAndScheduler]);

  useEffect(() => {
    if (autoScroll && terminalRef.current) {
      terminalRef.current.scrollTop = terminalRef.current.scrollHeight;
    }
  }, [logs, autoScroll]);

  const handleRunModule = async (action) => {
    setBusyAction(action);
    try {
      const res = await api.agent.run(action);
      toast(res?.message || `Started "${action}" execution.`, 'success');
      fetchLogsAndScheduler();
    } catch (err) {
      toast(err.message || `Failed to run "${action}".`, 'error');
    } finally {
      setBusyAction(null);
    }
  };

  const handleEmergencyStop = async () => {
    setStopConfirmOpen(false);
    setBusyAction('stop');
    try {
      const res = await api.agent.stop();
      toast(res?.message || 'Agent process stopped.', res?.success ? 'warning' : 'info');
      fetchLogsAndScheduler();
    } catch (err) {
      toast(err.message || 'Failed to stop agent.', 'error');
    } finally {
      setBusyAction(null);
    }
  };

  const handleScheduler = async (cmd) => {
    setBusyAction(`sched-${cmd}`);
    try {
      const res =
        cmd === 'start'
          ? await api.scheduler.start()
          : cmd === 'stop'
          ? await api.scheduler.stop()
          : await api.scheduler.trigger();
      toast(res?.message || `Scheduler ${cmd} executed.`, 'success');
      if (res?.scheduler) setScheduler(res.scheduler);
    } catch (err) {
      toast(err.message || `Scheduler ${cmd} failed.`, 'error');
    } finally {
      setBusyAction(null);
    }
  };

  const isRunning = Boolean(engineStatus?.is_running || engineStatus?.engine?.isRunning);
  const schedRunning = Boolean(scheduler?.isRunning);

  const filteredLogs = logs.filter((line) => {
    if (logFilter === 'All') return true;
    const upper = line.toUpperCase();
    if (logFilter === 'Scrape') return upper.includes('SCRAP') || upper.includes('DISCOVER');
    if (logFilter === 'Rank') return upper.includes('RANK') || upper.includes('SCORE') || upper.includes('GROQ');
    if (logFilter === 'Apply') return upper.includes('APPL') || upper.includes('SUBMIT');
    return true;
  });

  const getLogColor = (line) => {
    const u = line.toUpperCase();
    if (u.includes('ERROR') || u.includes('FAIL') || u.includes('EXCEPTION')) return 'text-[#F16D78]';
    if (u.includes('WARN')) return 'text-[#F5B942]';
    if (u.includes('SUCCESS') || u.includes('APPLIED') || u.includes('[OK]')) return 'text-[#22C58B]';
    if (u.includes('SCRAP') || u.includes('RANK') || u.includes('GROQ')) return 'text-[#35C8F4]';
    return 'text-slate-300';
  };

  return (
    <div className="space-y-6">
      {/* Main Execution Panel */}
      <div className="surface-panel p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2.5">
            <Activity className="w-5 h-5 text-[#A78BFA]" />
            <h2 className="text-xl font-bold text-white">Automation Operations Center</h2>
            <Badge tone={isRunning ? 'warning' : 'success'} dot pulse={isRunning}>
              {isRunning ? `Running (${engineStatus?.current_action || 'agent'})` : 'Engine Ready'}
            </Badge>
          </div>
          <p className="text-xs sm:text-sm text-slate-400">
            {isRunning
              ? `Process PID ${engineStatus?.pid || '—'} started at ${engineStatus?.started_at || '—'}`
              : 'Select an automation module below or activate the 24/7 Master Agent.'}
          </p>
        </div>

        <Button
          variant="dangerSolid"
          size="sm"
          disabled={!isRunning}
          loading={busyAction === 'stop'}
          onClick={() => setStopConfirmOpen(true)}
          icon={AlertOctagon}
        >
          Emergency Stop
        </Button>
      </div>

      {/* 4 Automation Modules */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {MODULES.map((m) => {
          const Icon = m.icon;
          return (
            <div key={m.action} className="surface-card-hover p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="w-10 h-10 rounded-xl bg-[#7567FF]/15 border border-[#7567FF]/30 flex items-center justify-center text-[#A78BFA] mb-3">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-sm font-bold text-white">{m.title}</h3>
                <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">{m.desc}</p>
              </div>
              <Button
                size="sm"
                variant={m.action === 'run' ? 'primary' : 'secondary'}
                loading={busyAction === m.action}
                disabled={isRunning}
                onClick={() => handleRunModule(m.action)}
                icon={Play}
                className="w-full"
              >
                {m.action === 'run' ? 'Run Full Agent' : `Run ${m.title}`}
              </Button>
            </div>
          );
        })}
      </div>

      {/* 24/7 Master Agent Scheduler */}
      <div className="surface-card p-6 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Clock className="w-5 h-5 text-[#35C8F4]" />
            <div>
              <h3 className="text-base font-bold text-white">24/7 Master Agent Daemon</h3>
              <p className="text-xs text-slate-400">Autonomous hourly Scrape → Score → Apply scheduler</p>
            </div>
          </div>
          <Badge tone={schedRunning ? 'success' : 'neutral'} dot pulse={schedRunning}>
            {schedRunning ? 'Daemon Active' : 'Daemon Idle'}
          </Badge>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          <div className="p-3.5 rounded-xl bg-[#0D1220] border border-white/[0.06]">
            <div className="text-slate-400">Current Phase</div>
            <div className="text-sm font-mono font-semibold text-[#35C8F4] mt-1">
              {scheduler?.currentCycleStatus || 'idle'}
            </div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#0D1220] border border-white/[0.06]">
            <div className="text-slate-400">Interval</div>
            <div className="text-sm font-mono font-semibold text-white mt-1">
              Every {scheduler?.intervalHours ?? 1} Hour
            </div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#0D1220] border border-white/[0.06]">
            <div className="text-slate-400">Next Scheduled Run</div>
            <div className="text-sm font-mono text-slate-200 mt-1 truncate">
              {scheduler?.nextCycleTime || 'Not scheduled'}
            </div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#0D1220] border border-white/[0.06]">
            <div className="text-slate-400">Completed Cycles</div>
            <div className="text-sm font-mono text-[#22C58B] mt-1">
              {scheduler?.totalCyclesCompleted ?? 0}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <Button
            size="sm"
            variant="success"
            disabled={schedRunning}
            loading={busyAction === 'sched-start'}
            onClick={() => handleScheduler('start')}
            icon={Play}
          >
            Start Master Agent
          </Button>
          <Button
            size="sm"
            variant="cyan"
            loading={busyAction === 'sched-trigger'}
            onClick={() => handleScheduler('trigger')}
            icon={Zap}
          >
            Trigger Cycle Now
          </Button>
          <Button
            size="sm"
            variant="danger"
            disabled={!schedRunning}
            loading={busyAction === 'sched-stop'}
            onClick={() => handleScheduler('stop')}
            icon={Square}
          >
            Stop Master Agent
          </Button>
        </div>
      </div>

      {/* Live Execution Terminal */}
      <div className="rounded-2xl border border-white/[0.1] bg-[#080B14] overflow-hidden">
        <div className="px-4 py-3 border-b border-white/[0.08] bg-[#121A2B] flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs font-mono text-slate-200">
            <Terminal className="w-4 h-4 text-[#35C8F4]" />
            <span>Live Execution Terminal</span>
            <Badge tone={paused ? 'warning' : 'success'} dot pulse={!paused}>
              {paused ? 'Paused' : 'Streaming'}
            </Badge>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1 bg-[#080B14] p-1 rounded-lg border border-white/[0.06]">
              {LOG_FILTERS.map((f) => (
                <button
                  key={f}
                  onClick={() => setLogFilter(f)}
                  className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-colors ${
                    logFilter === f ? 'bg-[#7567FF] text-white' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {f}
                </button>
              ))}
            </div>

            <button
              onClick={() => setPaused((p) => !p)}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs bg-white/[0.05] hover:bg-white/[0.1] text-slate-300"
            >
              {paused ? <Play className="w-3.5 h-3.5" /> : <Pause className="w-3.5 h-3.5" />}
              {paused ? 'Resume' : 'Pause'}
            </button>

            <label className="inline-flex items-center gap-1.5 text-xs text-slate-400 px-2 cursor-pointer">
              <input
                type="checkbox"
                checked={autoScroll}
                onChange={(e) => setAutoScroll(e.target.checked)}
              />
              Auto-scroll
            </label>

            <button
              onClick={() => {
                if (logs.length > 0) {
                  lastClearedTailRef.current = logs[logs.length - 1];
                }
                setLogs([]);
              }}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs bg-white/[0.05] hover:bg-white/[0.1] text-slate-300"
            >
              <Trash2 className="w-3.5 h-3.5" /> Clear
            </button>
          </div>
        </div>

        <div
          ref={terminalRef}
          className="h-80 overflow-y-auto p-4 font-mono text-xs leading-relaxed space-y-1"
        >
          {filteredLogs.length === 0 ? (
            <div className="text-slate-500">[SYSTEM] Waiting for agent execution output...</div>
          ) : (
            filteredLogs.map((line, i) => (
              <div key={i} className={`break-words ${getLogColor(line)}`}>
                {line}
              </div>
            ))
          )}
        </div>
      </div>

      {/* Emergency Stop Confirmation Modal */}
      <Modal
        open={stopConfirmOpen}
        onClose={() => setStopConfirmOpen(false)}
        title="Confirm Emergency Stop"
        subtitle="This will terminate the currently running Python/Playwright agent process."
        maxWidth="max-w-md"
      >
        <div className="space-y-4">
          <p className="text-sm text-slate-300">
            Are you sure you want to immediately halt the active automation run? Any in-progress application will be aborted.
          </p>
          <div className="flex justify-end gap-2.5">
            <Button variant="secondary" size="sm" onClick={() => setStopConfirmOpen(false)}>
              Cancel
            </Button>
            <Button variant="dangerSolid" size="sm" onClick={handleEmergencyStop}>
              Terminate Process
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
