"""
Real-time alerting tool — sends compliance alerts via configured channels.

Supports: console logging, webhook (HTTP POST), and extensible for email/Slack.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

import httpx
from langchain_core.tools import tool

from cira.tools.audit_logger import log_audit_event
from cira.logging import get_logger

logger = get_logger(__name__)


@tool
def send_alert_tool(
    title: str,
    severity: str,
    description: str,
    framework: str = "",
    webhook_url: str = "",
) -> str:
    """
    Send a compliance alert. Use this tool when a critical or high-severity
    compliance issue is identified that requires immediate attention.

    Args:
        title: Short title of the alert.
        severity: Alert severity — CRITICAL / HIGH / MEDIUM / LOW.
        description: Detailed description of the compliance concern.
        framework: Related compliance framework (e.g. ISO_27001).
        webhook_url: Optional webhook URL to POST the alert to.

    Returns:
        Confirmation message with alert details.
    """
    alert = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "title": title,
        "severity": severity.upper(),
        "description": description,
        "framework": framework,
    }

    logger.warning(
        "COMPLIANCE ALERT",
        title=title,
        severity=severity,
        framework=framework,
    )

    # Send to webhook if configured
    if webhook_url:
        try:
            response = httpx.post(
                webhook_url,
                json=alert,
                timeout=10.0,
            )
            alert["webhook_status"] = response.status_code
            logger.info("Alert sent to webhook", status=response.status_code)
        except Exception as e:
            alert["webhook_error"] = str(e)
            logger.error("Webhook delivery failed", error=str(e))

    # Log to audit trail
    log_audit_event(
        action="alert_sent",
        detail=f"[{severity.upper()}] {title}: {description[:200]}",
        confidence="HIGH",
        metadata=alert,
    )

    return (
        f"✅ Alert dispatched:\n"
        f"  Severity: {severity.upper()}\n"
        f"  Title: {title}\n"
        f"  Framework: {framework or 'N/A'}\n"
        f"  Timestamp: {alert['timestamp']}"
    )
