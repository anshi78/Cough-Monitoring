// StatCard — KPI metric card with icon, trend, and staggered animation
import { Card, Label } from './Card';
import { ChevronUp, ChevronDown, Minus } from 'lucide-react';

const StatCard = ({ label, value, unit, sub, color = '#2563EB', icon: Icon, trend }) => (
  <Card elevated className="stat-card">
    <div className="stat-card-header">
      <div>
        <Label>{label}</Label>
        <div className="stat-card-value">
          <span className="number" style={{ color }}>{value}</span>
          {unit && <span className="unit">{unit}</span>}
        </div>
        {sub && <div className="stat-card-sub">{sub}</div>}
      </div>
      {Icon && (
        <div className="stat-card-icon" style={{ background: color + '12' }}>
          <Icon size={20} color={color} />
        </div>
      )}
    </div>
    {trend !== undefined && (
      <div className="stat-card-trend">
        {trend > 0
          ? <ChevronUp size={14} color="#EF4444" />
          : trend < 0
            ? <ChevronDown size={14} color="#22C55E" />
            : <Minus size={14} color="#64748B" />}
        <span style={{ color: trend > 0 ? '#EF4444' : trend < 0 ? '#22C55E' : '#64748B' }}>
          {Math.abs(trend)}% vs yesterday
        </span>
      </div>
    )}
  </Card>
);

export default StatCard;
