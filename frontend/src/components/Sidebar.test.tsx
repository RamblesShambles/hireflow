import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import Sidebar from './Sidebar';

function renderSidebar(collapsed = false) {
  const onToggle = vi.fn();
  const result = render(
    <BrowserRouter>
      <Sidebar collapsed={collapsed} onToggle={onToggle} />
    </BrowserRouter>
  );
  return { ...result, onToggle };
}

describe('Sidebar', () => {
  it('renders navigation links when expanded', () => {
    renderSidebar(false);
    expect(screen.getByText('Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Jobs')).toBeInTheDocument();
    expect(screen.getByText('Candidates')).toBeInTheDocument();
    expect(screen.getByText('Calendar')).toBeInTheDocument();
    expect(screen.getByText('Analytics')).toBeInTheDocument();
  });

  it('renders HireFlow brand when expanded', () => {
    renderSidebar(false);
    expect(screen.getByText('HireFlow')).toBeInTheDocument();
  });

  it('hides text labels when collapsed', () => {
    renderSidebar(true);
    expect(screen.queryByText('Dashboard')).not.toBeInTheDocument();
    expect(screen.queryByText('HireFlow')).not.toBeInTheDocument();
  });

  it('calls onToggle when collapse button is clicked', () => {
    const { onToggle } = renderSidebar(false);
    const button = screen.getByRole('button', { name: 'Collapse sidebar' });
    fireEvent.click(button);
    expect(onToggle).toHaveBeenCalledOnce();
  });

  it('shows expand label when collapsed', () => {
    renderSidebar(true);
    expect(screen.getByRole('button', { name: 'Expand sidebar' })).toBeInTheDocument();
  });
});
