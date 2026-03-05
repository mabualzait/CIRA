"""
Performance benchmarking script for CIRA.

Measures response latency, token throughput, and tool-calling overhead.

Usage:
    python scripts/benchmark.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cira.agent import CIRAAgent
from cira.logging import setup_logging


BENCHMARK_QUERIES = [
    "What are the key requirements of ISO 27001 Annex A controls?",
    "Identify the data privacy obligations under UAE PDPL.",
    "What are the business continuity requirements under ISO 22301?",
]


def main() -> None:
    """Run benchmark queries and report timing."""
    setup_logging()
    agent = CIRAAgent()

    print("=" * 60)
    print("  CIRA Performance Benchmark")
    print("=" * 60)
    print()

    results = []
    for i, query in enumerate(BENCHMARK_QUERIES, 1):
        print(f"[{i}/{len(BENCHMARK_QUERIES)}] {query[:60]}...")
        start = time.perf_counter()

        try:
            result = agent.query(query)
            elapsed = time.perf_counter() - start
            output_len = len(result)
            status = "OK"
        except Exception as e:
            elapsed = time.perf_counter() - start
            output_len = 0
            status = f"ERROR: {e}"

        results.append({
            "query": query[:60],
            "elapsed_s": round(elapsed, 2),
            "output_chars": output_len,
            "status": status,
        })
        print(f"  → {elapsed:.2f}s | {output_len:,} chars | {status}\n")

    # Summary
    print("=" * 60)
    print("  Summary")
    print("=" * 60)
    total_time = sum(r["elapsed_s"] for r in results)
    avg_time = total_time / len(results)
    print(f"  Queries:    {len(results)}")
    print(f"  Total time: {total_time:.2f}s")
    print(f"  Avg time:   {avg_time:.2f}s")
    print()


if __name__ == "__main__":
    main()
