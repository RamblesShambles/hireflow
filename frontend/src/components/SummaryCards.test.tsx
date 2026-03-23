import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import SummaryCards from './SummaryCards';

const mockData = {
  open_jobs: 5,
  total_candidates: 42,
  interviews_today: 3,
  offers_pending: 2,
};

describe('SummaryCards', () => {
  it('renders all four summary cards', () => {
    render(<SummaryCards data={mockData} />);
    expect(screen.getByText('Open Jobs')).toBeInTheDocument();
    expect(screen.getByText('Total Candidates')).toBeInTheDocument();
    expect(screen.getByText('Interviews Today')).toBeInTheDocument();
    expect(screen.getByText('Offers Pending')).toBeInTheDocument();
  });

  it('displays correct values', () => {
    render(<SummaryCards data={mockData} />);
    expect(screen.getByText('5')).toBeInTheDocument();
    expect(screen.getByText('42')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
  });

  it('renders with zero values', () => {
    const zeroData = {
      open_jobs: 0,
      total_candidates: 0,
      interviews_today: 0,
      offers_pending: 0,
    };
    render(<SummaryCards data={zeroData} />);
    const zeros = screen.getAllByText('0');
    expect(zeros.length).toBe(4);
  });
});
