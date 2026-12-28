"""
FastAPI route definitions for the CIRA REST API.

Endpoints:
  GET  /health              — Health check
  POST /api/v1/analyze      — Submit a compliance analysis task
  POST /api/v1/ingest       — Ingest documents into the knowledge base
  GET  /api/v1/audit-trail  — Retrieve audit trail events
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Security
from fastapi.security import APIKeyHeader

from cira import __version__
from cira.agent import CIRAAgent
from cira.api.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    AuditTrailResponse,
    ErrorResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    RegulatoryUpdatesResponse,
)
from cira.config import settings
from cira.knowledge.ingestor import ingest_directory
from cira.knowledge.regulatory_feeds import (
    fetch_all_feeds,
    load_stored_announcements,
    merge_and_save_announcements,
)
from cira.tools.audit_logger import get_audit_trail
from cira.logging import get_logger

logger = get_logger(__name__)

# ── Auth ──────────────────────────────────────────────────────
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: Optional[str] = Security(api_key_header)) -> str:
    """Validate the API key from the request header."""
    if not api_key or api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return api_key


# ── Router ────────────────────────────────────────────────────
router = APIRouter()

# Lazy-initialized agent (avoids startup cost on import)
_agent: Optional[CIRAAgent] = None


def _get_agent() -> CIRAAgent:
    """Get or create the singleton CIRAAgent instance."""
    global _agent
    if _agent is None:
        _agent = CIRAAgent()
    return _agent


# ── Health Check ──────────────────────────────────────────────
@router.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check() -> HealthResponse:
    """Return the current health status of the CIRA service."""
    return HealthResponse(
        version=__version__,
        llm_provider=settings.llm_provider.value,
        vector_store=settings.vector_store.value,
    )


# ── Analysis ──────────────────────────────────────────────────
@router.post(
    "/api/v1/analyze",
    response_model=AnalyzeResponse,
    responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}},
    tags=["Analysis"],
)
async def analyze(
    request: AnalyzeRequest,
    _: str = Depends(verify_api_key),
) -> AnalyzeResponse:
    """
    Submit a compliance analysis task.

    Supported tasks:
      - `regulatory_gap_analysis` — Compare a document against a framework
      - `vendor_risk_score` — Assess third-party vendor risk
      - `query` — General compliance question
    """
    agent = _get_agent()

    # Map request to agent input
    task = request.task
    input_dict: dict = {}

    if task in ("regulatory_gap_analysis", "gap_analysis"):
        task = "gap_analysis"
        input_dict = {
            "document": request.document_path or "",
            "framework": request.framework or "ISO_27001",
            "scope": request.scope or "general",
        }
    elif task == "vendor_risk_score":
        input_dict = {
            "vendor_name": request.vendor_name or "",
            "contract_path": request.document_path or "",
            "risk_domains": request.risk_domains or ["operational", "cyber"],
        }
    elif task == "query":
        input_dict = {"question": request.query or ""}
    else:
        input_dict = {
            "query": request.query or "",
            "document_path": request.document_path or "",
            "framework": request.framework or "",
        }

    try:
        result = agent.run(task=task, input=input_dict)
    except Exception as e:
        logger.error("Analysis failed", task=task, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

    return AnalyzeResponse(
        task=task,
        findings=result.findings,
    )


# ── Ingestion ─────────────────────────────────────────────────
@router.post(
    "/api/v1/ingest",
    response_model=IngestResponse,
    responses={401: {"model": ErrorResponse}},
    tags=["Knowledge Base"],
)
async def ingest(
    request: IngestRequest,
    _: str = Depends(verify_api_key),
) -> IngestResponse:
    """Ingest documents from a directory into the vector store."""
    directory = Path(request.directory) if request.directory else None

    try:
        chunks = ingest_directory(
            directory=directory,
            chunk_size=request.chunk_size,
            chunk_overlap=request.chunk_overlap,
            collection_name=request.collection_name,
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Ingestion failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

    return IngestResponse(
        chunks_ingested=chunks,
        collection_name=request.collection_name,
    )


# ── Audit Trail ───────────────────────────────────────────────
@router.get(
    "/api/v1/audit-trail",
    response_model=AuditTrailResponse,
    responses={401: {"model": ErrorResponse}},
    tags=["Audit"],
)
async def audit_trail(
    date: Optional[str] = None,
    action: Optional[str] = None,
    limit: int = 100,
    _: str = Depends(verify_api_key),
) -> AuditTrailResponse:
    """Retrieve audit trail events for a given date."""
    events = get_audit_trail(date=date, action_filter=action, limit=limit)
    from datetime import datetime, timezone

    return AuditTrailResponse(
        date=date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        events=events,
        total=len(events),
    )


# ── Central Bank Regulatory Feed ──────────────────────────────
@router.get(
    "/api/v1/regulations/latest",
    response_model=RegulatoryUpdatesResponse,
    responses={401: {"model": ErrorResponse}},
    tags=["Regulatory Intelligence"],
)
async def latest_regulations(
    authority: Optional[str] = None,
    region: Optional[str] = None,
    domain: Optional[str] = None,
    limit: int = 25,
    refresh: bool = False,
    _: str = Depends(verify_api_key),
) -> RegulatoryUpdatesResponse:
    """Retrieve the latest central bank and financial regulator announcements."""
    feed_dir = Path("./data/regulatory_feed")
    if refresh:
        fresh_items, feed_status = fetch_all_feeds()
        payload = merge_and_save_announcements(
            fresh_items, feed_status, feed_dir=feed_dir
        )
    else:
        payload = load_stored_announcements(feed_dir=feed_dir)

    items = payload.get("announcements", [])
    if authority:
        auth_q = authority.lower()
        items = [
            a
            for a in items
            if auth_q in a.get("short_name", "").lower()
            or auth_q in a.get("authority", "").lower()
            or auth_q in a.get("jurisdiction", "").lower()
        ]
    if region:
        reg_q = region.lower()
        items = [a for a in items if a.get("region", "").lower() == reg_q]
    if domain:
        dom_q = domain.lower()
        items = [
            a
            for a in items
            if any(dom_q in d.lower() for d in a.get("domains", []))
        ]

    selected = items[: max(1, min(limit, 100))]
    return RegulatoryUpdatesResponse(
        updated_at=payload.get("updated_at"),
        feeds_active=payload.get("feeds_active", 0),
        feeds_total=payload.get("feeds_total", 0),
        announcements=selected,
        total=len(selected),
    )
