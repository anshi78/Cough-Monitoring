// Design Tokens — Healthcare AI Dashboard
// Inspired by Vercel, Linear, Apple Health, Stripe
// Uses the specified healthcare color palette

export const colors = {
  // Primary
  primary: '#2563EB',
  primaryLight: '#3B82F6',
  primaryLighter: '#DBEAFE',
  primaryDark: '#1D4ED8',

  // Secondary
  secondary: '#10B981',
  secondaryLight: '#34D399',
  secondaryLighter: '#D1FAE5',

  // Backgrounds
  bg: '#F8FAFC',
  bgAlt: '#F1F5F9',
  surface: '#FFFFFF',

  // Text
  text: '#0F172A',
  textSecondary: '#334155',
  muted: '#64748B',
  placeholder: '#94A3B8',

  // Borders
  border: '#E2E8F0',
  borderLight: '#F1F5F9',
  borderFocus: '#2563EB',

  // Status
  success: '#22C55E',
  successLight: '#DCFCE7',
  warning: '#F59E0B',
  warningLight: '#FEF3C7',
  error: '#EF4444',
  errorLight: '#FEE2E2',
  info: '#3B82F6',
  infoLight: '#DBEAFE',

  // Severity
  mild: '#22C55E',
  moderate: '#F59E0B',
  severe: '#EF4444',

  // Accent colors
  purple: '#8B5CF6',
  orange: '#F97316',
  cyan: '#06B6D4',
  pink: '#EC4899',
};

export const shadows = {
  xs: '0 1px 2px rgba(0, 0, 0, 0.04)',
  sm: '0 1px 3px rgba(0, 0, 0, 0.06), 0 1px 2px rgba(0, 0, 0, 0.04)',
  md: '0 4px 6px -1px rgba(0, 0, 0, 0.07), 0 2px 4px -2px rgba(0, 0, 0, 0.05)',
  lg: '0 10px 15px -3px rgba(0, 0, 0, 0.08), 0 4px 6px -4px rgba(0, 0, 0, 0.05)',
  xl: '0 20px 25px -5px rgba(0, 0, 0, 0.08), 0 8px 10px -6px rgba(0, 0, 0, 0.04)',
};

export const radii = {
  sm: '8px',
  md: '12px',
  lg: '14px',
  xl: '16px',
  pill: '9999px',
};

export const spacing = {
  0: '0',
  1: '4px',
  2: '8px',
  3: '12px',
  4: '16px',
  5: '20px',
  6: '24px',
  7: '28px',
  8: '32px',
  9: '36px',
  10: '40px',
  12: '48px',
  16: '64px',
};

export const typography = {
  fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
  sizes: {
    xs: '11px',
    sm: '12px',
    base: '13px',
    md: '14px',
    lg: '16px',
    xl: '18px',
    '2xl': '22px',
    '3xl': '28px',
    '4xl': '34px',
  },
  weights: {
    normal: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
  },
  lineHeights: {
    tight: 1.2,
    normal: 1.5,
    relaxed: 1.7,
  },
};

// Chart theme for Recharts (light mode)
export const chartTheme = {
  gridColor: '#E2E8F0',
  tickColor: '#94A3B8',
  tickFontSize: 11,
  tooltipBg: '#FFFFFF',
  tooltipBorder: '#E2E8F0',
  tooltipRadius: 10,
};
