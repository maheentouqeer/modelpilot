from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timezone
from contextlib import asynccontextmanager
import os

from app.core.config import settings
from app.database.client import validate_production_environment, db
from app.api.routes.endpoints import router as api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_production_environment()
    yield

app = FastAPI(
    title="ModelPilot API",
    description="Autonomous AI Model Migration & Operations Platform — DevFest Pakistan 2026",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration supporting localhost, 127.0.0.1, configured origins, and Vercel deployments
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"https://.*\.vercel\.app|http://localhost:\d+|http://127\.0\.0\.1:\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_vertex_adc_status() -> tuple[bool, str]:
    """Inspects Application Default Credentials without throwing exceptions."""
    try:
        import google.auth
        credentials, project = google.auth.default()
        if credentials and (project or settings.GOOGLE_CLOUD_PROJECT):
            return True, f"Google Cloud ADC active (Project: {project or settings.GOOGLE_CLOUD_PROJECT})"
        return False, "Google Cloud ADC found but GCP Project ID unconfigured."
    except Exception:
        return False, "Google Cloud ADC not configured locally (Cloud Run will use attached Service Account)."

@app.get("/health")
async def health_check():
    """Health check endpoint confirming service status without leaking secrets."""
    has_vertex, vertex_desc = get_vertex_adc_status()
    has_openrouter = bool(settings.OPENROUTER_API_KEY)
    has_supabase = bool(settings.SUPABASE_URL and (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY))

    return {
        "status": "healthy",
        "service": "modelpilot-backend",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": settings.APP_ENV,
        "demo_mode": settings.DEMO_MODE,
        "adk_configured": True,
        "openrouter_configured": has_openrouter,
        "vertex_configured": has_vertex,
        "vertex_status": vertex_desc,
        "supabase_configured": has_supabase,
        "database_storage": "supabase" if has_supabase else "local_file_persisted"
    }

@app.get("/api/status")
async def api_status():
    """Operational status summary for frontend banner and health indicator."""
    has_vertex, vertex_desc = get_vertex_adc_status()
    has_openrouter = bool(settings.OPENROUTER_API_KEY)
    has_supabase = bool(settings.SUPABASE_URL and (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_ANON_KEY))

    return {
        "backend": "online",
        "live_mode_available": has_openrouter,
        "gemini_vertex_available": has_vertex,
        "gemini_vertex_status": vertex_desc,
        "openrouter_configured": has_openrouter,
        "openrouter_status": "OpenRouter live API connected" if has_openrouter else "OpenRouter API key not configured",
        "database": "supabase_ready" if has_supabase else "local_inmemory_active",
        "database_storage": "supabase" if has_supabase else "local_file_persisted",
        "database_status": "Supabase PostgreSQL connected" if has_supabase else "Local persistent file-backed database (development/demo mode)"
    }

# Mount modular API routes under /api
app.include_router(api_router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.API_HOST, port=settings.API_PORT, reload=True)
