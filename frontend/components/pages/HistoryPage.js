// History Page — Cough event history with filtering and weekly chart
import { useState, useEffect } from 'react';
import { Card, Label, SeverityBadge, ClientTime, EmptyState } from '../ui/Card';
import { colors } from '../../lib/tokens';
import { mockEvents, mockWeekly } from '../../lib/mockData';
import { api } from '../../lib/api';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
} from 'recharts';

const tooltipStyle = {
  background: '#FFFFFF',
  border: '1px solid #E2E8F0',
  borderRadius: 10,
  boxShadow: '0 4px 6px -1px rgba(0,0,0,0.07)',
};

const HistoryPage = () => {
  const [events, setEvents] = useState([]);
  const [stats, setStats] = useState(null);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        const [eventsData, statsData] = await Promise.all([
          api.getCoughHistory(100),
          api.getHistoryStats(7),
        ]);
        setEvents(eventsData);
        setStats(statsData);
      } catch (err) {
        console.error('Error fetching history:', err);
        setEvents(mockEvents);
      } finally {
        setLoading(false);
      }
    };
    fetchHistory();
  }, []);

  const filtered = filter === 'all'
    ? events
    : events.filter(e => e.severity === filter);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-header-title">Cough History</h1>
          <div className="page-header-sub">All detected events with severity and confidence</div>
        </div>
      </div>

      {/* Weekly bar chart */}
      <Card style={{ marginBottom: 20 }} className="animate-in">
        <Label>7-Day Cough Frequency</Label>
        <ResponsiveContainer width="100%" height={210}>
          <BarChart data={mockWeekly} margin={{ top: 10, right: 10, bottom: 0, left: -10 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
            <XAxis dataKey="day" tick={{ fill: '#94A3B8', fontSize: 11 }} />
            <YAxis tick={{ fill: '#94A3B8', fontSize: 11 }} />
            <Tooltip contentStyle={tooltipStyle} labelStyle={{ color: '#64748B' }} />
            <Bar dataKey="mild" fill={colors.mild} stackId="a" radius={[0, 0, 0, 0]} />
            <Bar dataKey="moderate" fill={colors.moderate} stackId="a" radius={[0, 0, 0, 0]} />
            <Bar dataKey="severe" fill={colors.severe} stackId="a" radius={[4, 4, 0, 0]} />
            <Legend iconType="circle" iconSize={8}
              formatter={v => <span style={{ color: '#64748B', fontSize: 12, textTransform: 'capitalize' }}>{v}</span>} />
          </BarChart>
        </ResponsiveContainer>
      </Card>

      {/* Filter + table */}
      <Card className="animate-in animate-in-delay-1">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16, flexWrap: 'wrap', gap: 12 }}>
          <Label>Event Log</Label>
          <div className="filter-pills">
            {['all', 'mild', 'moderate', 'severe'].map(f => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`filter-pill ${filter === f ? 'active' : ''}`}
              >
                {f}
              </button>
            ))}
          </div>
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                {['Time', 'Severity', 'Confidence', 'Duration', 'Source'].map(h => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map((e, i) => {
                const timeEl = e.timestamp
                  ? <ClientTime timestamp={e.timestamp} fallback={e.time || '...'} />
                  : <span>{e.time || 'N/A'}</span>;
                const confidence = e.confidence !== undefined ? e.confidence : e.audio_prob || 0.0;
                const duration = e.duration_ms !== undefined ? e.duration_ms : e.duration || 0;

                return (
                  <tr key={e.id || i}>
                    <td style={{ color: '#64748B' }}>{timeEl}</td>
                    <td><SeverityBadge severity={e.severity} /></td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <div className="confidence-bar-track">
                          <div className="confidence-bar-fill" style={{ width: `${confidence * 100}%` }} />
                        </div>
                        <span style={{ fontSize: 12, color: '#64748B', width: 36, flexShrink: 0 }}>
                          {(confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                    </td>
                    <td style={{ color: '#0F172A' }}>{duration}ms</td>
                    <td style={{ color: '#64748B', fontSize: 12 }}>Audio</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {filtered.length === 0 && (
          <EmptyState text={`No ${filter} events found`} />
        )}
      </Card>
    </div>
  );
};

export default HistoryPage;
