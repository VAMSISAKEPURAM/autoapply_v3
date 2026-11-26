/**
 * Centralized API Client for AutoApply AI
 * Preserves all existing backend endpoints, HTTP-only cookie auth (credentials: 'include'),
 * structured error handling, and AbortSignal support.
 */

const API_BASE = import.meta.env.VITE_API_URL || '';

let unauthorizedHandler = null;
export function setUnauthorizedHandler(fn) {
  unauthorizedHandler = fn;
}

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

async function request(endpoint, options = {}) {
  const {
    method = 'GET',
    body = null,
    headers = {},
    signal = undefined,
    isFormData = false,
  } = options;

  const config = {
    method,
    credentials: 'include',
    signal,
    headers: {
      ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
      ...headers,
    },
  };

  if (body !== null && body !== undefined) {
    config.body = isFormData ? body : JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${endpoint}`, config);
  } catch (err) {
    if (err.name === 'AbortError') throw err;
    throw new ApiError('Network connection error. Please check if the backend server is running.', 0);
  }

  const contentType = response.headers.get('content-type') || '';
  let data = null;

  if (contentType.includes('application/json')) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  } else {
    const text = await response.text();
    data = text ? { message: text } : null;
  }

  if (!response.ok) {
    if (response.status === 401 && unauthorizedHandler && !endpoint.startsWith('/api/auth/')) {
      unauthorizedHandler();
    }
    const message =
      data?.detail ||
      data?.message ||
      data?.error ||
      `Request failed with status ${response.status}`;
    throw new ApiError(message, response.status, data);
  }

  return data;
}

export const api = {
  // Authentication
  auth: {
    me: (signal) => request('/api/auth/me', { signal }),
    login: (email, password) =>
      request('/api/auth/login', {
        method: 'POST',
        body: { email, password },
      }),
    register: (name, email, password, plan = 'free') =>
      request('/api/auth/register', {
        method: 'POST',
        body: { name, email, password, plan },
      }),
    logout: () =>
      request('/api/auth/logout', {
        method: 'POST',
      }),
  },

  // Candidate Profile & Resume
  config: {
    get: (signal) => request('/api/config', { signal }),
    save: (payload) =>
      request('/api/config', {
        method: 'POST',
        body: payload,
      }),
  },

  resume: {
    get: (signal) => request('/api/resume', { signal }),
    saveText: (content) =>
      request('/api/resume', {
        method: 'POST',
        body: { content },
      }),
    upload: (file) => {
      const formData = new FormData();
      formData.append('file', file);
      return request('/api/resume/upload', {
        method: 'POST',
        body: formData,
        isFormData: true,
      });
    },
  },

  // Job Platforms
  platforms: {
    list: (signal) => request('/api/platforms', { signal }),
    launchLogin: (platform) =>
      request(`/api/platforms/login/${encodeURIComponent(platform)}`, {
        method: 'POST',
      }),
    reset: (platform = 'all') =>
      request('/api/platforms/reset', {
        method: 'POST',
        body: { platform },
      }),
  },

  // Automation Agent & Scheduler
  agent: {
    status: (signal) => request('/api/agent/status', { signal }),
    run: (action = 'run', sites = null, dryRun = false) =>
      request('/api/agent/run', {
        method: 'POST',
        body: { action, sites, dry_run: dryRun },
      }),
    stop: () =>
      request('/api/agent/stop', {
        method: 'POST',
      }),
    logs: (lines = 150, signal) =>
      request(`/api/agent/logs?lines=${lines}`, { signal }),
  },

  scheduler: {
    status: (signal) => request('/api/scheduler/status', { signal }),
    start: () => request('/api/scheduler/start', { method: 'POST' }),
    stop: () => request('/api/scheduler/stop', { method: 'POST' }),
    trigger: () => request('/api/scheduler/trigger', { method: 'POST' }),
  },

  // Jobs & Analytics & Export
  jobs: {
    list: (params = {}, signal) => {
      const sp = new URLSearchParams();
      if (params.page) sp.set('page', String(params.page));
      if (params.page_size) sp.set('page_size', String(params.page_size));
      if (params.platform && params.platform !== 'all') sp.set('platform', params.platform);
      if (params.status && params.status !== 'all') sp.set('status', params.status);
      if (params.min_score !== undefined && params.min_score !== '' && params.min_score !== null) {
        sp.set('min_score', String(params.min_score));
      }
      if (params.search) sp.set('search', params.search);
      return request(`/api/jobs?${sp.toString()}`, { signal });
    },
    stats: (signal) => request('/api/stats', { signal }),
    updateStatus: (jobId, status, notes = null) =>
      request(`/api/jobs/${jobId}/status`, {
        method: 'POST',
        body: { status, notes },
      }),
    exportExcelUrl: `${API_BASE}/api/jobs/export`,
  },

  // Subscription & Payments
  subscription: {
    plans: (signal) => request('/api/plans', { signal }),
    status: (signal) => request('/api/subscription/status', { signal }),
    activateLicense: (licenseKey) =>
      request('/api/payment/license/activate', {
        method: 'POST',
        body: { license_key: licenseKey },
      }),
    quotaAlert: (signal) => request('/api/quota/alert', { signal }),
    dismissQuotaAlert: () =>
      request('/api/quota/alert/dismiss', { method: 'POST' }),
  },

  payments: {
    createOrder: (planId = 'pro') =>
      request('/api/payments/create-order', {
        method: 'POST',
        body: { plan_id: planId, plan: planId },
      }),
    verify: (payload) =>
      request('/api/payments/verify', {
        method: 'POST',
        body: payload,
      }),
  },
};
