"""
Contractor Automation Platform - Backend
A comprehensive field service management system for HVAC, Plumbing, and Electrical contractors.
"""

from fastapi import FastAPI, Request, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
import uvicorn
import logging

from app.core.config import settings
from app.core.database import engine, Base, SessionLocal
from app.api.routes import api_router
from app.services.websocket_manager import ConnectionManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting up Contractor Automation Platform...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created/verified")
    yield
    # Shutdown
    logger.info("Shutting down Contractor Automation Platform...")


# Initialize FastAPI app
app = FastAPI(
    title="Contractor Automation Platform",
    description="Complete field service management for HVAC, Plumbing, and Electrical contractors",
    version="1.0.0",
    docs_url="/api/docs" if not settings.PRODUCTION else None,
    redoc_url="/api/redoc" if not settings.PRODUCTION else None,
    openapi_url="/api/openapi.json" if not settings.PRODUCTION else None,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_HOSTS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket manager for real-time updates
manager = ConnectionManager()


@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket endpoint for real-time updates"""
    await manager.connect(websocket, client_id)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.send_personal_message(f"Echo: {data}", client_id)
    except WebSocketDisconnect:
        manager.disconnect(client_id)


# Include API routes
app.include_router(api_router, prefix="/api/v1")

# Static files for uploads
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Contractor Automation Platform</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
            h1 { color: #2563eb; }
            .status { background: #f0fdf4; border-left: 4px solid #22c55e; padding: 15px; }
        </style>
    </head>
    <body>
        <h1>🏗️ Contractor Automation Platform</h1>
        <div class="status">
            <h3>✅ Backend Server is Running</h3>
            <p>API Documentation: <a href="/api/docs">Swagger UI</a></p>
            <p>Version: 1.0.0</p>
        </div>
    </body>
    </html>
    """


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "1.0.0"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=not settings.PRODUCTION,
        workers=4 if settings.PRODUCTION else 1
    )
