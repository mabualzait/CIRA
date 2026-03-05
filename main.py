"""
CIRA — FastAPI Application Entry Point.

Run with:
    python main.py
    uvicorn main:app --reload
"""

from __future__ import annotations

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from cira import __version__
from cira.api.routes import router
from cira.config import settings
from cira.logging import setup_logging

# Initialize logging
setup_logging()

# Create FastAPI application
app = FastAPI(
    title="CIRA — Compliance Intelligence & Risk Agent",
    description=(
        "AI-powered compliance monitoring, regulatory intelligence, "
        "and GRC workflow automation."
    ),
    version=__version__,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware — configure as needed for your deployment
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(router)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
