#!/usr/bin/env python3
"""
Sync live central bank & financial regulatory announcements.

Usage:
    python scripts/sync_regulations.py
    python scripts/sync_regulations.py --max-per-feed 10 --gcc-rows 12 --global-rows 8
    python scripts/sync_regulations.py --ingest  # also index into CIRA vector store
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure repo root is importable when executed directly
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cira.knowledge.regulatory_feeds import (  # noqa: E402
    CENTRAL_BANK_FEEDS,
    fetch_all_feeds,
    merge_and_save_announcements,
    update_readme_with_regulations,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Pull live central bank regulatory announcements and update CIRA data & README.md."
    )
    parser.add_argument(
        "--feed-dir",
        type=Path,
        default=REPO_ROOT / "data" / "regulatory_feed",
        help="Directory to store JSON and Markdown regulatory digests.",
    )
    parser.add_argument(
        "--readme",
        type=Path,
        default=REPO_ROOT / "README.md",
        help="Path to README.md to update with the latest announcements table.",
    )
    parser.add_argument(
        "--no-readme",
        action="store_true",
        help="Skip updating README.md.",
    )
    parser.add_argument(
        "--max-per-feed",
        type=int,
        default=8,
        help="Maximum announcements to pull per feed source.",
    )
    parser.add_argument(
        "--gcc-rows",
        type=int,
        default=10,
        help="Number of GCC/MENA announcements to show in README.md.",
    )
    parser.add_argument(
        "--global-rows",
        type=int,
        default=8,
        help="Number of Global central bank announcements to show in README.md.",
    )
    parser.add_argument(
        "--region",
        choices=["ALL", "GCC", "Global"],
        default="ALL",
        help="Optional region filter.",
    )
    parser.add_argument(
        "--ingest",
        action="store_true",
        help="Also ingest synced regulatory digests into the local CIRA vector store.",
    )
    args = parser.parse_args()

    sources = (
        CENTRAL_BANK_FEEDS
        if args.region == "ALL"
        else [s for s in CENTRAL_BANK_FEEDS if s.region == args.region]
    )

    print(f"Syncing {len(sources)} central bank & regulatory feeds...")
    fresh_items, feed_status = fetch_all_feeds(
        sources=sources, max_per_feed=args.max_per_feed
    )

    for source_id, info in feed_status.items():
        marker = "OK  " if info["ok"] else "WARN"
        detail = (
            f"{info['items_fetched']} items"
            if info["ok"]
            else f"error: {info['error']}"
        )
        print(f"  [{marker}] {info['short_name']:10s} ({info['jurisdiction']:15s}) -> {detail}")

    if not fresh_items:
        print("ERROR: No announcements were fetched from any feed.", file=sys.stderr)
        return 1

    payload = merge_and_save_announcements(
        fresh_items=fresh_items,
        feed_status=feed_status,
        feed_dir=args.feed_dir,
    )

    print(
        f"\nSaved {payload['total_announcements']} deduplicated announcements "
        f"({payload['feeds_active']}/{payload['feeds_total']} feeds active) "
        f"to {args.feed_dir}"
    )

    if not args.no_readme:
        changed = update_readme_with_regulations(
            payload=payload,
            readme_path=args.readme,
            gcc_limit=args.gcc_rows,
            global_limit=args.global_rows,
        )
        print(
            f"README.md updated: {'yes' if changed else 'no changes (or markers missing)'}"
        )

    if args.ingest:
        from cira.knowledge.ingestor import ingest_directory

        chunks = ingest_directory(
            directory=args.feed_dir,
            collection_name="regulatory_docs",
        )
        print(f"Ingested {chunks} chunks into CIRA vector store.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
