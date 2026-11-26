import React, { useState, useEffect, useMemo } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  CartesianGrid,
} from 'recharts';
import { BarChart3, Download, RefreshCw } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { EmptyState } from '@/components/common/EmptyState';
import { Skeleton } from '@/components/common/Skeleton';
import { useToast } from '@/context/ToastContext';
import { api } from '@/services/apiClient';

const CHART_COLORS = ['#7567FF', '#35C8F4', '#22C58B', '#F5B942', '#A78BFA', '#F16D78'];

export function AnalyticsPage() {
  const { toast } = useToast();
  const [jobs, setJobs] = useState([]);
  const [stats, setStats] = useState({});
  const [loading, setLoading] = useState(true);

  const loadAnalytics = async () => {
    setLoading(true);
    try {
      const [jobsRes, statsRes] = await Promise.all([
        api.jobs.list({ page: 1, page_size: 200 }),
        api.jobs.stats(),
      ]);
      setJobs(jobsRes?.jobs || []);
      setStats(statsRes || {});
    } catch (err) {
      toast(err.message || 'Failed to load analytics.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  const platformData = useMemo(() => {
    const map = {};
    jobs.forEach((j) => {
      const p = j.platform || 'unknown';
      map[p] = (map[p] || 0) + 1;
    });
    return Object.entries(map).map(([name, count]) => ({ name, count }));
  }, [jobs]);

  const statusData = useMemo(() => {
    return Object.entries(stats || {})
      .filter(([k, v]) => k !== 'total' && v > 0)
      .map(([name, value]) => ({ name, value }));
  }, [stats]);

  const scoreBuckets = useMemo(() => {
    const buckets = [
      { range: '0-49%', count: 0 },
      { range: '50-69%', count: 0 },
      { range: '70-84%', count: 0 },
      { range: '85-100%', count: 0 },
    ];
    jobs.forEach((j) => {
      if (typeof j.relevance_score !== 'number') return;
      const s = j.relevance_score;
      if (s < 50) buckets[0].count += 1;
      else if (s < 70) buckets[1].count += 1;
      else if (s < 85) buckets[2].count += 1;
      else buckets[3].count += 1;
    });
    return buckets;
  }, [jobs]);

  const dailyData = useMemo(() => {
    const map = {};
    jobs.forEach((j) => {
      const d = (j.applied_at || j.created_at || '').slice(0, 10);
      if (!d) return;
      map[d] = (map[d] || 0) + 1;
    });
    return Object.entries(map)
      .sort(([a], [b]) => a.localeCompare(b))
      .slice(-14)
      .map(([date, count]) => ({ date, count }));
  }, [jobs]);

  return (
    <div className="space-y-6">
      <div className="surface-panel p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Pipeline Analytics</h2>
          <p className="text-sm text-slate-400 mt-1">
            Real-time distributions computed directly from your SQLite job database.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Button variant="secondary" size="sm" onClick={loadAnalytics} icon={RefreshCw}>
            Refresh
          </Button>
          <a
            href={api.jobs.exportExcelUrl}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold bg-[#7567FF] hover:bg-[#6758F5] text-white transition-colors"
          >
            <Download className="w-4 h-4" /> Download Application Report
          </a>
        </div>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-72 w-full rounded-2xl" />
          ))}
        </div>
      ) : jobs.length === 0 ? (
        <EmptyState
          icon={BarChart3}
          title="No analytics data available yet"
          description="Once the agent discovers and scores jobs, real-time platform, status, and score charts will appear here."
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Platform Distribution */}
          <div className="surface-card p-6">
            <h3 className="text-sm font-semibold text-white mb-4">Platform-wise Job Distribution</h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={platformData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="name" stroke="#94A3B8" fontSize={12} />
                  <YAxis stroke="#94A3B8" fontSize={12} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0D1220',
                      border: '1px solid rgba(255,255,255,0.1)',
                      borderRadius: '10px',
                      color: '#F1F5F9',
                    }}
                  />
                  <Bar dataKey="count" fill="#7567FF" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Application Status Donut */}
          <div className="surface-card p-6">
            <h3 className="text-sm font-semibold text-white mb-4">Application Status Breakdown</h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={statusData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={88}
                    paddingAngle={3}
                  >
                    {statusData.map((_, idx) => (
                      <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0D1220',
                      border: '1px solid rgba(255,255,255,0.1)',
                      borderRadius: '10px',
                      color: '#F1F5F9',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* AI Fit Score Distribution */}
          <div className="surface-card p-6">
            <h3 className="text-sm font-semibold text-white mb-4">AI Fit Score Distribution</h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={scoreBuckets}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="range" stroke="#94A3B8" fontSize={12} />
                  <YAxis stroke="#94A3B8" fontSize={12} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0D1220',
                      border: '1px solid rgba(255,255,255,0.1)',
                      borderRadius: '10px',
                      color: '#F1F5F9',
                    }}
                  />
                  <Bar dataKey="count" fill="#35C8F4" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Daily Activity */}
          <div className="surface-card p-6">
            <h3 className="text-sm font-semibold text-white mb-4">Daily Discovery &amp; Activity</h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dailyData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="date" stroke="#94A3B8" fontSize={11} />
                  <YAxis stroke="#94A3B8" fontSize={12} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0D1220',
                      border: '1px solid rgba(255,255,255,0.1)',
                      borderRadius: '10px',
                      color: '#F1F5F9',
                    }}
                  />
                  <Bar dataKey="count" fill="#22C58B" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
