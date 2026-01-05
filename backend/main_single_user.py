"""
Single-User Mode FastAPI Application

This is a simplified entry point for running Omi in single-user mode.
It only includes v2 API endpoints (no Firebase, no Stripe, no multi-tenant features).

Usage:
    python -m uvicorn main_single_user:app --reload --host 0.0.0.0 --port 8000

Environment Variables:
    DATABASE_TYPE: "sqlite" or "postgresql" (default: "sqlite")
    DATABASE_PATH: Path to SQLite file (default: "./omi.db")
"""

import os
from fastapi import FastAPI

# V2 routers (single-user, no auth)
from routers.v2 import conversations as v2_conversations
from routers.v2 import memories as v2_memories
from routers.v2 import chat as v2_chat
from routers.v2 import settings as v2_settings

# V1/v4 routers needed for transcription (optional)
# Disabled for now due to complex dependencies (opuslib requires system Opus library, lc3py not available on Windows)
# try:
#     from routers import transcribe
#     TRANSCRIBE_AVAILABLE = True
# except (ImportError, Exception) as e:
#     print(f"Warning: Transcribe router not available: {e}")
#     TRANSCRIBE_AVAILABLE = False
TRANSCRIBE_AVAILABLE = False

from utils.other.timeout import TimeoutMiddleware

# Initialize database for v2 API (single-user mode)
from database.sql_connection import init_database

app = FastAPI(
    title="Omi API (Single-User Mode)",
    description="Simplified Omi API for single-user self-hosted deployments",
    version="2.0.0"
)

# Initialize database tables for v2 API (single-user mode)
# This creates tables if they don't exist and is safe to call multiple times
init_database()

# Transcription WebSocket endpoint (needed for audio streaming)
if TRANSCRIBE_AVAILABLE:
    app.include_router(transcribe.router)
else:
    print("Warning: Transcription endpoint not available due to missing dependencies")

# V2 API routes (single-user, no auth)
app.include_router(v2_conversations.router)
app.include_router(v2_memories.router)
app.include_router(v2_chat.router)
app.include_router(v2_settings.router)

# Timeout middleware configuration
methods_timeout = {
    "GET": os.environ.get('HTTP_GET_TIMEOUT'),
    "PUT": os.environ.get('HTTP_PUT_TIMEOUT'),
    "PATCH": os.environ.get('HTTP_PATCH_TIMEOUT'),
    "DELETE": os.environ.get('HTTP_DELETE_TIMEOUT'),
}

app.add_middleware(TimeoutMiddleware, methods_timeout=methods_timeout)

# Create required directories
paths = ['_temp', '_samples', '_segments', '_speech_profiles']
for path in paths:
    if not os.path.exists(path):
        os.makedirs(path)


@app.get("/")
async def root():
    """Root endpoint - health check"""
    return {
        "status": "ok",
        "mode": "single-user",
        "message": "Omi backend running in single-user mode"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "mode": "single-user"}
