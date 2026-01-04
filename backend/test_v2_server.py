"""
Minimal test server for V2 API endpoints (no Firebase required)
"""
import os
from fastapi import FastAPI

# Set database to SQLite before importing routers
os.environ.setdefault('DATABASE_TYPE', 'sqlite')
os.environ.setdefault('DATABASE_PATH', './omi_test.db')

# Import V2 routers (single-user, no auth)
from routers.v2 import conversations as v2_conversations
from routers.v2 import memories as v2_memories
from routers.v2 import chat as v2_chat
from routers.v2 import settings as v2_settings

# Initialize database
from database.sql_connection import init_database
init_database()

# Create FastAPI app
app = FastAPI(
    title="Omi V2 API (Single-User)",
    description="Authentication-free REST API for single-user Omi deployment",
    version="2.0.0"
)

# Register V2 routers
app.include_router(v2_conversations.router)
app.include_router(v2_memories.router)
app.include_router(v2_chat.router)
app.include_router(v2_settings.router)


@app.get("/")
def root():
    return {
        "message": "Omi V2 API Test Server",
        "version": "2.0.0",
        "endpoints": {
            "conversations": "/v2/conversations",
            "memories": "/v2/memories",
            "chat": "/v2/chat/sessions",
            "settings": "/v2/settings"
        },
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    print("Starting Omi V2 API Test Server...")
    print(f"Database: {os.environ.get('DATABASE_TYPE')} at {os.environ.get('DATABASE_PATH')}")
    print("API Docs: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)
