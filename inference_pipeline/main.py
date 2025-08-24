import os
from contextlib import asynccontextmanager

import opik
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from api.routes import providers, ai_assistant
from core.config import settings
from core.database import init_db
from core.opik_monitoring import setup_opik_monitoring

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting Healthcare Cost Navigator API")
    await init_db()
    setup_opik_monitoring()
    logger.info("Healthcare Cost Navigator API started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Healthcare Cost Navigator API")

# Create FastAPI app
app = FastAPI(
    title="Healthcare Cost Navigator API",
    description="API for searching hospitals and getting healthcare cost information",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(providers.router, prefix="/api/v1", tags=["providers"])
app.include_router(ai_assistant.router, prefix="/api/v1", tags=["ai-assistant"])

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Healthcare Cost Navigator API",
        "version": "1.0.0",
        "endpoints": {
            "providers": "/api/v1/providers",
            "ai_assistant": "/api/v1/ask"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
