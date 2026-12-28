"""Unit tests for the central bank regulatory feed monitor and README updater."""

from __future__ import annotations

from pathlib import Path

from cira.knowledge.regulatory_feeds import (
    README_END_MARKER,
    README_START_MARKER,
    RegulatoryFeedSource,
    classify_domains,
    merge_and_save_announcements,
    parse_feed_xml,
    update_readme_with_regulations,
)

SAMPLE_RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Central Bank Test Feed</title>
    <item>
      <title>New AML/CFT Guidance for Virtual Asset Service Providers</title>
      <link>https://example.org/aml-vasp-guidance</link>
      <pubDate>Mon, 22 Dec 2026 09:00:00 GMT</pubDate>
      <description>&lt;p&gt;Updated anti-money laundering and crypto rules.&lt;/p&gt;</description>
    </item>
    <item>
      <title>Supervisory Circular on Operational Resilience and Cloud Outsourcing</title>
      <link>https://example.org/op-resilience</link>
      <pubDate>Sun, 21 Dec 2026 12:00:00 GMT</pubDate>
      <description>Cyber and third-party risk management expectations.</description>
    </item>
  </channel>
</rss>
"""

SAMPLE_ATOM = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Global Regulator Atom Feed</title>
  <entry>
    <title>Basel III Capital Adequacy Consultation</title>
    <link href="https://example.org/basel-iii" />
    <updated>2026-12-20T10:30:00Z</updated>
    <summary>Prudential capital and liquidity requirements for banks.</summary>
  </entry>
</feed>
"""


def _make_source(region: str = "GCC") -> RegulatoryFeedSource:
    return RegulatoryFeedSource(
        id="test_cb",
        authority="Test Central Bank",
        short_name="TCB",
        jurisdiction="UAE",
        region=region,
        feed_type="official_rss",
        url="https://example.org/rss",
        official_portal="https://example.org",
        category="Central Bank",
    )


def test_parse_rss_and_domain_classification():
    source = _make_source("GCC")
    items = parse_feed_xml(SAMPLE_RSS, source, max_items=10)

    assert len(items) == 2
    assert items[0].published_date == "2026-12-22"
    assert "AML/CFT & Sanctions" in items[0].domains
    assert "Digital Assets & FinTech" in items[0].domains
    assert "<p>" not in items[0].summary

    assert "Cyber & Operational Resilience" in items[1].domains


def test_parse_atom_feed():
    source = _make_source("Global")
    items = parse_feed_xml(SAMPLE_ATOM, source, max_items=10)

    assert len(items) == 1
    assert items[0].title == "Basel III Capital Adequacy Consultation"
    assert items[0].link == "https://example.org/basel-iii"
    assert items[0].published_date == "2026-12-20"
    assert "Prudential & Capital" in items[0].domains


def test_classify_domains_fallback():
    assert classify_domains("Annual Holiday Schedule", "Offices closed.") == [
        "General Regulatory"
    ]


def test_merge_save_and_update_readme(tmp_path: Path):
    feed_dir = tmp_path / "regulatory_feed"
    readme = tmp_path / "README.md"
    readme.write_text(
        f"# CIRA\n\n{README_START_MARKER}\nold content\n{README_END_MARKER}\n\nFooter\n",
        encoding="utf-8",
    )

    gcc_items = parse_feed_xml(SAMPLE_RSS, _make_source("GCC"))
    global_items = parse_feed_xml(SAMPLE_ATOM, _make_source("Global"))
    feed_status = {
        "test_cb": {"ok": True, "items_fetched": 3},
    }

    payload = merge_and_save_announcements(
        fresh_items=gcc_items + global_items,
        feed_status=feed_status,
        feed_dir=feed_dir,
    )

    assert (feed_dir / "latest_announcements.json").exists()
    assert (feed_dir / "LATEST_REGULATIONS.md").exists()
    assert payload["total_announcements"] == 3

    # Re-merging identical items should deduplicate cleanly
    payload_again = merge_and_save_announcements(
        fresh_items=gcc_items,
        feed_status=feed_status,
        feed_dir=feed_dir,
    )
    assert payload_again["total_announcements"] == 3

    changed = update_readme_with_regulations(payload, readme_path=readme)
    assert changed is True

    updated_text = readme.read_text(encoding="utf-8")
    assert "New AML/CFT Guidance for Virtual Asset Service Providers" in updated_text
    assert "Basel III Capital Adequacy Consultation" in updated_text
    assert "Footer" in updated_text
