// AQI Gauge — Semi-circular gauge visualization for Air Quality Index
import { colors } from '../../lib/tokens';

const AQIGauge = ({ aqi }) => {
  const pct = Math.min(aqi / 300, 1);
  const color = aqi < 50 ? colors.success : aqi < 100 ? colors.warning : aqi < 200 ? colors.orange : colors.error;
  const label = aqi < 50 ? 'Good' : aqi < 100 ? 'Moderate' : aqi < 150 ? 'Unhealthy (Sensitive)' : aqi < 200 ? 'Unhealthy' : 'Very Unhealthy';

  return (
    <div className="aqi-gauge">
      <div style={{ position: 'relative', display: 'inline-block' }}>
        <svg width={140} height={80} viewBox="0 0 140 80" role="img" aria-label={`Air Quality Index: ${aqi} - ${label}`}>
          <path d="M 10 75 A 60 60 0 0 1 130 75" fill="none" stroke="#E2E8F0" strokeWidth={14} strokeLinecap="round" />
          <path
            d="M 10 75 A 60 60 0 0 1 130 75"
            fill="none" stroke={color} strokeWidth={14} strokeLinecap="round"
            strokeDasharray={`${pct * 188} 188`}
            style={{ transition: 'stroke-dasharray 0.8s ease' }}
          />
          <text x="70" y="72" textAnchor="middle" fill={color} fontSize="22" fontWeight="700">{aqi}</text>
        </svg>
      </div>
      <div className="aqi-gauge-label" style={{ color }}>{label}</div>
    </div>
  );
};

export default AQIGauge;
