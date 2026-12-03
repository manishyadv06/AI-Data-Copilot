import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.database.connection import init_db
from backend.routes.api import router as api_router
from backend.routes.auth import router as auth_router
from backend.logging_config import setup_logging
from backend.database.migrations import run_migrations
from backend.middleware.metrics_middleware import MetricsMiddleware
from backend.version import APP_NAME
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response

logger = logging.getLogger("backend.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup, cleanup on shutdown."""
    setup_logging()
    init_db()
    logger.info("Database tables created successfully.")
    run_migrations()
    logger.info("Database migrations applied.")
    yield


app = FastAPI(
    title="AI Data Pilot",
    description="AI-Powered Data Engineering Copilot",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS and Metrics Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(MetricsMiddleware)

# Mount API routes
app.include_router(api_router, prefix="/api")
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])

@app.get("/metrics")
def get_metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


# Mount Static frontend
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

@app.get("/")
def read_root():
    index_path = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": f"{APP_NAME} Backend is Running. Frontend not found."}
