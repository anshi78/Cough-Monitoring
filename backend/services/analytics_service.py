# backend/services/analytics_service.py
# Computes cough statistics, hourly distributions, and
# environmental correlations from stored data.

from datetime import datetime


class AnalyticsService:
    """
    Computes statistics and correlations from stored data.
    """

    def get_cough_stats(self, db, user_id: int = 1,
                         days: int = 7) -> dict:
        """Calculate cough statistics for a user."""
        from backend.database import CoughEvent, Session
        from datetime import timedelta
        from sqlalchemy import func

        since = datetime.now() - timedelta(days=days)

        # Get all cough events in period
        events = db.query(CoughEvent).join(Session).filter(
            Session.user_id == user_id,
            CoughEvent.timestamp >= since
        ).all()

        if not events:
            return {
                'total_coughs': 0,
                'avg_coughs_per_hour': 0.0,
                'peak_hour': None,
                'most_common_severity': 'none',
                'avg_intensity_db': 0.0,
                'trend': 'stable',
                'severity_distribution': {
                    'mild': 0,
                    'moderate': 0,
                    'severe': 0
                }
            }

        total = len(events)
        hours_monitored = days * 24
        avg_per_hour = round(total / hours_monitored, 2)

        # Find peak hour
        hour_counts = {}
        for e in events:
            h = e.timestamp.hour
            hour_counts[h] = hour_counts.get(h, 0) + 1
        peak_hour = max(hour_counts, key=hour_counts.get) if hour_counts else None

        # Most common severity
        severity_counts = {}
        for e in events:
            severity_counts[e.severity] = severity_counts.get(e.severity, 0) + 1
        most_common = max(severity_counts, key=severity_counts.get) \
            if severity_counts else 'none'

        # Average intensity
        avg_intensity = round(
            sum(e.intensity_db for e in events) / len(events), 2
        )

        # Trend: compare first half vs second half
        mid = len(events) // 2
        first_half = len(events[:mid])
        second_half = len(events[mid:])
        if second_half > first_half * 1.2:
            trend = 'increasing'
        elif second_half < first_half * 0.8:
            trend = 'decreasing'
        else:
            trend = 'stable'

        return {
            'total_coughs': total,
            'avg_coughs_per_hour': avg_per_hour,
            'peak_hour': peak_hour,
            'most_common_severity': most_common,
            'avg_intensity_db': avg_intensity,
            'trend': trend,
            'severity_distribution': {
                'mild': severity_counts.get('mild', 0),
                'moderate': severity_counts.get('moderate', 0),
                'severe': severity_counts.get('severe', 0)
            }
        }

    def get_hourly_distribution(self, db, date_str: str,
                                 user_id: int = 1) -> list:
        """Get cough counts per hour for a specific date."""
        from backend.database import CoughEvent, Session
        from datetime import date, timedelta

        try:
            target_date = date.fromisoformat(date_str)
        except ValueError:
            target_date = date.today()

        start = datetime.combine(target_date, datetime.min.time())
        end = start + timedelta(days=1)

        events = db.query(CoughEvent).join(Session).filter(
            Session.user_id == user_id,
            CoughEvent.timestamp >= start,
            CoughEvent.timestamp < end
        ).all()

        # Build 24-hour distribution
        hourly = {h: {'cough_count': 0, 'intensities': []}
                  for h in range(24)}

        for e in events:
            h = e.timestamp.hour
            hourly[h]['cough_count'] += 1
            hourly[h]['intensities'].append(e.intensity_db)

        result = []
        for h in range(24):
            intensities = hourly[h]['intensities']
            result.append({
                'hour': h,
                'cough_count': hourly[h]['cough_count'],
                'avg_intensity': round(
                    sum(intensities) / len(intensities), 2
                ) if intensities else 0.0
            })

        return result

    def get_env_correlation(self, db, user_id: int = 1,
                             days: int = 7) -> list:
        """
        Calculate Pearson correlation between environmental
        factors and hourly cough frequency.
        """
        from backend.database import CoughEvent, Session, EnvReading
        from datetime import timedelta
        from scipy import stats
        import numpy as np

        since = datetime.now() - timedelta(days=days)

        # Get env readings
        env_readings = db.query(EnvReading).join(Session).filter(
            Session.user_id == user_id,
            EnvReading.timestamp >= since
        ).all()

        # Get cough events
        cough_events = db.query(CoughEvent).join(Session).filter(
            Session.user_id == user_id,
            CoughEvent.timestamp >= since
        ).all()

        if len(env_readings) < 3 or len(cough_events) < 3:
            return []

        # Build hourly cough counts
        hourly_coughs = {}
        for e in cough_events:
            hour_key = e.timestamp.replace(minute=0, second=0, microsecond=0)
            hourly_coughs[hour_key] = hourly_coughs.get(hour_key, 0) + 1

        # Align env readings with cough counts
        factors = {
            'AQI': [], 'PM2.5': [], 'PM10': [],
            'Temperature': [], 'Humidity': []
        }
        cough_counts = []

        for reading in env_readings:
            hour_key = reading.timestamp.replace(
                minute=0, second=0, microsecond=0
            )
            if hour_key in hourly_coughs:
                cough_counts.append(hourly_coughs[hour_key])
                factors['AQI'].append(reading.aqi)
                factors['PM2.5'].append(reading.pm25)
                factors['PM10'].append(reading.pm10)
                factors['Temperature'].append(reading.temperature)
                factors['Humidity'].append(reading.humidity)

        if len(cough_counts) < 3:
            return []

        correlations = []
        cough_arr = np.array(cough_counts)

        for factor_name, values in factors.items():
            if len(values) < 3:
                continue
            factor_arr = np.array(values)
            try:
                corr, pval = stats.pearsonr(factor_arr, cough_arr)
                correlations.append({
                    'factor': factor_name,
                    'correlation_coefficient': round(float(corr), 4),
                    'p_value': round(float(pval), 4),
                    'interpretation': self._interpret_correlation(corr, pval),
                    'data_points': len(cough_counts)
                })
            except Exception:
                pass

        return sorted(correlations,
                      key=lambda x: abs(x['correlation_coefficient']),
                      reverse=True)

    def _interpret_correlation(self, corr: float, pval: float) -> str:
        """Human-readable correlation interpretation."""
        if pval > 0.05:
            return "Not statistically significant"
        strength = abs(corr)
        direction = "positive" if corr > 0 else "negative"
        if strength >= 0.7:
            return f"Strong {direction} correlation"
        elif strength >= 0.4:
            return f"Moderate {direction} correlation"
        else:
            return f"Weak {direction} correlation"
