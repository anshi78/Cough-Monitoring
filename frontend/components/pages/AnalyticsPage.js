// Analytics Page — Correlation analysis, scatter chart, and model performance
import { useState, useEffect } from 'react';
import { Card, Label } from '../ui/Card';
import { colors } from '../../lib/tokens';
import { mockCorrelation } from '../../lib/mockData';
import { api } from '../../lib/api';
import {
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';

const tooltipStyle = {
  background: '#FFFFFF',
  border: '1px solid #E2E8F0',
  borderRadius: 10,
  boxShadow: '0 4px 6px -1px rgba(0,0,0,0.07)',
};

const defaultCorrelations = [
  { factor: 'AQI', r: 0.71, p: 0.003, strength: 'Strong positive correlation', color: colors.error },
  { factor: 'PM2.5', r: 0.68, p: 0.005, strength: 'Strong positive correlation', color: colors.orange },
  { factor: 'PM10', r: 0.61, p: 0.012, strength: 'Moderate positive correlation', color: colors.warning },
  { factor: 'Humidity', r: 0.43, p: 0.038, strength: 'Moderate positive correlation', color: colors.primary },
  { factor: 'Temperature', r: 0.22, p: 0.182, strength: 'Not statistically significant', color: '#94A3B8' },
  { factor: 'NO₂', r: 0.19, p: 0.241, strength: 'Not statistically significant', color: '#94A3B8' },
];

const AnalyticsPage = () => {
  const [correlations, setCorrelations] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchCorrelations = async () => {
      try {
        const data = await api.getCorrelations();
        if (data.correlations && data.correlations.length > 0) {
          setCorrelations(data.correlations.map(c => ({
            factor: c.factor,
            r: c.correlation_coefficient,
            p: c.p_value,
            strength: c.interpretation,
            color: c.factor === 'AQI' ? colors.error
              : c.factor === 'PM2.5' ? colors.orange
              : c.factor === 'PM10' ? colors.warning
              : c.factor === 'Humidity' ? colors.primary
              : '#94A3B8',
          })));
        } else {
          setCorrelations(defaultCorrelations);
        }
      } catch (err) {
        setCorrelations(defaultCorrelations);
      } finally {
        setLoading(false);
      }
    };
    fetchCorrelations();
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-header-title">Correlation Analytics</h1>
          <div className="page-header-sub">
            Statistical relationship between environmental factors and cough frequency
          </div>
        </div>
      </div>

      {/* Key finding banner */}
      <div className="key-finding">
        <div className="key-finding-title">Key Finding</div>
        <div className="key-finding-text">
          AQI shows the strongest correlation with cough frequency (r=0.71, p=0.003),
          followed by PM2.5 (r=0.68). Temperature and NO₂ show no statistically significant correlation.
        </div>
      </div>

      <div className="grid-2 animate-in" style={{ marginBottom: 20 }}>
        {/* Correlation table */}
        <Card>
          <Label>Pearson Correlation Coefficients</Label>
          <div style={{ marginTop: 12 }}>
            {correlations.map(c => (
              <div key={c.factor} className="correlation-row">
                <div className="correlation-factor">{c.factor}</div>
                <div className="correlation-bar-track">
                  <div className="correlation-bar-fill" style={{
                    width: `${Math.abs(c.r) * 100}%`,
                    background: c.color,
                  }} />
                </div>
                <div className="correlation-value" style={{ color: c.color }}>
                  {c.r.toFixed(2)}
                </div>
                <div className="correlation-sig" style={{
                  color: c.p < 0.05 ? colors.success : '#94A3B8',
                }}>
                  {c.p < 0.05 ? '✓' : '✗'}
                </div>
              </div>
            ))}
          </div>
          <div style={{ marginTop: 14, fontSize: 11, color: '#64748B' }}>
            ✓ Statistically significant (p &lt; 0.05) &nbsp; ✗ Not significant
          </div>
        </Card>

        {/* Scatter chart */}
        <Card>
          <Label>AQI vs Cough Frequency (30 Days)</Label>
          <ResponsiveContainer width="100%" height={250}>
            <ScatterChart margin={{ top: 10, right: 10, bottom: 20, left: -10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="aqi" name="AQI" tick={{ fill: '#94A3B8', fontSize: 11 }}
                label={{ value: 'AQI', position: 'bottom', fill: '#94A3B8', fontSize: 11, offset: 0 }} />
              <YAxis dataKey="coughs" name="Coughs" tick={{ fill: '#94A3B8', fontSize: 11 }}
                label={{ value: 'Coughs/hr', angle: -90, position: 'insideLeft', fill: '#94A3B8', fontSize: 11 }} />
              <Tooltip cursor={{ strokeDasharray: '3 3' }}
                contentStyle={tooltipStyle} itemStyle={{ color: '#0F172A' }} />
              <Scatter data={mockCorrelation} fill={colors.primary} fillOpacity={0.6} />
            </ScatterChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Model performance */}
      <Card className="animate-in animate-in-delay-1">
        <Label>Model Performance Summary</Label>
        <div className="grid-6" style={{ marginTop: 14 }}>
          {[
            { label: 'ROC-AUC', value: '0.932', color: colors.success },
            { label: 'F1 Score', value: '0.586', color: colors.primary },
            { label: 'Sensitivity', value: '68.1%', color: colors.warning },
            { label: 'Specificity', value: '94.3%', color: colors.success },
            { label: 'Precision', value: '51.3%', color: colors.primary },
            { label: 'Accuracy', value: '92.2%', color: colors.success },
          ].map(({ label, value, color }) => (
            <div key={label} className="metric-box">
              <div className="metric-box-value" style={{ color }}>{value}</div>
              <div className="metric-box-label">{label}</div>
            </div>
          ))}
        </div>
        <div className="model-description">
          The ROC-AUC of 0.932 indicates strong discriminative capability — the model correctly
          ranks a cough sample above a non-cough sample 93.2% of the time across all thresholds.
          F1-score at the default threshold (0.5) is 0.586, improving to 0.640 at the optimal
          threshold of 0.90 identified through validation set search.
        </div>
      </Card>
    </div>
  );
};

export default AnalyticsPage;
