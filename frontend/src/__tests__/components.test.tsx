import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import ToolCard from '../components/tools/ToolCard';
import { UsageChart } from '../components/analytics/UsageChart';
import LoadingScreen from '../components/LoadingScreen';

// Mock Chart.js
jest.mock('react-chartjs-2', () => ({
  Line: () => <div data-testid="line-chart">Line Chart</div>,
  Bar: () => <div data-testid="bar-chart">Bar Chart</div>,
  Doughnut: () => <div data-testid="doughnut-chart">Doughnut Chart</div>,
}));

describe('ToolCard', () => {
  const mockTool = {
    id: '1',
    name: 'AI Paraphrasing Tool',
    slug: 'paraphrase',
    description: 'Rewrite any text instantly with multiple modes',
    category: 'writing',
    icon: 'pencil-square',
    is_premium: false,
    usage_count: 1234,
  };

  const mockPremiumTool = {
    ...mockTool,
    id: '2',
    name: 'AI Essay Writer',
    slug: 'essay-writer',
    is_premium: true,
  };

  test('renders tool information correctly', () => {
    render(
      <BrowserRouter>
        <ToolCard tool={mockTool} />
      </BrowserRouter>
    );

    expect(screen.getByText('AI Paraphrasing Tool')).toBeInTheDocument();
    expect(screen.getByText(/rewrite any text instantly/i)).toBeInTheDocument();
    expect(screen.getByText('1.2K uses')).toBeInTheDocument();
  });

  test('displays premium badge for premium tools', () => {
    render(
      <BrowserRouter>
        <ToolCard tool={mockPremiumTool} />
      </BrowserRouter>
    );

    expect(screen.getByText('Premium')).toBeInTheDocument();
  });

  test('navigates to tool page on click', () => {
    render(
      <BrowserRouter>
        <ToolCard tool={mockTool} />
      </BrowserRouter>
    );

    const link = screen.getByRole('link');
    expect(link).toHaveAttribute('href', '/tools/paraphrase');
  });

  test('applies hover effect', () => {
    render(
      <BrowserRouter>
        <ToolCard tool={mockTool} />
      </BrowserRouter>
    );

    const card = screen.getByRole('link');
    expect(card).toHaveClass('group');
    
    // Check for hover classes
    const cardContent = card.querySelector('.group-hover\\:shadow-lg');
    expect(cardContent).toBeInTheDocument();
  });
});

describe('UsageChart', () => {
  test('renders line chart by default', () => {
    render(<UsageChart />);
    expect(screen.getByTestId('line-chart')).toBeInTheDocument();
  });

  test('renders bar chart when specified', () => {
    render(<UsageChart chartType="bar" />);
    expect(screen.getByTestId('bar-chart')).toBeInTheDocument();
  });

  test('renders doughnut chart when specified', () => {
    render(<UsageChart chartType="doughnut" />);
    expect(screen.getByTestId('doughnut-chart')).toBeInTheDocument();
  });

  test('accepts custom usage data', () => {
    const customData = [
      { date: '2024-01-01', count: 10 },
      { date: '2024-01-02', count: 20 },
    ];

    render(<UsageChart usageData={customData} />);
    expect(screen.getByTestId('line-chart')).toBeInTheDocument();
  });

  test('accepts custom tool usage data', () => {
    const customToolUsage = [
      { name: 'Tool 1', count: 100, category: 'writing' },
      { name: 'Tool 2', count: 200, category: 'education' },
    ];

    render(<UsageChart chartType="bar" toolUsage={customToolUsage} />);
    expect(screen.getByTestId('bar-chart')).toBeInTheDocument();
  });
});

describe('LoadingScreen', () => {
  test('renders loading animation', () => {
    render(<LoadingScreen />);
    
    // Check for loading text
    expect(screen.getByText(/loading/i)).toBeInTheDocument();
    
    // Check for spinner animation
    const spinner = screen.getByRole('status');
    expect(spinner).toBeInTheDocument();
    expect(spinner).toHaveClass('animate-spin');
  });

  test('has correct accessibility attributes', () => {
    render(<LoadingScreen />);
    
    const spinner = screen.getByRole('status');
    expect(spinner).toHaveAttribute('aria-label', 'Loading');
  });
});