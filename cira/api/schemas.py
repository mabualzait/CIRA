"""
Pydantic request / response schemas for the CIRA REST API.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ── Request Schemas ───────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    """Request schema for the /analyze endpoint."""

    task: str = Field(
        ...,
        description="The analysis task to perform",
        examples=["regulatory_gap_analysis", "vendor_risk_score", "query"],
    )
    document_path: Optional[str] = Field(
        None,
        description="Path to the document to analyze",
    )
    framework: Optional[str] = Field(
        "ISO_27001",
        description="Target compliance framework",
    )
    scope: Optional[str] = Field(
        "general",
        description="Compliance domain scope",
    )
    query: Optional[str] = Field(
        None,
        description="Natural-language query (for task=query)",
    )
    vendor_name: Optional[str] = Field(
        None,
        description="Vendor name (for vendor risk tasks)",
    )
    risk_domains: Optional[list[str]] = Field(
        None,
        description="Risk domains to evaluate",
    )
    output_format: str = Field(
        "json",
        description="Output format: json, text, or docx",
    )


class IngestRequest(BaseModel):
    """Request schema for the /ingest endpoint."""

    directory: Optional[str] = Field(
        None,
        description="Directory to ingest. Defaults to configured knowledge base dir.",
    )
    collection_name: str = Field(
        "regulatory_docs",
        description="Vector store collection name",
    )
    chunk_size: int = Field(1000, ge=100, le=5000)
    chunk_overlap: int = Field(200, ge=0, le=1000)


# ── Response Schemas ──────────────────────────────────────────

class AnalyzeResponse(BaseModel):
    """Response schema for analysis results."""

    task: str
    status: str = "completed"
    findings: str
    report_path: Optional[str] = None
    audit_trail_count: int = 0
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class IngestResponse(BaseModel):
    """Response schema for ingestion results."""

    status: str = "completed"
    chunks_ingested: int
    collection_name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class HealthResponse(BaseModel):
    """Response schema for the health check endpoint."""

    status: str = "healthy"
    version: str
    llm_provider: str
    vector_store: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AuditTrailResponse(BaseModel):
    """Response schema for audit trail queries."""

    date: str
    events: list[dict[str, Any]]
    total: int


class RegulatoryUpdatesResponse(BaseModel):
    """Response schema for live central bank regulatory announcements."""

    updated_at: Optional[str] = None
    feeds_active: int = 0
    feeds_total: int = 0
    announcements: list[dict[str, Any]]
    total: int


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
