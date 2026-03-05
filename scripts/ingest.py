"""
Knowledge base ingestion script.

Usage:
    python scripts/ingest.py
    python scripts/ingest.py --dir ./path/to/docs
    python scripts/ingest.py --dir ./docs --chunk-size 1500 --chunk-overlap 300
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cira.config import settings
from cira.knowledge.ingestor import ingest_directory
from cira.logging import setup_logging, get_logger

logger = get_logger(__name__)


def main() -> None:
    """Run the document ingestion pipeline."""
    parser = argparse.ArgumentParser(
        description="CIRA — Knowledge Base Ingestion Script"
    )
    parser.add_argument(
        "--dir", "-d",
        type=str,
        default=None,
        help=f"Directory to ingest (default: {settings.knowledge_base_dir})",
    )
    parser.add_argument(
        "--collection", "-c",
        type=str,
        default="regulatory_docs",
        help="Vector store collection name (default: regulatory_docs)",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=1000,
        help="Text chunk size for embedding (default: 1000)",
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=200,
        help="Overlap between chunks (default: 200)",
    )
    args = parser.parse_args()

    setup_logging()

    directory = Path(args.dir) if args.dir else None

    print(f"📂 Ingestion directory: {directory or settings.knowledge_base_dir}")
    print(f"📦 Collection: {args.collection}")
    print(f"📐 Chunk size: {args.chunk_size} | Overlap: {args.chunk_overlap}")
    print()

    try:
        chunks = ingest_directory(
            directory=directory,
            chunk_size=args.chunk_size,
            chunk_overlap=args.chunk_overlap,
            collection_name=args.collection,
        )
        print(f"\n✅ Ingestion complete: {chunks} chunks indexed.")
    except FileNotFoundError as e:
        print(f"\n❌ {e}")
        print(f"   Create the directory and add your documents first.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Ingestion failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
