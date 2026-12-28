"""CIRA agent tools — compliance-aware LangGraph tools."""

from cira.tools.gap_analysis import gap_analysis_tool
from cira.tools.risk_scorer import vendor_risk_tool
from cira.tools.doc_parser import parse_document_tool
from cira.tools.audit_logger import log_audit_event
from cira.tools.alert_engine import send_alert_tool
from cira.tools.report_gen import generate_report_tool
from cira.tools.regulatory_monitor import get_latest_regulations_tool

ALL_TOOLS = [
    gap_analysis_tool,
    vendor_risk_tool,
    parse_document_tool,
    send_alert_tool,
    generate_report_tool,
    get_latest_regulations_tool,
]

__all__ = [
    "ALL_TOOLS",
    "gap_analysis_tool",
    "vendor_risk_tool",
    "parse_document_tool",
    "log_audit_event",
    "send_alert_tool",
    "generate_report_tool",
    "get_latest_regulations_tool",
]
