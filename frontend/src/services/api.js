/**
 * AutoApply AI - Frontend API Service Client
 * Encapsulates all REST calls to the backend API layer.
 */

const API_BASE = window.location.origin;

export const ApiService = {
  // Health & System
  async getHealth() {
    const res = await fetch(`${API_BASE}/health`);
    return res.json();
  },

  // Stats & Dashboard
  async getStats() {
    const res = await fetch(`${API_BASE}/api/stats`);
    return res.json();
  },

  // Jobs
  async getJobs({ page = 1, pageSize = 20, platform = '', status = '', minScore = null, search = '' } = {}) {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (platform) params.append('platform', platform);
    if (status) params.append('status', status);
    if (minScore !== null && minScore !== undefined) params.append('min_score', String(minScore));
    if (search) params.append('search', search);

    const res = await fetch(`${API_BASE}/api/jobs?${params.toString()}`);
    return res.json();
  },

  async updateJobStatus(jobId, status, notes = '') {
    const res = await fetch(`${API_BASE}/api/jobs/${jobId}/status`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status, notes })
    });
    return res.json();
  },

  getExportUrl() {
    return `${API_BASE}/api/jobs/export`;
  },

  // Agent Control
  async getAgentStatus() {
    const res = await fetch(`${API_BASE}/api/agent/status`);
    return res.json();
  },

  async runAgent({ action = 'run', sites = null, dryRun = false } = {}) {
    const res = await fetch(`${API_BASE}/api/agent/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action, sites, dry_run: dryRun })
    });
    return res.json();
  },

  async stopAgent() {
    const res = await fetch(`${API_BASE}/api/agent/stop`, { method: 'POST' });
    return res.json();
  },

  // Platforms
  async getPlatforms() {
    const res = await fetch(`${API_BASE}/api/platforms`);
    return res.json();
  },

  async launchPlatformLogin(platform) {
    const res = await fetch(`${API_BASE}/api/platforms/${platform}/login`, { method: 'POST' });
    return res.json();
  },

  // Config & Profile
  async getConfig() {
    const res = await fetch(`${API_BASE}/api/config`);
    return res.json();
  },

  async updateConfig(payload) {
    const res = await fetch(`${API_BASE}/api/config`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return res.json();
  },

  // Payments & Plans
  async getPlans() {
    const res = await fetch(`${API_BASE}/api/plans`);
    return res.json();
  },

  async createOrder(plan = 'pro') {
    const res = await fetch(`${API_BASE}/api/payment/create-order`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ plan })
    });
    return res.json();
  },

  async verifyPayment(orderId, paymentId, signature, plan = 'pro') {
    const res = await fetch(`${API_BASE}/api/payment/verify`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ order_id: orderId, payment_id: paymentId, signature, plan })
    });
    return res.json();
  }
};

