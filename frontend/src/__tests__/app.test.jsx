import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { formatCurrency, formatCompactNumber } from '../utils/formatters';
import { AuthContext } from '../context/useAuth';
import { ProtectedRoute } from '../components/ProtectedRoute';
import { AdminRoute } from '../components/AdminRoute';
import { TradeCopilotDrawer } from '../components/copilot/TradeCopilotDrawer';
import api, { resolveApiBaseUrl } from '../api/client';

describe('TradeAnalytics Frontend Core Units & Components', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it('formats large monetary values accurately across T/B/M units', () => {
    expect(formatCurrency(1.5e12)).toBe('$1.50 T');
    expect(formatCurrency(-2.45e9)).toBe('-$2.45 B');
    expect(formatCurrency(12.3e6, { spaced: false })).toBe('$12.3M');
    expect(formatCurrency(null)).toBe('$0.00');
    expect(formatCompactNumber(5047)).toBe('5,047');
  });

  it('resolves host-only and default API base URLs properly', () => {
    expect(resolveApiBaseUrl()).toBe('/api');
    window.__RUNTIME_CONFIG__ = { API_BASE_URL: 'global-trade-backend.onrender.com/' };
    expect(resolveApiBaseUrl()).toBe('https://global-trade-backend.onrender.com/api');
    delete window.__RUNTIME_CONFIG__;
  });

  it('renders ProtectedRoute children only when authenticated', () => {
    render(
      <MemoryRouter initialEntries={['/']}>
        <AuthContext.Provider value={{ isAuthenticated: false, loading: false }}>
          <Routes>
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <div>Private Content</div>
                </ProtectedRoute>
              }
            />
            <Route path="/login" element={<div>Login Redirect</div>} />
          </Routes>
        </AuthContext.Provider>
      </MemoryRouter>
    );
    expect(screen.getByText('Login Redirect')).toBeInTheDocument();
    expect(screen.queryByText('Private Content')).not.toBeInTheDocument();

    render(
      <MemoryRouter initialEntries={['/']}>
        <AuthContext.Provider value={{ isAuthenticated: true, loading: false }}>
          <Routes>
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <div>Private Content</div>
                </ProtectedRoute>
              }
            />
            <Route path="/login" element={<div>Login Redirect</div>} />
          </Routes>
        </AuthContext.Provider>
      </MemoryRouter>
    );
    expect(screen.getByText('Private Content')).toBeInTheDocument();
  });

  it('blocks non-admin roles on AdminRoute cleanly', () => {
    render(
      <MemoryRouter>
        <AuthContext.Provider value={{ user: { username: 'trader', role: 'USER' }, isAdmin: false }}>
          <AdminRoute>
            <div>Admin Panel</div>
          </AdminRoute>
        </AuthContext.Provider>
      </MemoryRouter>
    );
    expect(screen.getByText('Access Denied')).toBeInTheDocument();
    expect(screen.queryByText('Admin Panel')).not.toBeInTheDocument();
  });

  it('opens TradeCopilotDrawer and submits grounded queries with session history', async () => {
    const postSpy = vi.spyOn(api, 'post').mockResolvedValueOnce({
      data: {
        question: 'Check USA concentration risk',
        detected_intent: 'RISK',
        detected_entities: { reporters: ['USA'] },
        answer_markdown: '### Trade Risk & Anomaly Brief: United States (USA)',
        citations: [
          {
            source_engine: 'TCRI Concentration & Hybrid Anomaly Engine',
            pipeline: 'Pipeline A (TOTAL)',
            summary: 'Verified TCRI response',
            data_provenance: 'UN_COMTRADE_TOTAL',
          },
        ],
        suggested_followups: ['Forecast USA exports for 3 years'],
      },
    });

    render(<TradeCopilotDrawer />);
    const toggleBtn = screen.getByRole('button', { name: /trade copilot/i });
    fireEvent.click(toggleBtn);

    const input = screen.getByPlaceholderText(/ask about tariffs/i);
    fireEvent.change(input, { target: { value: 'Check USA concentration risk' } });
    fireEvent.submit(input.closest('form'));

    await waitFor(() => {
      expect(screen.getByText(/Trade Risk & Anomaly Brief: United States/i)).toBeInTheDocument();
    });
    expect(postSpy).toHaveBeenCalledWith(
      '/copilot/ask',
      expect.objectContaining({
        question: 'Check USA concentration risk',
        history: expect.any(Array),
      })
    );
  });
});
