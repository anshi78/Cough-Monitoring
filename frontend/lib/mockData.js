// Mock & fallback data — extracted from the original monolithic index.js
// Used when the backend API is unavailable

export const mockHourly = Array.from({ length: 24 }, (_, h) => ({
  hour: `${h}:00`,
  coughs: Math.max(0, Math.round(
    (h >= 6 && h <= 9 ? 8 : h >= 20 && h <= 23 ? 6 : 2)
    + Math.random() * 4 - 2
  )),
  aqi: 120 + Math.round(Math.random() * 60 - 20),
}));

export const mockWeekly = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map(d => ({
  day: d,
  coughs: Math.round(15 + Math.random() * 25),
  mild: Math.round(8 + Math.random() * 10),
  moderate: Math.round(4 + Math.random() * 6),
  severe: Math.round(1 + Math.random() * 3),
}));

export const mockCorrelation = Array.from({ length: 30 }, (_, i) => ({
  aqi: 80 + Math.round(Math.random() * 150),
  coughs: Math.round(5 + Math.random() * 20),
  day: i + 1,
}));

export const mockEvents = [
  { id: 1, time: "09:23 AM", severity: "severe", confidence: 0.91, duration: 520 },
  { id: 2, time: "09:41 AM", severity: "moderate", confidence: 0.78, duration: 380 },
  { id: 3, time: "10:15 AM", severity: "mild", confidence: 0.65, duration: 290 },
  { id: 4, time: "11:02 AM", severity: "moderate", confidence: 0.82, duration: 410 },
  { id: 5, time: "11:47 AM", severity: "mild", confidence: 0.71, duration: 310 },
  { id: 6, time: "02:18 PM", severity: "severe", confidence: 0.88, duration: 490 },
  { id: 7, time: "03:05 PM", severity: "mild", confidence: 0.62, duration: 270 },
  { id: 8, time: "04:33 PM", severity: "moderate", confidence: 0.75, duration: 360 },
];

export const mockEnvHistory = Array.from({ length: 7 }, (_, i) => ({
  date: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][i],
  aqi: 100 + Math.round(Math.random() * 100),
  pm25: 40 + Math.round(Math.random() * 60),
  humidity: 50 + Math.round(Math.random() * 30),
  temp: 28 + Math.round(Math.random() * 8),
}));

export const fallbackData = {
  today: { cough_count: 23, date: new Date().toISOString().split('T')[0] },
  weekly: { cough_count: 142, avg_per_day: 20.3, trend: "increasing" },
  recent_events: mockEvents.slice(0, 5).map(e => ({
    id: e.id,
    timestamp: new Date().toISOString(),
    severity: e.severity,
    confidence: e.confidence,
  })),
  hourly_today: mockHourly,
  stats: {
    total_coughs: 142,
    avg_coughs_per_day: 20.3,
    trend: "increasing",
    severity_distribution: { mild: 12, moderate: 8, severe: 3 },
  },
  environment: {
    aqi: 156,
    temperature: 34.2,
    humidity: 65,
    pm25: 87.3,
    pm10: 124.6,
    no2: 28.1,
    co: 1.2,
  },
  alerts: [
    { type: 'warning', title: 'Poor Air Quality', message: 'AQI is 156 (Unhealthy). Limit outdoor activity.', severity: 'high' },
  ],
  system_status: {
    audio_model: "offline",
    database: "offline",
    env_api: "demo",
  },
};
