"""
Central Bank & Financial Regulatory Feed Monitor.

Connects to live RSS/Atom regulatory announcement feeds across GCC/MENA
and major global central banks, normalizes and classifies announcements,
persists them to `data/regulatory_feed/`, and renders markdown summaries
for `README.md` and `LATEST_REGULATIONS.md`.

Intentionally uses Python standard library only so scheduled GitHub Actions
can sync regulatory updates rapidly without installing heavy ML dependencies.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import ssl
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Optional

# ── Feed Registry ─────────────────────────────────────────────

USER_AGENT = (
    "Mozilla/5.0 (compatible; CIRA-Regulatory-Monitor/1.0; "
    "+https://github.com/mabualzait/CIRA)"
)

README_START_MARKER = "<!-- REGULATORY_UPDATES:START -->"
README_END_MARKER = "<!-- REGULATORY_UPDATES:END -->"


@dataclass(frozen=True)
class RegulatoryFeedSource:
    """Configuration for a central bank or financial regulatory feed."""

    id: str
    authority: str
    short_name: str
    jurisdiction: str
    region: str  # "GCC" or "Global"
    feed_type: str  # "official_rss" or "news_rss"
    url: str
    official_portal: str
    category: str


CENTRAL_BANK_FEEDS: list[RegulatoryFeedSource] = [
    # ── GCC & MENA Central Banks and Financial Regulators ─────
    RegulatoryFeedSource(
        id="dfsa_uae",
        authority="Dubai Financial Services Authority",
        short_name="DFSA",
        jurisdiction="UAE (DIFC)",
        region="GCC",
        feed_type="official_rss",
        url="https://www.dfsa.ae/rss",
        official_portal="https://www.dfsa.ae/news",
        category="Financial Regulation & Enforcement",
    ),
    RegulatoryFeedSource(
        id="cbuae",
        authority="Central Bank of the UAE",
        short_name="CBUAE",
        jurisdiction="UAE",
        region="GCC",
        feed_type="news_rss",
        url=(
            "https://news.google.com/rss/search?"
            "q=site:centralbank.ae+OR+%22Central+Bank+of+the+UAE%22"
            "&hl=en-US&gl=AE&ceid=AE:en"
        ),
        official_portal="https://www.centralbank.ae/en/news-and-publications/news-and-insights/",
        category="Central Bank & Banking Supervision",
    ),
    RegulatoryFeedSource(
        id="sama_ksa",
        authority="Saudi Central Bank",
        short_name="SAMA",
        jurisdiction="Saudi Arabia",
        region="GCC",
        feed_type="news_rss",
        url=(
            "https://news.google.com/rss/search?"
            "q=site:sama.gov.sa+OR+%22Saudi+Central+Bank%22"
            "&hl=en-US&gl=SA&ceid=SA:en"
        ),
        official_portal="https://www.sama.gov.sa/en-US/News/Pages/allnews.aspx",
        category="Central Bank & Banking Supervision",
    ),
    RegulatoryFeedSource(
        id="adgm_fsra",
        authority="ADGM Financial Services Regulatory Authority",
        short_name="ADGM FSRA",
        jurisdiction="UAE (ADGM)",
        region="GCC",
        feed_type="news_rss",
        url=(
            "https://news.google.com/rss/search?"
            "q=site:adgm.com+FSRA+OR+regulatory"
            "&hl=en-US&gl=AE&ceid=AE:en"
        ),
        official_portal="https://www.adgm.com/media/announcements",
        category="Financial Regulation & FinTech",
    ),
    RegulatoryFeedSource(
        id="cbb_bahrain",
        authority="Central Bank of Bahrain",
        short_name="CBB",
        jurisdiction="Bahrain",
        region="GCC",
        feed_type="news_rss",
        url=(
            "https://news.google.com/rss/search?"
            "q=site:cbb.gov.bh+OR+%22Central+Bank+of+Bahrain%22"
            "&hl=en-US&gl=BH&ceid=BH:en"
        ),
        official_portal="https://www.cbb.gov.bh/media-center/",
        category="Central Bank & Banking Supervision",
    ),
    RegulatoryFeedSource(
        id="qcb_qatar",
        authority="Qatar Central Bank",
        short_name="QCB",
        jurisdiction="Qatar",
        region="GCC",
        feed_type="news_rss",
        url=(
            "https://news.google.com/rss/search?"
            "q=site:qcb.gov.qa+OR+%22Qatar+Central+Bank%22"
            "&hl=en-US&gl=QA&ceid=QA:en"
        ),
        official_portal="https://www.qcb.gov.qa/",
        category="Central Bank & Banking Supervision",
    ),
    RegulatoryFeedSource(
        id="cbk_kuwait",
        authority="Central Bank of Kuwait",
        short_name="CBK",
        jurisdiction="Kuwait",
        region="GCC",
        feed_type="news_rss",
        url=(
            "https://news.google.com/rss/search?"
            "q=site:cbk.gov.kw+OR+%22Central+Bank+of+Kuwait%22"
            "&hl=en-US&gl=KW&ceid=KW:en"
        ),
        official_portal="https://www.cbk.gov.kw/",
        category="Central Bank & Banking Supervision",
    ),
    RegulatoryFeedSource(
        id="cbo_oman",
        authority="Central Bank of Oman",
        short_name="CBO",
        jurisdiction="Oman",
        region="GCC",
        feed_type="news_rss",
        url=(
            "https://news.google.com/rss/search?"
            "q=site:cbo.gov.om+OR+%22Central+Bank+of+Oman%22"
            "&hl=en-US&gl=OM&ceid=OM:en"
        ),
        official_portal="https://cbo.gov.om/",
        category="Central Bank & Banking Supervision",
    ),
    # ── Global Central Banks & International Standard Setters ─
    RegulatoryFeedSource(
        id="bis_press",
        authority="Bank for International Settlements",
        short_name="BIS",
        jurisdiction="Global",
        region="Global",
        feed_type="official_rss",
        url="https://www.bis.org/doclist/all_pressrels.rss",
        official_portal="https://www.bis.org/press/index.htm",
        category="Basel Standards & Global Policy",
    ),
    RegulatoryFeedSource(
        id="bis_fsi",
        authority="BIS Financial Stability Institute",
        short_name="BIS FSI",
        jurisdiction="Global",
        region="Global",
        feed_type="official_rss",
        url="https://www.bis.org/doclist/bis_fsi_publs.rss",
        official_portal="https://www.bis.org/fsi/publications.htm",
        category="Supervisory Policy & Regulatory Frameworks",
    ),
    RegulatoryFeedSource(
        id="fed_bcreg",
        authority="Federal Reserve Board (Banking & Regulatory)",
        short_name="Fed",
        jurisdiction="United States",
        region="Global",
        feed_type="official_rss",
        url="https://www.federalreserve.gov/feeds/press_bcreg.xml",
        official_portal="https://www.federalreserve.gov/newsevents/pressreleases.htm",
        category="Banking & Regulatory Policy",
    ),
    RegulatoryFeedSource(
        id="ecb_ssm",
        authority="ECB Banking Supervision",
        short_name="ECB SSM",
        jurisdiction="European Union",
        region="Global",
        feed_type="official_rss",
        url="https://www.bankingsupervision.europa.eu/rss/press.html",
        official_portal="https://www.bankingsupervision.europa.eu/press/pr/html/index.en.html",
        category="Prudential Supervision",
    ),
    RegulatoryFeedSource(
        id="boe_pra",
        authority="Bank of England (PRA)",
        short_name="BoE PRA",
        jurisdiction="United Kingdom",
        region="Global",
        feed_type="official_rss",
        url="https://www.bankofengland.co.uk/rss/prudential-regulation-publications",
        official_portal="https://www.bankofengland.co.uk/prudential-regulation/publication",
        category="Prudential Regulation",
    ),
]


# ── Domain Auto-Classification ────────────────────────────────

DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "AML/CFT & Sanctions": (
        "aml",
        "anti-money laundering",
        "cft",
        "terrorist financing",
        "sanction",
        "fatf",
        "financial crime",
        "suspicious transaction",
        "kyc",
    ),
    "Cyber & Operational Resilience": (
        "cyber",
        "operational resilience",
        "third-party",
        "outsourcing",
        "cloud",
        "business continuity",
        "dora",
        "information security",
        "ai ",
        "artificial intelligence",
    ),
    "Digital Assets & FinTech": (
        "crypto",
        "virtual asset",
        "digital asset",
        "stablecoin",
        "cbdc",
        "digital dirham",
        "open banking",
        "open finance",
        "fintech",
        "payment",
        "token",
        "sandbox",
    ),
    "Prudential & Capital": (
        "basel",
        "capital",
        "liquidity",
        "solvency",
        "stress test",
        "prudential",
        "credit risk",
        "systemic",
        "bank supervision",
        "supervisory",
    ),
    "Enforcement & Licensing": (
        "fine",
        "penalty",
        "enforcement",
        "licence",
        "license",
        "revok",
        "alert",
        "unauthorised",
        "unauthorized",
        "prohibit",
        "censure",
    ),
    "ESG & Climate Risk": (
        "esg",
        "climate",
        "sustainable",
        "sustainability",
        "green finance",
        "transition risk",
        "net-zero",
    ),
    "Monetary Policy": (
        "interest rate",
        "base rate",
        "repo rate",
        "monetary policy",
        "inflation",
        "reserve",
        "discount rate",
    ),
    "Consumer Protection & Privacy": (
        "consumer protection",
        "data protection",
        "privacy",
        "pdpl",
        "governance",
        "conduct",
        "disclosure",
    ),
}


@dataclass
class RegulatoryAnnouncement:
    """Normalized regulatory announcement pulled from a central bank feed."""

    id: str
    source_id: str
    authority: str
    short_name: str
    jurisdiction: str
    region: str
    title: str
    link: str
    published_at: str  # ISO 8601 UTC string (YYYY-MM-DDTHH:MM:SS+00:00)
    published_date: str  # YYYY-MM-DD
    summary: str
    domains: list[str] = field(default_factory=list)
    fetched_at: str = ""


# ── Parsing & Normalization Helpers ───────────────────────────

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_NOISE_TITLE_PATTERNS = (
    re.compile(r"^all news\b", re.IGNORECASE),
    re.compile(r"^events (for|from)\b", re.IGNORECASE),
    re.compile(r"^pages\s*-\s*disclaimer", re.IGNORECASE),
    re.compile(r"^(home|contact us|about us|sitemap)\s*[-|]", re.IGNORECASE),
)


def _is_noise_title(title: str) -> bool:
    """Filter out generic portal navigation/calendar pages from news-index RSS feeds."""
    stripped = title.strip()
    if len(stripped) < 12:
        return True
    return any(pat.search(stripped) for pat in _NOISE_TITLE_PATTERNS)


def _strip_html(text: str) -> str:
    """Strip HTML tags and normalize whitespace."""
    if not text:
        return ""
    unescaped = html.unescape(text)
    cleaned = _TAG_RE.sub(" ", unescaped)
    return _WS_RE.sub(" ", cleaned).strip()


def _parse_date(raw_date: Optional[str]) -> tuple[str, str]:
    """Parse RSS/Atom/ISO date strings into (ISO UTC timestamp, YYYY-MM-DD)."""
    if not raw_date:
        now = datetime.now(timezone.utc)
        return now.isoformat(), now.strftime("%Y-%m-%d")

    raw = raw_date.strip()

    # Try RFC 2822 (RSS pubDate)
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt_utc = dt.astimezone(timezone.utc)
        return dt_utc.isoformat(), dt_utc.strftime("%Y-%m-%d")
    except Exception:
        pass

    # Try ISO 8601 (Atom / RDF dc:date)
    try:
        iso_str = raw.replace("Z", "+00:00")
        dt = datetime.fromisoformat(iso_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt_utc = dt.astimezone(timezone.utc)
        return dt_utc.isoformat(), dt_utc.strftime("%Y-%m-%d")
    except Exception:
        pass

    # Fallback: extract YYYY-MM-DD if present
    match = re.search(r"(\d{4}-\d{2}-\d{2})", raw)
    if match:
        date_str = match.group(1)
        return f"{date_str}T00:00:00+00:00", date_str

    now = datetime.now(timezone.utc)
    return now.isoformat(), now.strftime("%Y-%m-%d")


def classify_domains(title: str, summary: str) -> list[str]:
    """Classify an announcement into one or more compliance domains."""
    haystack = f" {title} {summary} ".lower()
    matched = [
        domain
        for domain, keywords in DOMAIN_KEYWORDS.items()
        if any(kw in haystack for kw in keywords)
    ]
    return matched or ["General Regulatory"]


def _make_id(source_id: str, link: str, title: str) -> str:
    """Create a stable, deterministic SHA-256 short ID for deduplication."""
    key = f"{source_id}|{link.strip()}|{title.strip().lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def _local_tag(tag: str) -> str:
    """Strip XML namespace prefix from a tag name."""
    if "}" in tag:
        return tag.split("}", 1)[1].lower()
    return tag.lower()


def _child_text(element: ET.Element, *names: str) -> str:
    """Return text of the first matching child element (namespace-agnostic)."""
    wanted = {n.lower() for n in names}
    for child in element:
        if _local_tag(child.tag) in wanted and child.text:
            return child.text.strip()
    return ""


def _extract_link(element: ET.Element) -> str:
    """Extract link URL from RSS <link>, Atom <link href=...>, or <guid>."""
    for child in element:
        tag = _local_tag(child.tag)
        if tag == "link":
            href = child.attrib.get("href")
            if href:
                return href.strip()
            if child.text and child.text.strip():
                return child.text.strip()
    return _child_text(element, "guid", "id")


def parse_feed_xml(
    xml_bytes: bytes,
    source: RegulatoryFeedSource,
    max_items: int = 10,
) -> list[RegulatoryAnnouncement]:
    """Parse RSS 2.0, RDF/RSS 1.0, or Atom XML into RegulatoryAnnouncement items."""
    root = ET.fromstring(xml_bytes)
    now_iso = datetime.now(timezone.utc).isoformat()

    # Collect <item> (RSS 2.0 / RDF 1.0) or <entry> (Atom)
    entries = [
        el for el in root.iter() if _local_tag(el.tag) in ("item", "entry")
    ]

    announcements: list[RegulatoryAnnouncement] = []
    seen_titles: set[str] = set()
    for entry in entries:
        if len(announcements) >= max_items:
            break
        raw_title = _child_text(entry, "title")
        title = _strip_html(raw_title)
        if not title or _is_noise_title(title):
            continue

        norm_title = title.lower()
        if norm_title in seen_titles:
            continue
        seen_titles.add(norm_title)

        link = _extract_link(entry) or source.official_portal
        raw_summary = _child_text(entry, "description", "summary", "content")
        summary = _strip_html(raw_summary)
        if len(summary) > 320:
            summary = summary[:317].rstrip() + "..."

        raw_date = _child_text(
            entry, "pubdate", "published", "updated", "date"
        )
        published_at, published_date = _parse_date(raw_date)
        domains = classify_domains(title, summary)

        announcements.append(
            RegulatoryAnnouncement(
                id=_make_id(source.id, link, title),
                source_id=source.id,
                authority=source.authority,
                short_name=source.short_name,
                jurisdiction=source.jurisdiction,
                region=source.region,
                title=title,
                link=link,
                published_at=published_at,
                published_date=published_date,
                summary=summary,
                domains=domains,
                fetched_at=now_iso,
            )
        )

    return announcements


# ── Live Fetcher ──────────────────────────────────────────────


def fetch_feed(
    source: RegulatoryFeedSource,
    max_items: int = 10,
    timeout: int = 15,
) -> tuple[list[RegulatoryAnnouncement], Optional[str]]:
    """
    Fetch and parse a single regulatory feed.

    Returns:
        (announcements, error_message_or_none)
    """
    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        source.url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            data = resp.read()
        items = parse_feed_xml(data, source, max_items=max_items)
        return items, None
    except (urllib.error.URLError, ET.ParseError, TimeoutError, OSError) as exc:
        return [], f"{type(exc).__name__}: {exc}"


def fetch_all_feeds(
    sources: Optional[list[RegulatoryFeedSource]] = None,
    max_per_feed: int = 8,
    timeout: int = 15,
) -> tuple[list[RegulatoryAnnouncement], dict[str, dict[str, Any]]]:
    """
    Fetch all configured central bank feeds with graceful per-feed fault tolerance.

    Returns:
        (all_announcements_sorted, feed_status_by_id)
    """
    active_sources = sources if sources is not None else CENTRAL_BANK_FEEDS
    collected: dict[str, RegulatoryAnnouncement] = {}
    status: dict[str, dict[str, Any]] = {}

    for source in active_sources:
        items, err = fetch_feed(source, max_items=max_per_feed, timeout=timeout)
        status[source.id] = {
            "authority": source.authority,
            "short_name": source.short_name,
            "jurisdiction": source.jurisdiction,
            "region": source.region,
            "feed_type": source.feed_type,
            "official_portal": source.official_portal,
            "ok": err is None and len(items) > 0,
            "items_fetched": len(items),
            "error": err,
        }
        for item in items:
            collected[item.id] = item

    sorted_items = sorted(
        collected.values(),
        key=lambda a: (a.published_at, a.short_name),
        reverse=True,
    )
    return sorted_items, status


# ── Persistence & Loading ─────────────────────────────────────


def load_stored_announcements(
    feed_dir: Path = Path("./data/regulatory_feed"),
) -> dict[str, Any]:
    """Load the persisted latest_announcements.json payload if it exists."""
    json_path = feed_dir / "latest_announcements.json"
    if not json_path.exists():
        return {"updated_at": None, "sources": {}, "announcements": []}
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def merge_and_save_announcements(
    fresh_items: list[RegulatoryAnnouncement],
    feed_status: dict[str, dict[str, Any]],
    feed_dir: Path = Path("./data/regulatory_feed"),
    max_stored: int = 150,
) -> dict[str, Any]:
    """
    Merge fresh announcements with previously stored ones (deduplicated by ID),
    sort by publication date descending, and persist JSON + Markdown digest.
    """
    feed_dir.mkdir(parents=True, exist_ok=True)
    existing_payload = load_stored_announcements(feed_dir)

    by_id: dict[str, dict[str, Any]] = {
        item["id"]: item
        for item in existing_payload.get("announcements", [])
        if isinstance(item, dict) and "id" in item
    }

    for item in fresh_items:
        by_id[item.id] = asdict(item)

    merged = sorted(
        by_id.values(),
        key=lambda a: (a.get("published_at", ""), a.get("short_name", "")),
        reverse=True,
    )[:max_stored]

    updated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    active_count = sum(1 for s in feed_status.values() if s.get("ok"))
    total_sources = len(feed_status)

    payload: dict[str, Any] = {
        "updated_at": updated_at,
        "feeds_active": active_count,
        "feeds_total": total_sources,
        "total_announcements": len(merged),
        "sources": feed_status,
        "announcements": merged,
    }

    # 1. Write structured JSON (machine-readable + RAG ingestable)
    json_path = feed_dir / "latest_announcements.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    # 2. Write full Markdown digest (human-readable + RAG ingestable)
    md_path = feed_dir / "LATEST_REGULATIONS.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(render_full_digest_markdown(payload))

    return payload


# ── Markdown Rendering (README + Full Digest) ─────────────────


def _escape_md_cell(text: str) -> str:
    """Escape pipe characters and newlines for Markdown table cells."""
    return text.replace("|", "\\|").replace("\n", " ").strip()


def _select_balanced_rows(
    announcements: list[dict[str, Any]],
    gcc_limit: int = 10,
    global_limit: int = 8,
    max_per_authority: int = 2,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Select balanced top announcements with diversity across regulators."""

    def _pick(pool: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
        selected: list[dict[str, Any]] = []
        counts: dict[str, int] = {}
        overflow: list[dict[str, Any]] = []
        for item in pool:
            key = item.get("source_id", "")
            if counts.get(key, 0) < max_per_authority:
                selected.append(item)
                counts[key] = counts.get(key, 0) + 1
                if len(selected) >= limit:
                    break
            else:
                overflow.append(item)
        if len(selected) < limit:
            selected.extend(overflow[: limit - len(selected)])
        return selected

    gcc_pool = [a for a in announcements if a.get("region") == "GCC"]
    global_pool = [a for a in announcements if a.get("region") != "GCC"]
    return _pick(gcc_pool, gcc_limit), _pick(global_pool, global_limit)


def _render_table(items: list[dict[str, Any]]) -> str:
    """Render a Markdown table of announcements."""
    if not items:
        return "_No announcements synced yet._\n"

    lines = [
        "| Date | Regulator | Jurisdiction | Domain | Announcement |",
        "|---|---|---|---|---|",
    ]
    for item in items:
        date_str = item.get("published_date", "—")
        short_name = _escape_md_cell(item.get("short_name", ""))
        jurisdiction = _escape_md_cell(item.get("jurisdiction", ""))
        domains = ", ".join(item.get("domains", ["General Regulatory"])[:2])
        domains = _escape_md_cell(domains)
        title = _escape_md_cell(item.get("title", "Untitled"))
        if len(title) > 110:
            title = title[:107].rstrip() + "..."
        link = item.get("link", "")
        title_md = f"[{title}]({link})" if link else title
        lines.append(
            f"| `{date_str}` | **{short_name}** | {jurisdiction} | {domains} | {title_md} |"
        )
    return "\n".join(lines) + "\n"


def render_readme_section(
    payload: dict[str, Any],
    gcc_limit: int = 10,
    global_limit: int = 8,
) -> str:
    """Render the auto-updated Live Regulatory Updates section for README.md."""
    updated_at = payload.get("updated_at", "Unknown")
    active = payload.get("feeds_active", 0)
    total = payload.get("feeds_total", len(CENTRAL_BANK_FEEDS))
    announcements = payload.get("announcements", [])

    gcc_items, global_items = _select_balanced_rows(
        announcements, gcc_limit=gcc_limit, global_limit=global_limit
    )

    sections = [
        f"> **Last synced:** `{updated_at}` · **Active feeds:** `{active}/{total}` central banks & regulators · "
        f"**Full archive:** [LATEST_REGULATIONS.md](data/regulatory_feed/LATEST_REGULATIONS.md) · "
        f"[JSON feed](data/regulatory_feed/latest_announcements.json)",
        "",
        "### GCC & MENA Central Banks & Regulators",
        "",
        _render_table(gcc_items).rstrip(),
        "",
        "### Global Central Banks & Standard Setters (BIS, Fed, ECB, BoE)",
        "",
        _render_table(global_items).rstrip(),
    ]
    return "\n".join(sections)


def render_full_digest_markdown(payload: dict[str, Any]) -> str:
    """Render the complete Markdown digest saved to data/regulatory_feed/LATEST_REGULATIONS.md."""
    updated_at = payload.get("updated_at", "Unknown")
    active = payload.get("feeds_active", 0)
    total = payload.get("feeds_total", len(CENTRAL_BANK_FEEDS))
    announcements = payload.get("announcements", [])
    sources = payload.get("sources", {})

    lines = [
        "# CIRA — Latest Central Bank & Regulatory Announcements",
        "",
        f"> Auto-synced by GitHub Actions every 6 hours · **Last updated:** `{updated_at}` · "
        f"**Active feeds:** `{active}/{total}` · **Tracked items:** `{len(announcements)}`",
        "",
        "## Connected Regulatory Sources",
        "",
        "| Authority | Short Name | Jurisdiction | Region | Status | Official Portal |",
        "|---|---|---|---|---|---|",
    ]

    for src in CENTRAL_BANK_FEEDS:
        st = sources.get(src.id, {})
        badge = "✅ Active" if st.get("ok") else "⚠️ Pending"
        lines.append(
            f"| {src.authority} | **{src.short_name}** | {src.jurisdiction} | "
            f"{src.region} | {badge} | [Portal]({src.official_portal}) |"
        )

    lines.extend(
        [
            "",
            "## Latest Announcements",
            "",
            _render_table(announcements[:60]).rstrip(),
            "",
        ]
    )
    return "\n".join(lines)


def update_readme_with_regulations(
    payload: dict[str, Any],
    readme_path: Path = Path("./README.md"),
    gcc_limit: int = 10,
    global_limit: int = 8,
) -> bool:
    """
    Replace the content between README_START_MARKER and README_END_MARKER
    in README.md with the latest rendered regulatory updates.

    Returns True if README.md was modified, False if markers were not found or unchanged.
    """
    if not readme_path.exists():
        return False

    original = readme_path.read_text(encoding="utf-8")
    if README_START_MARKER not in original or README_END_MARKER not in original:
        return False

    rendered = render_readme_section(
        payload, gcc_limit=gcc_limit, global_limit=global_limit
    )
    replacement = f"{README_START_MARKER}\n{rendered}\n{README_END_MARKER}"

    pattern = re.compile(
        re.escape(README_START_MARKER) + r".*?" + re.escape(README_END_MARKER),
        re.DOTALL,
    )
    updated = pattern.sub(replacement, original, count=1)

    if updated == original:
        return False

    readme_path.write_text(updated, encoding="utf-8")
    return True
