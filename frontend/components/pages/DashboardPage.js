// Dashboard Page — Overview with stats, charts, alerts, and recent events
import { Card, Label, SeverityBadge, StatusBadge, ClientTime, ClientDate, EmptyState } from '../ui/Card';
import StatCard from '../ui/StatCard';
import AQIGauge from '../ui/AQIGauge';
import { colors } from '../../lib/tokens';
import { mockHourly } from '../../lib/mockData';
import {
  Activity, BarChart2, Wind, Clock, AlertTriangle, CheckCircle, Thermometer, Droplets,
} from 'lucide-react';
import {
  AreaChart, Area, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
} from 'recharts';

const tooltipStyle = {
  background: '#FFFFFF',
  border: '1px solid #E2E8F0',
  borderRadius: 10,
  boxShadow: '0 4px 6px -1px rgba(0,0,0,0.07)',
};

const DashboardPage = ({ data, live }) => {
  const env = data.environment || { aqi: 156, pm25: 87.3, temp: 34.2, humidity: 65 };
  const todayCount = data.today?.cough_count !== undefined ? data.today.cough_count : 23;
  const weekCount = data.weekly?.cough_count !== undefined ? data.weekly.cough_count : 142;

  let trend = 0;
  if (data.weekly?.trend === 'increasing') trend = 15;
  else if (data.weekly?.trend === 'decreasing') trend = -8;

  const alerts = data.alerts || [];

  // Parse hourly data
  let hourlyData = mockHourly;
  if (data.hourly_today && data.hourly_today.length > 0) {
    hourlyData = data.hourly_today.map(h => ({
      hour: typeof h.hour === 'number' ? `${h.hour}:00` : h.hour,
      coughs: h.cough_count !== undefined ? h.cough_count : h.coughs,
      aqi: h.aqi !== undefined ? h.aqi : env.aqi,
    }));
  }

  // Parse severity distribution
  const sevDist = data.stats?.severity_distribution || { mild: 12, moderate: 8, severe: 3 };
  const pieData = [
    { name: 'Mild', value: sevDist.mild || 0, color: colors.mild },
    { name: 'Moderate', value: sevDist.moderate || 0, color: colors.moderate },
    { name: 'Severe', value: sevDist.severe || 0, color: colors.severe },
  ];
  const hasPieData = pieData.some(p => p.value > 0);

  // Parse recent events
  const recentEvents = data.recent_events || [];

  return (
    <div>
      {/* Header */}
      <div className="page-header">
        <div>
          <h1 className="page-header-title">Overview</h1>
          <div className="page-header-sub">
            Today, <ClientDate timestamp={new Date()} options={{ weekday: 'long', day: 'numeric', month: 'long' }} fallback="..." />
          </div>
        </div>
        <div className="page-header-actions">
          <StatusBadge live={live} />
        </div>
      </div>

      {/* Alert banner */}
      {alerts.length > 0 ? (
        <div className={`alert-banner ${alerts[0].severity === 'high' ? 'alert-banner-error' : 'alert-banner-warning'}`}>
          <AlertTriangle size={18} color={alerts[0].severity === 'high' ? colors.error : colors.warning} />
          <div>
            <span className="alert-banner-title" style={{ color: alerts[0].severity === 'high' ? colors.error : colors.warning }}>
              {alerts[0].title} —{' '}
            </span>
            <span className="alert-banner-message">{alerts[0].message}</span>
          </div>
        </div>
      ) : (
        <div className="alert-banner alert-banner-success">
          <CheckCircle size={18} color={colors.success} />
          <div>
            <span className="alert-banner-title" style={{ color: colors.success }}>Normal Cough Activity — </span>
            <span className="alert-banner-message">
              No high frequency alerts. Air quality is within normal limits.
            </span>
          </div>
        </div>
      )}

      {/* Stat grid */}
      <div className="grid-4" style={{ marginBottom: 24 }}>
        <StatCard label="Coughs Today" value={todayCount} unit="events" color={colors.primary} icon={Activity} trend={trend} />
        <StatCard label="This Week" value={weekCount} unit="total" color={colors.purple} icon={BarChart2} trend={trend ? -trend : undefined} />
        <StatCard label="Current AQI" value={env.aqi} unit="AQI" color={env.aqi > 150 ? colors.error : env.aqi > 100 ? colors.warning : colors.success} icon={Wind} />
        <StatCard label="Avg/Hour" value={(todayCount / 24).toFixed(1)} unit="/hr" color={colors.warning} icon={Clock} />
      </div>

      {/* Charts row */}
      <div className="grid-2-1 animate-in animate-in-delay-1" style={{ marginBottom: 24 }}>
        <Card>
          <Label>Coughs Per Hour — Today</Label>
          <ResponsiveContainer width="100%" height={210}>
            <AreaChart data={hourlyData} margin={{ top: 10, right: 10, bottom: 0, left: -10 }}>
              <defs>
                <linearGradient id="coughGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={colors.primary} stopOpacity={0.2} />
                  <stop offset="95%" stopColor={colors.primary} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="hour" tick={{ fill: '#94A3B8', fontSize: 10 }} interval={3} />
              <YAxis tick={{ fill: '#94A3B8', fontSize: 10 }} />
              <Tooltip contentStyle={tooltipStyle} labelStyle={{ color: '#64748B' }} itemStyle={{ color: colors.primary }} />
              <Area type="monotone" dataKey="coughs" stroke={colors.primary} strokeWidth={2} fill="url(#coughGrad)" dot={false} />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        <Card style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
          <Label style={{ textAlign: 'center' }}>Current Air Quality</Label>
          <AQIGauge aqi={env.aqi} />
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginTop: 16, width: '100%' }}>
            {[
              { icon: Thermometer, label: 'Temp', value: `${(env.temperature !== undefined ? env.temperature : env.temp || 0).toFixed(1)}°C`, color: colors.orange },
              { icon: Droplets, label: 'Humidity', value: `${env.humidity}%`, color: colors.primary },
            ].map(({ icon: Icon, label, value, color }) => (
              <div key={label} className="env-chip">
                <Icon size={14} color={color} />
                <div>
                  <div className="env-chip-label">{label}</div>
                  <div className="env-chip-value">{value}</div>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* Severity + recent events */}
      <div className="grid-1-2 animate-in animate-in-delay-2">
        <Card>
          <Label>Severity Breakdown</Label>
          {hasPieData ? (
            <ResponsiveContainer width="100%" height={190}>
              <PieChart>
                <Pie data={pieData.filter(p => p.value > 0)} cx="50%" cy="50%" innerRadius={45} outerRadius={70} dataKey="value" paddingAngle={3}>
                  {pieData.filter(p => p.value > 0).map((p, i) => <Cell key={i} fill={p.color} />)}
                </Pie>
                <Tooltip contentStyle={tooltipStyle} itemStyle={{ color: '#0F172A' }} />
                <Legend iconType="circle" iconSize={8} formatter={v => <span style={{ color: '#64748B', fontSize: 12 }}>{v}</span>} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState text="No cough events recorded yet" />
          )}
        </Card>

        <Card>
          <Label>Recent Cough Events</Label>
          <div style={{ marginTop: 8 }}>
            {recentEvents.length > 0 ? (
              recentEvents.map(e => {
                const timeEl = e.timestamp
                  ? <ClientTime timestamp={e.timestamp} fallback={e.time || '...'} />
                  : <span>{e.time || 'N/A'}</span>;
                const confidence = e.confidence !== undefined ? e.confidence : e.audio_prob || 0.0;
                return (
                  <div key={e.id} className="event-row">
                    <div className="event-row-time">
                      <div className="event-dot" style={{
                        background: e.severity === 'severe' ? colors.severe : e.severity === 'moderate' ? colors.moderate : colors.mild
                      }} />
                      <span className="event-time-text">{timeEl}</span>
                    </div>
                    <SeverityBadge severity={e.severity} />
                    <span className="event-duration">{e.duration_ms ? `${e.duration_ms}ms` : 'Audio'}</span>
                    <span className="event-confidence">{(confidence * 100).toFixed(0)}% conf.</span>
                  </div>
                );
              })
            ) : (
              <EmptyState text="No recent coughs detected" />
            )}
          </div>
        </Card>
      </div>
    </div>
  );
};

export default DashboardPage;
