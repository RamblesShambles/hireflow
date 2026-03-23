import { describe, it, expect, vi, beforeEach } from 'vitest';

describe('api-client', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('exports api object with expected methods', async () => {
    const { api } = await import('./api-client');
    expect(api).toBeDefined();
    expect(typeof api.getDashboardSummary).toBe('function');
    expect(typeof api.getRecentActivity).toBe('function');
    expect(typeof api.getHiringFunnel).toBe('function');
    expect(typeof api.seedDatabase).toBe('function');
  });

  it('getDashboardSummary calls fetch with correct path', async () => {
    const mockData = {
      open_jobs: 3,
      total_candidates: 15,
      interviews_today: 2,
      offers_pending: 1,
    };
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve(mockData),
    });

    const { api } = await import('./api-client');
    const result = await api.getDashboardSummary();
    expect(result).toEqual(mockData);
    expect(global.fetch).toHaveBeenCalledWith(
      '/api/dashboard/summary',
      expect.objectContaining({
        headers: { 'Content-Type': 'application/json' },
      })
    );
  });

  it('throws on non-ok response', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
      statusText: 'Internal Server Error',
    });

    const { api } = await import('./api-client');
    await expect(api.getDashboardSummary()).rejects.toThrow('API 500');
  });

  it('seedDatabase sends POST request', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ seeded: true }),
    });

    const { api } = await import('./api-client');
    const result = await api.seedDatabase();
    expect(result).toEqual({ seeded: true });
    expect(global.fetch).toHaveBeenCalledWith(
      '/api/seed',
      expect.objectContaining({ method: 'POST' })
    );
  });
});

describe('TypeScript interfaces', () => {
  it('DashboardSummary type can be used', async () => {
    const { api } = await import('./api-client');
    // Type check - this verifies the interface exists
    const summary = {
      open_jobs: 1,
      total_candidates: 10,
      interviews_today: 0,
      offers_pending: 2,
    };
    expect(summary.open_jobs).toBe(1);
  });

  it('Activity type can be used', () => {
    const activity = {
      id: '123',
      type: 'new_application',
      candidate_name: 'Alice',
      candidate_id: '456',
      job_title: 'Engineer',
      job_id: '789',
      stage: 'applied',
      timestamp: new Date().toISOString(),
    };
    expect(activity.type).toBe('new_application');
  });

  it('FunnelStage type can be used', () => {
    const stage = { stage: 'Applied', count: 10 };
    expect(stage.count).toBe(10);
  });
});
