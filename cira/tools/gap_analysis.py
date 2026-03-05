"""
Compliance gap analysis tool.

Searches the regulatory knowledge base for relevant framework requirements,
then formats findings for the LLM reasoning engine.
"""

from __future__ import annotations

from langchain_core.tools import tool

from cira.knowledge.vector_store import similarity_search
from cira.tools.audit_logger import log_audit_event
from cira.logging import get_logger

logger = get_logger(__name__)


@tool
def gap_analysis_tool(
    query: str,
    framework: str = "ISO_27001",
    scope: str = "general",
) -> str:
    """
    Search the regulatory knowledge base for compliance framework requirements
    relevant to the given query, then return the retrieved context with
    source citations. Use this tool when you need to identify compliance gaps
    against a specific regulatory framework.

    Args:
        query: The compliance question or policy description to analyze.
        framework: The target compliance framework (e.g. ISO_27001, NESA_IA).
        scope: The compliance domain scope (e.g. information_security, data_privacy).

    Returns:
        A formatted string containing relevant regulatory excerpts with citations.
    """
    logger.info(
        "Running gap analysis search",
        framework=framework,
        scope=scope,
        query=query[:100],
    )

    # Search the knowledge base
    search_query = f"{framework} {scope}: {query}"
    results = similarity_search(search_query, k=8)

    if not results:
        log_audit_event(
            action="gap_analysis",
            detail=f"No relevant documents found for framework={framework}, scope={scope}",
            confidence="LOW",
        )
        return (
            f"No relevant regulatory documents found in the knowledge base for "
            f"framework '{framework}' and scope '{scope}'. Consider ingesting "
            f"the relevant framework documents first."
        )

    # Format results with citations
    formatted_results = []
    for i, doc in enumerate(results, 1):
        source = doc.metadata.get("source_file", "Unknown source")
        page = doc.metadata.get("page", "N/A")
        formatted_results.append(
            f"[Source {i}] {source} (Page {page}):\n{doc.page_content}\n"
        )

    output = (
        f"## Regulatory Knowledge Base Results\n"
        f"**Framework**: {framework} | **Scope**: {scope}\n"
        f"**Retrieved {len(results)} relevant passages:**\n\n"
        + "\n---\n".join(formatted_results)
    )

    log_audit_event(
        action="gap_analysis",
        detail=f"Retrieved {len(results)} passages for {framework}/{scope}",
        confidence="HIGH",
    )

    return output
