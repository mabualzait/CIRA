"""
Third-party vendor risk scoring tool.

Queries the knowledge base for vendor-related compliance information
and structures the output for risk assessment.
"""

from __future__ import annotations

from langchain_core.tools import tool

from cira.knowledge.vector_store import similarity_search
from cira.tools.audit_logger import log_audit_event
from cira.logging import get_logger

logger = get_logger(__name__)

# Default risk domains and their weights
DEFAULT_RISK_WEIGHTS = {
    "data_privacy": 0.25,
    "financial_stability": 0.15,
    "operational": 0.20,
    "cyber": 0.25,
    "contractual": 0.15,
}


@tool
def vendor_risk_tool(
    vendor_name: str,
    risk_domains: str = "data_privacy,operational,cyber",
    context: str = "",
) -> str:
    """
    Retrieve relevant compliance and risk information for a third-party vendor
    assessment. Use this tool when you need to evaluate a vendor's risk
    across multiple domains.

    Args:
        vendor_name: Name of the vendor being assessed.
        risk_domains: Comma-separated list of risk domains to evaluate
                      (e.g. data_privacy, financial_stability, operational, cyber).
        context: Additional context about the vendor — contract details,
                 service description, etc.

    Returns:
        Formatted risk assessment context with regulatory references.
    """
    logger.info(
        "Running vendor risk assessment",
        vendor=vendor_name,
        domains=risk_domains,
    )

    domains = [d.strip() for d in risk_domains.split(",")]
    domain_results = {}

    for domain in domains:
        query = (
            f"Third-party risk management {domain} requirements "
            f"vendor assessment compliance obligations"
        )
        if context:
            query += f" — Context: {context[:200]}"

        results = similarity_search(query, k=4)
        domain_results[domain] = results

    # Format output
    sections = []
    total_sources = 0
    for domain, results in domain_results.items():
        total_sources += len(results)
        weight = DEFAULT_RISK_WEIGHTS.get(domain, 0.10)
        section = f"### {domain.replace('_', ' ').title()} (Weight: {weight:.0%})\n"

        if results:
            for i, doc in enumerate(results, 1):
                source = doc.metadata.get("source_file", "Unknown")
                section += f"  [{domain.upper()}-{i}] {source}: {doc.page_content[:300]}...\n\n"
        else:
            section += "  No relevant documents found for this domain.\n"

        sections.append(section)

    output = (
        f"## Vendor Risk Assessment Context\n"
        f"**Vendor**: {vendor_name}\n"
        f"**Domains**: {', '.join(domains)}\n"
        f"**Total Sources Retrieved**: {total_sources}\n\n"
        + "\n".join(sections)
        + "\n\n_Use these regulatory references to score each domain 0–100 "
        "and assign an overall risk rating._"
    )

    log_audit_event(
        action="vendor_risk_assessment",
        detail=f"Assessed {vendor_name} across {len(domains)} domains, "
               f"retrieved {total_sources} sources",
        confidence="MEDIUM",
    )

    return output
