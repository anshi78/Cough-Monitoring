// CoughWatch — Main Entry Point
// Acoustic Cough Detection Dashboard
// Refactored from monolithic 1354-line file into modular components

import { useState, useEffect, useCallback } from 'react';
import { Loader } from 'lucide-react';

// Layout
import Sidebar from '../components/layout/Sidebar';

// Pages
import DashboardPage from '../components/pages/DashboardPage';
import MonitorPage from '../components/pages/MonitorPage';
import HistoryPage from '../components/pages/HistoryPage';
import EnvironmentPage from '../components/pages/EnvironmentPage';
import AnalyticsPage from '../components/pages/AnalyticsPage';

// Toast
import { ToastProvider } from '../components/ui/Toast';

// Data
import { api } from '../lib/api';
import { fallbackData } from '../lib/mockData';

export default function App() {
  const [page, setPage] = useState('dashboard');
  const [liveData, setLiveData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sessionId, setSessionId] = useState(null);
  const [sessionActive, setSessionActive] = useState(false);
  const [mounted, setMounted] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [coords, setCoords] = useState(null);

  // Ask for HTML5 browser location on mount
  useEffect(() => {
    setMounted(true);
    if (typeof window !== 'undefined' && navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const newCoords = {
            lat: position.coords.latitude,
            lon: position.coords.longitude
          };
          setCoords(newCoords);
          console.log("📍 HTML5 Geolocation success:", newCoords);
        },
        (error) => {
          console.warn("📍 Geolocation permission denied or failed, falling back to IP/env defaults:", error.message);
        }
      );
    }
  }, []);

  // Fetch dashboard data
  const fetchDashboardData = useCallback(async (currentCoords) => {
    try {
      const data = await api.getDashboardSummary(currentCoords || coords);
      setLiveData(data);
    } catch (err) {
      console.error('Failed to fetch dashboard summary:', err);
    } finally {
      setLoading(false);
    }
  }, [coords]);

  // Fetch when coordinates are resolved
  useEffect(() => {
    if (!mounted) return;
    fetchDashboardData(coords);
  }, [mounted, coords, fetchDashboardData]);

  // Check active sessions + periodic fetch
  useEffect(() => {
    if (!mounted) return;

    const checkActiveSession = async () => {
      try {
        const sessions = await api.getSessions(5);
        if (sessions.length > 0 && !sessions[0].ended_at) {
          setSessionId(sessions[0].id);
          setSessionActive(true);
        }
      } catch (err) {
        console.error('Failed to check active session:', err);
      }
    };

    checkActiveSession();

    const interval = setInterval(() => fetchDashboardData(coords), 10000);
    return () => clearInterval(interval);
  }, [mounted, coords, fetchDashboardData]);

  // Close mobile menu on page change
  useEffect(() => {
    setMobileOpen(false);
  }, [page]);

  const currentData = liveData || fallbackData;
  const isLive = liveData !== null;

  // SSR loading state
  if (!mounted) {
    return (
      <div style={{
        minHeight: '100vh',
        background: '#F8FAFC',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}>
        <Loader size={32} className="spinner" color="#2563EB" />
      </div>
    );
  }

  const pages = {
    dashboard: <DashboardPage data={currentData} live={isLive} />,
    monitor: (
      <MonitorPage
        sessionId={sessionId}
        setSessionId={setSessionId}
        sessionActive={sessionActive}
        setSessionActive={setSessionActive}
        onCoughDetected={() => fetchDashboardData(coords)}
      />
    ),
    history: <HistoryPage />,
    environment: <EnvironmentPage coords={coords} />,
    analytics: <AnalyticsPage />,
  };

  return (
    <ToastProvider>
      <div className="app-layout">
        <Sidebar
          page={page}
          setPage={setPage}
          sessionActive={sessionActive}
          sessionId={sessionId}
          mobileOpen={mobileOpen}
          setMobileOpen={setMobileOpen}
        />
        <main className="main-content" role="main">
          <h1 className="sr-only">CoughWatch — {page.charAt(0).toUpperCase() + page.slice(1)}</h1>
          {pages[page]}
        </main>
      </div>
    </ToastProvider>
  );
}