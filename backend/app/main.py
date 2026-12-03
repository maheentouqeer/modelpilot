from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timezone
import os

from app.core.config import settings
from app.api.routes.endpoints import router as api_router

app = FastAPI(
    title="ModelPilot API",
    description="Autonomous AI Model Migration & Operations Platform — DevFest Pakistan 2026",
    version="1.0.0"
)

# CORS setup for Vite frontend & deployed Vercel apps
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Permissive for easy local dev & cloud deployment verification
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    """Health check endpoint confirming service status without leaking secrets."""
    return {
        "status": "healthy",
        "service": "modelpilot-backend",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "environment": settings.APP_ENV,
        "demo_mode": settings.DEMO_MODE,
        "adk_configured": True,
        "openrouter_configured": bool(settings.OPENROUTER_API_KEY),
        "vertex_configured": bool(settings.GOOGLE_GENAI_USE_VERTEXAI or os.environ.get("GOOGLE_CLOUD_PROJECT"))
    }

@app.get("/api/status")
async def api_status():
    """Operational status summary for the frontend banner and health indicator."""
    return {
        "backend": "online",
        "live_mode_available": bool(settings.OPENROUTER_API_KEY),
        "gemini_vertex_available": bool(settings.GOOGLE_GENAI_USE_VERTEXAI or os.environ.get("GOOGLE_CLOUD_PROJECT")),
        "database": "supabase_ready" if settings.SUPABASE_URL else "local_inmemory_active"
    }

# Mount modular API routes under /api
app.include_router(api_router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.API_HOST, port=settings.API_PORT, reload=True)
