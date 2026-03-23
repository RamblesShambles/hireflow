const BASE = '/api';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
  if (!res.ok) {
    throw new Error(`API ${res.status}: ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export interface DashboardSummary {
  open_jobs: number;
  total_candidates: number;
  interviews_today: number;
  offers_pending: number;
}

export interface Activity {
  id: string;
  type: string;
  candidate_name: string;
  candidate_id: string;
  job_title: string;
  job_id: string;
  stage: string;
  timestamp: string;
}

export interface FunnelStage {
  stage: string;
  count: number;
}

export const api = {
  getDashboardSummary: () => request<DashboardSummary>('/dashboard/summary'),
  getRecentActivity: () => request<{ activities: Activity[] }>('/dashboard/activity'),
  getHiringFunnel: () => request<{ funnel: FunnelStage[] }>('/dashboard/funnel'),
  seedDatabase: () => request<{ seeded: boolean }>('/seed', { method: 'POST' }),
};
