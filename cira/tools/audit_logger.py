"""
Immutable audit trail module.

Every agent action is logged with full provenance:
  - Timestamp
  - Action type
  - Input summary
  - Reasoning chain
  - Regulatory reference
  - Confidence score
  - Output summary

Logs are stored as append-only JSONL files.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from cira.config import settings
from cira.logging import get_logger

logger = get_logger(__name__)


def _get_audit_file() -> Path:
    """Get the current audit trail file path (one file per day)."""
    settings.audit_trail_dir.mkdir(parents=True, exist_ok=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return settings.audit_trail_dir / f"audit_{today}.jsonl"


def log_audit_event(
    action: str,
    detail: str,
    confidence: str = "MEDIUM",
    input_summary: Optional[str] = None,
    regulatory_ref: Optional[str] = None,
    metadata: Optional[dict] = None,
) -> None:
    """
    Log an immutable audit event.

    Args:
        action: The type of action performed (e.g. gap_analysis, vendor_risk).
        detail: Description of what was done and the outcome.
        confidence: Confidence level — HIGH / MEDIUM / LOW.
        input_summary: Summary of the input that triggered this action.
        regulatory_ref: Specific regulatory clause or framework reference.
        metadata: Additional key-value metadata.
    """
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "detail": detail,
        "confidence": confidence,
        "input_summary": input_summary,
        "regulatory_ref": regulatory_ref,
        "metadata": metadata or {},
    }

    audit_file = _get_audit_file()
    try:
        with open(audit_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
        logger.debug("Audit event logged", action=action, confidence=confidence)
    except Exception as e:
        logger.error("Failed to write audit event", error=str(e))


def get_audit_trail(
    date: Optional[str] = None,
    action_filter: Optional[str] = None,
    limit: int = 100,
) -> list[dict]:
    """
    Retrieve audit trail events.

    Args:
        date: Date in YYYY-MM-DD format. Defaults to today.
        action_filter: Optional filter by action type.
        limit: Maximum number of events to return.

    Returns:
        List of audit event dictionaries.
    """
    if date is None:
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    audit_file = settings.audit_trail_dir / f"audit_{date}.jsonl"
    if not audit_file.exists():
        return []

    events = []
    with open(audit_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
                if action_filter and event.get("action") != action_filter:
                    continue
                events.append(event)
                if len(events) >= limit:
                    break
            except json.JSONDecodeError:
                continue

    return events


def export_audit_trail(
    date: Optional[str] = None,
    output_path: Optional[Path] = None,
) -> Path:
    """
    Export audit trail for a given date as a JSON file.

    Args:
        date: Date in YYYY-MM-DD format. Defaults to today.
        output_path: Output file path. Defaults to audit_trail/export_<date>.json.

    Returns:
        Path to the exported file.
    """
    events = get_audit_trail(date=date, limit=10_000)

    if date is None:
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    if output_path is None:
        output_path = settings.audit_trail_dir / f"export_{date}.json"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            {"date": date, "total_events": len(events), "events": events},
            f,
            indent=2,
            ensure_ascii=False,
        )

    logger.info("Audit trail exported", date=date, events=len(events), path=str(output_path))
    return output_path
