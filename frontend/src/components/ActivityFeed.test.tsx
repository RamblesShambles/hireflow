import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import ActivityFeed from './ActivityFeed';

const mockActivities = [
  {
    id: '1',
    type: 'new_application',
    candidate_name: 'Alice Chen',
    candidate_id: 'c1',
    job_title: 'Senior Engineer',
    job_id: 'j1',
    stage: 'applied',
    timestamp: new Date().toISOString(),
  },
  {
    id: '2',
    type: 'stage_change',
    candidate_name: 'Bob Martinez',
    candidate_id: 'c2',
    job_title: 'Designer',
    job_id: 'j2',
    stage: 'interview',
    timestamp: new Date(Date.now() - 3600000).toISOString(), // 1 hour ago
  },
];

describe('ActivityFeed', () => {
  it('renders empty state when no activities', () => {
    render(<ActivityFeed activities={[]} />);
    expect(screen.getByText('No recent activity')).toBeInTheDocument();
  });

  it('renders Recent Activity header', () => {
    render(<ActivityFeed activities={mockActivities} />);
    expect(screen.getByText('Recent Activity')).toBeInTheDocument();
  });

  it('displays candidate names', () => {
    render(<ActivityFeed activities={mockActivities} />);
    expect(screen.getByText('Alice Chen')).toBeInTheDocument();
    expect(screen.getByText('Bob Martinez')).toBeInTheDocument();
  });

  it('displays job titles', () => {
    render(<ActivityFeed activities={mockActivities} />);
    expect(screen.getByText('Senior Engineer')).toBeInTheDocument();
    expect(screen.getByText('Designer')).toBeInTheDocument();
  });

  it('shows stage badge for stage_change type', () => {
    render(<ActivityFeed activities={mockActivities} />);
    expect(screen.getByText('interview')).toBeInTheDocument();
  });

  it('shows "applied for" text for new_application type', () => {
    render(<ActivityFeed activities={mockActivities} />);
    expect(screen.getByText(/applied for/)).toBeInTheDocument();
  });

  it('limits display to 10 activities', () => {
    const manyActivities = Array.from({ length: 15 }, (_, i) => ({
      id: String(i),
      type: 'new_application',
      candidate_name: `Candidate ${i}`,
      candidate_id: `c${i}`,
      job_title: 'Job',
      job_id: 'j1',
      stage: 'applied',
      timestamp: new Date().toISOString(),
    }));
    render(<ActivityFeed activities={manyActivities} />);
    // Only first 10 should be rendered
    expect(screen.getByText('Candidate 0')).toBeInTheDocument();
    expect(screen.getByText('Candidate 9')).toBeInTheDocument();
    expect(screen.queryByText('Candidate 10')).not.toBeInTheDocument();
  });
});
