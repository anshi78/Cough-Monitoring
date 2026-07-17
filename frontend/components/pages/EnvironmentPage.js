// Environment Page — Environmental data with AQI, charts, and reference scale
import { useState, useEffect } from 'react';
import { Card, Label } from '../ui/Card';
import StatCard from '../ui/StatCard';
import { colors } from '../../lib/tokens';
import { mockEnvHistory } from '../../lib/mockData';
import { api } from '../../lib/api';
import { Wind, Cloud, CloudRain, Zap, Thermometer, Droplets } from 'lucide-react';
import {
  AreaChart, Area, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
} from 'recharts';

const tooltipStyle = {
  background: '#FFFFFF',
  border: '1px solid #E2E8F0',
  borderRadius: 10,
  boxShadow: '0 4px 6px -1px rgba(0,0,0,0.07)',
};

const EnvironmentPage = ({ coords }) => {
  const [env, setEnv] = useState({
    aqi: 156, pm25: 87.3, pm10: 124.6, no2: 28.1,
    temp: 34.2, humidity: 65, desc: 'Haze', city: 'Your Location',
  });
  const [history, setHistory] = useState(mockEnvHistory);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchEnvData = async () => {
      try {
        const curData = await api.getCurrentEnvironment(coords);
        setEnv({
          aqi: curData.aqi || 0,
          pm25: curData.pm25 || 0,
          pm10: curData.pm10 || 0,
          no2: curData.no2 || 0,
          temp: curData.temperature || 0,
          humidity: curData.humidity || 0,
          desc: curData.weather_desc || 'Unknown',
          city: curData.city || 'Your Location',
        });
      } catch (err) {
        console.error('Error fetching env current:', err);
      }

      try {
        const histData = await api.getEnvironmentHistory(7);
        if (histData.length > 0) {
          setHistory(histData.map(r => ({
            date: new Date(r.timestamp).toLocaleDateString([], { weekday: 'short' }),
            aqi: r.aqi,
            pm25: r.pm25,
            humidity: r.humidity,
            temp: r.temperature,
          })));
        }
      } catch (err) {
        console.error('Error fetching env history:', err);
      }

      setLoading(false);
    };
    fetchEnvData();
  }, [coords]);

  const envCards = [
    { label: 'AQI', value: env.aqi, unit: '', color: colors.error, icon: Wind },
    { label: 'PM2.5', value: env.pm25, unit: 'μg/m³', color: colors.orange, icon: Cloud },
    { label: 'PM10', value: env.pm10, unit: 'μg/m³', color: colors.warning, icon: CloudRain },
    { label: 'NO₂', value: env.no2, unit: 'μg/m³', color: colors.purple, icon: Zap },
    { label: 'Temperature', value: env.temp, unit: '°C', color: colors.orange, icon: Thermometer },
    { label: 'Humidity', value: env.humidity, unit: '%', color: colors.primary, icon: Droplets },
  ];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-header-title">Environmental Data</h1>
          <div className="page-header-sub">
            {env.city} — Live readings from WAQI &amp; OpenWeatherMap
          </div>
        </div>
      </div>

      {/* Current conditions */}
      <div className="grid-3" style={{ marginBottom: 20 }}>
        {envCards.map(c => (
          <StatCard key={c.label} label={c.label} value={c.value} unit={c.unit} color={c.color} icon={c.icon} />
        ))}
      </div>

      {/* 7-day history */}
      <div className="grid-2 animate-in animate-in-delay-1" style={{ marginBottom: 20 }}>
        <Card>
          <Label>AQI — 7 Days</Label>
          <ResponsiveContainer width="100%" height={190}>
            <AreaChart data={history} margin={{ top: 10, right: 10, bottom: 0, left: -10 }}>
              <defs>
                <linearGradient id="aqiGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={colors.error} stopOpacity={0.15} />
                  <stop offset="95%" stopColor={colors.error} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="date" tick={{ fill: '#94A3B8', fontSize: 11 }} />
              <YAxis tick={{ fill: '#94A3B8', fontSize: 11 }} />
              <Tooltip contentStyle={tooltipStyle} itemStyle={{ color: colors.error }} labelStyle={{ color: '#64748B' }} />
              <Area type="monotone" dataKey="aqi" stroke={colors.error} strokeWidth={2} fill="url(#aqiGrad)" dot={false} name="AQI" />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        <Card>
          <Label>Temperature &amp; Humidity — 7 Days</Label>
          <ResponsiveContainer width="100%" height={190}>
            <LineChart data={history} margin={{ top: 10, right: 10, bottom: 0, left: -10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="date" tick={{ fill: '#94A3B8', fontSize: 11 }} />
              <YAxis tick={{ fill: '#94A3B8', fontSize: 11 }} />
              <Tooltip contentStyle={tooltipStyle} labelStyle={{ color: '#64748B' }} />
              <Line type="monotone" dataKey="temp" stroke={colors.orange} strokeWidth={2} dot={false} name="Temp (°C)" />
              <Line type="monotone" dataKey="humidity" stroke={colors.primary} strokeWidth={2} dot={false} name="Humidity (%)" />
              <Legend iconType="circle" iconSize={8}
                formatter={v => <span style={{ color: '#64748B', fontSize: 12 }}>{v}</span>} />
            </LineChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* AQI scale reference */}
      <Card className="animate-in animate-in-delay-2">
        <Label>AQI Reference Scale</Label>
        <div className="aqi-scale" style={{ marginTop: 14 }}>
          {[
            { range: '0–50', label: 'Good', color: '#10B981' },
            { range: '51–100', label: 'Moderate', color: colors.warning },
            { range: '101–150', label: 'Unhealthy (Sensitive)', color: colors.orange },
            { range: '151–200', label: 'Unhealthy', color: colors.error },
            { range: '201–300', label: 'Very Unhealthy', color: '#7C3AED' },
            { range: '300+', label: 'Hazardous', color: '#991B1B' },
          ].map(({ range, label, color }) => (
            <div key={range} className="aqi-scale-item" style={{
              background: color + '0D',
              border: `1px solid ${color}22`,
            }}>
              <div className="aqi-scale-range" style={{ color }}>{range}</div>
              <div className="aqi-scale-label">{label}</div>
            </div>
          ))}
        </div>
        <div className="location-bar">
          <span style={{ color: '#64748B' }}>Current Location: </span>
          <span style={{ fontWeight: 700, color: colors.error }}>{env.city} AQI {env.aqi} — {env.desc}</span>
          <span style={{ color: '#64748B', fontSize: 12 }}> · Keep windows closed during poor air quality periods</span>
        </div>
      </Card>
    </div>
  );
};

export default EnvironmentPage;
