// Shared small UI components — Card, Label, Badge, EmptyState, ClientTime, ClientDate
import { useState, useEffect } from 'react';

// ── Card ──────────────────────────────────────────────────────────
export const Card = ({ children, className = '', elevated, style = {} }) => (
  <div
    className={`card ${elevated ? 'card-elevated' : ''} ${className}`}
    style={style}
  >
    {children}
  </div>
);

// ── Label ─────────────────────────────────────────────────────────
export const Label = ({ children, style = {} }) => (
  <div className="card-label" style={style}>{children}</div>
);

// ── SeverityBadge ─────────────────────────────────────────────────
export const SeverityBadge = ({ severity }) => (
  <span className={`badge badge-${severity}`}>
    {severity}
  </span>
);

// ── StatusBadge ───────────────────────────────────────────────────
export const StatusBadge = ({ live }) => (
  <div className={`badge ${live ? 'badge-live' : 'badge-demo'}`}>
    <span className="badge-dot" style={{ background: live ? '#22C55E' : '#F59E0B' }} />
    {live ? 'Live Database Connection' : 'Demo Mode (Offline)'}
  </div>
);

// ── EmptyState ────────────────────────────────────────────────────
export const EmptyState = ({ icon: Icon, text }) => (
  <div className="empty-state">
    {Icon && <Icon size={40} className="empty-state-icon" />}
    <div className="empty-state-text">{text}</div>
  </div>
);

// ── ClientTime (hydration-safe) ───────────────────────────────────
export const ClientTime = ({ timestamp, fallback }) => {
  const [mounted, setMounted] = useState(false);
  useEffect(() => { setMounted(true); }, []);

  if (!mounted) return <span suppressHydrationWarning>{fallback || '...'}</span>;

  try {
    const timeStr = timestamp
      ? new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      : fallback || 'N/A';
    return <span suppressHydrationWarning>{timeStr}</span>;
  } catch {
    return <span suppressHydrationWarning>{fallback || 'N/A'}</span>;
  }
};

// ── ClientDate (hydration-safe) ───────────────────────────────────
export const ClientDate = ({ timestamp, options, fallback }) => {
  const [mounted, setMounted] = useState(false);
  useEffect(() => { setMounted(true); }, []);

  if (!mounted) return <span suppressHydrationWarning>{fallback || '...'}</span>;

  try {
    const dateStr = timestamp
      ? new Date(timestamp).toLocaleDateString('en-IN', options)
      : fallback || 'N/A';
    return <span suppressHydrationWarning>{dateStr}</span>;
  } catch {
    return <span suppressHydrationWarning>{fallback || 'N/A'}</span>;
  }
};
