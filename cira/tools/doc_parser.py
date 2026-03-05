"""
Document parsing tool — parses and summarizes documents for the agent.
"""

from __future__ import annotations

from pathlib import Path

from langchain_core.tools import tool

from cira.knowledge.ingestor import _load_file
from cira.tools.audit_logger import log_audit_event
from cira.logging import get_logger

logger = get_logger(__name__)


@tool
def parse_document_tool(file_path: str) -> str:
    """
    Parse a document file (PDF, DOCX, TXT, etc.) and return its text content.
    Use this tool when you need to read and analyze a specific document.

    Args:
        file_path: Path to the document file to parse.

    Returns:
        The extracted text content of the document with metadata.
    """
    path = Path(file_path)
    if not path.exists():
        return f"Error: File not found at '{file_path}'"

    logger.info("Parsing document", path=str(path))

    try:
        docs = _load_file(path)
    except Exception as e:
        logger.error("Document parsing failed", path=str(path), error=str(e))
        return f"Error parsing document: {e}"

    if not docs:
        return f"No content could be extracted from '{path.name}'"

    # Combine all pages / sections
    content_parts = []
    for i, doc in enumerate(docs):
        page_info = doc.metadata.get("page", i + 1)
        content_parts.append(f"--- Page/Section {page_info} ---\n{doc.page_content}")

    full_content = "\n\n".join(content_parts)

    # Truncate if excessively long (LLM context window safety)
    max_chars = 50_000
    if len(full_content) > max_chars:
        full_content = full_content[:max_chars] + "\n\n[... content truncated ...]"

    log_audit_event(
        action="document_parsed",
        detail=f"Parsed {path.name}: {len(docs)} pages, {len(full_content)} chars",
        confidence="HIGH",
    )

    return (
        f"## Document: {path.name}\n"
        f"**Type**: {path.suffix} | **Pages/Sections**: {len(docs)} | "
        f"**Characters**: {len(full_content):,}\n\n"
        f"{full_content}"
    )
