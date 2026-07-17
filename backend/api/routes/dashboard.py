# backend/api/routes/dashboard.py
# Dashboard summary endpoints

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession
from datetime import datetime, timedelta

from backend.database import get_db, CoughEvent, Session, EnvReading
from backend.services.environment_service import EnvironmentService, get_aqi_category
from backend.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])
env_service = EnvironmentService()
analytics = AnalyticsService()


@router.get("/summary")
async def get_dashboard_summary(lat: float = None, lon: float = None, db: DBSession = Depends(get_db)):
    """
    Main dashboard endpoint.
    Returns everything the frontend dashboard needs in one call.
    """
    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = now - timedelta(days=7)

    # Today's cough count
    today_coughs = db.query(CoughEvent).join(Session).filter(
        CoughEvent.timestamp >= today_start
    ).count()

    # This week's cough count
    week_coughs = db.query(CoughEvent).join(Session).filter(
        CoughEvent.timestamp >= week_start
    ).count()

    # Recent events (last 5)
    recent_events = db.query(CoughEvent).order_by(
        CoughEvent.timestamp.desc()
    ).limit(5).all()

    # Weekly stats
    stats = analytics.get_cough_stats(db, user_id=1, days=7)

    # Today's hourly distribution
    hourly = analytics.get_hourly_distribution(
        db, today_start.date().isoformat()
    )

    # Current environment
    try:
        env = await env_service.get_current_conditions(lat, lon)
    except Exception:
        env = {'aqi': 0, 'aqi_category': 'Unknown',
               'temperature': 0, 'humidity': 0}

    # Generate alerts
    alerts = _generate_alerts(
        today_coughs, stats, env.get('aqi', 0)
    )

    return {
        'timestamp': now.isoformat(),
        'today': {
            'cough_count': today_coughs,
            'date': today_start.date().isoformat()
        },
        'weekly': {
            'cough_count': week_coughs,
            'avg_per_day': round(week_coughs / 7, 1),
            'trend': stats['trend']
        },
        'recent_events': [
            {
                'id': e.id,
                'timestamp': e.timestamp.isoformat(),
                'severity': e.severity,
                'confidence': e.audio_prob
            }
            for e in recent_events
        ],
        'hourly_today': hourly,
        'stats': stats,
        'environment': env,
        'alerts': alerts,
        'system_status': {
            'audio_model': 'loaded',
            'database': 'connected',
            'env_api': 'connected' if env.get('aqi', 0) > 0 else 'demo'
        }
    }


@router.get("/alerts")
async def get_alerts(db: DBSession = Depends(get_db)):
    """Get current active health alerts."""
    stats = analytics.get_cough_stats(db, user_id=1, days=1)
    try:
        env = await env_service.get_current_conditions()
    except Exception:
        env = {'aqi': 0}

    alerts = _generate_alerts(
        stats['total_coughs'], stats, env.get('aqi', 0)
    )
    return {'alerts': alerts, 'count': len(alerts)}


def _generate_alerts(today_coughs, stats, aqi):
    """Generate health alerts based on cough patterns and AQI."""
    alerts = []

    # High cough frequency alert
    if today_coughs > 20:
        alerts.append({
            'type': 'warning',
            'title': 'High Cough Frequency',
            'message': f'{today_coughs} coughs detected today. Consider consulting a doctor.',
            'severity': 'high'
        })
    elif today_coughs > 10:
        alerts.append({
            'type': 'info',
            'title': 'Elevated Cough Activity',
            'message': f'{today_coughs} coughs today — above your typical range.',
            'severity': 'medium'
        })

    # Increasing trend alert
    if stats.get('trend') == 'increasing':
        alerts.append({
            'type': 'warning',
            'title': 'Increasing Cough Trend',
            'message': 'Your cough frequency has been increasing over the past week.',
            'severity': 'medium'
        })

    # High AQI alert
    if aqi > 150:
        alerts.append({
            'type': 'danger',
            'title': 'Poor Air Quality',
            'message': f'AQI is {aqi} ({get_aqi_category(aqi)}). '
                       f'Limit outdoor activity.',
            'severity': 'high'
        })
    elif aqi > 100:
        alerts.append({
            'type': 'warning',
            'title': 'Moderate Air Quality',
            'message': f'AQI is {aqi}. Sensitive individuals should take precautions.',
            'severity': 'low'
        })

    return alerts