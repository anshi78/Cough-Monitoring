# backend/main.py
# Updated to include all routes

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.config import settings
from backend.database import create_tables
from backend.api.routes import predict, history, environment, dashboard

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered cough monitoring system",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers
app.include_router(predict.router,     prefix="/api/v1")
app.include_router(history.router,     prefix="/api/v1")
app.include_router(environment.router, prefix="/api/v1")
app.include_router(dashboard.router,   prefix="/api/v1")


@app.on_event("startup")
async def startup():
    create_tables()
    _seed_default_user()
    print(f"✅ {settings.app_name} started")
    print(f"📖 Docs: http://localhost:8000/docs")


def _seed_default_user():
    """Ensure a default user exists (user_id=1) for session creation."""
    from backend.database import SessionLocal, User
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.id == 1).first():
            db.add(User(id=1, name="Default User", email="user@coughwatch.local"))
            db.commit()
            print("✅ Default user created")
    except Exception:
        db.rollback()
    finally:
        db.close()


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "status": "running"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}