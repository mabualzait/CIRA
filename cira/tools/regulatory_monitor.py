"""
Regulatory Monitor Tool — gives the CIRA agent live access to central bank
and financial regulator announcements synced in `data/regulatory_feed/`.
"""

from __future__ import annotations

from pathlib import Path

from langchain_core.tools import tool

from cira.knowledge.regulatory_feeds import (
    fetch_all_feeds,
    load_stored_announcements,
    merge_and_save_announcements,
)
from cira.logging import get_logger
from cira.tools.audit_logger import log_audit_event

logger = get_logger(__name__)

DEFAULT_FEED_DIR = Path("./data/regulatory_feed")


@tool
def get_latest_regulations_tool(
    authority: str = "",
    region: str = "",
    domain: str = "",
    keyword: str = "",
    limit: int = 10,
    refresh: bool = False,
) -> str:
    """
    Retrieve the latest central bank and financial regulatory announcements
    tracked by CIRA (CBUAE, SAMA, DFSA, ADGM FSRA, CBB, QCB, CBK, CBO,
    BIS, Federal Reserve, ECB Banking Supervision, Bank of England PRA).

    Args:
        authority: Filter by regulator short name or full name (e.g., "CBUAE", "SAMA", "DFSA", "BIS", "ECB").
        region: Filter by region ("GCC" or "Global").
        domain: Filter by compliance domain (e.g., "AML/CFT", "Cyber", "Digital Assets", "Prudential").
        keyword: Free-text keyword filter across announcement titles and summaries.
        limit: Maximum number of announcements to return (default: 10).
        refresh: If True, fetch live RSS feeds before returning results.

    Returns:
        Formatted list of recent regulatory announcements with dates, authorities, domains, and official links.
    """
    logger.info(
        "Querying latest central bank regulations",
        authority=authority,
        region=region,
        domain=domain,
        keyword=keyword,
        refresh=refresh,
    )

    if refresh:
        fresh_items, feed_status = fetch_all_feeds()
        payload = merge_and_save_announcements(
            fresh_items, feed_status, feed_dir=DEFAULT_FEED_DIR
        )
    else:
        payload = load_stored_announcements(feed_dir=DEFAULT_FEED_DIR)
        if not payload.get("announcements"):
            fresh_items, feed_status = fetch_all_feeds()
            payload = merge_and_save_announcements(
                fresh_items, feed_status, feed_dir=DEFAULT_FEED_DIR
            )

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

    if keyword:
        kw_q = keyword.lower()
        items = [
            a
            for a in items
            if kw_q in a.get("title", "").lower()
            or kw_q in a.get("summary", "").lower()
        ]

    selected = items[: max(1, min(limit, 50))]

    log_audit_event(
        action="regulatory_monitor_query",
        detail=(
            f"Returned {len(selected)} regulatory announcements "
            f"(authority={authority or 'ALL'}, region={region or 'ALL'}, "
            f"domain={domain or 'ALL'}, keyword={keyword or 'NONE'})"
        ),
        confidence="HIGH" if selected else "LOW",
    )

    if not selected:
        return (
            "No matching central bank regulatory announcements were found for "
            f"authority='{authority}', region='{region}', domain='{domain}', keyword='{keyword}'."
        )

    updated_at = payload.get("updated_at", "Unknown")
    lines = [
        f"Latest Central Bank & Regulatory Announcements (Last synced: {updated_at})",
        "=" * 72,
    ]
    for idx, item in enumerate(selected, start=1):
        domains_str = ", ".join(item.get("domains", ["General Regulatory"]))
        lines.append(
            f"[{idx}] [{item.get('published_date', '—')}] "
            f"{item.get('short_name')} ({item.get('jurisdiction')}) — {item.get('title')}\n"
            f"    Domains: {domains_str}\n"
            f"    Link: {item.get('link', '')}"
        )
        summary = item.get("summary", "").strip()
        if summary:
            lines.append(f"    Summary: {summary}")

    return "\n\n".join(lines)
