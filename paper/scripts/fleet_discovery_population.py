"""Reconcile registered denominators with the release's top-level population."""

import argparse
import io
import json
from collections import Counter
from datetime import timedelta
from pathlib import Path

from fleet_discovery import BASE, WEEKS, collect, save, score


def describe(rows):
    return {"sessions": len(rows), "requests": sum(r[5] for r in rows)}


def main():
    import pyarrow.parquet as pq
    import requests

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    parents = {}
    official = Counter()
    with requests.Session() as client:
        for start in WEEKS:
            path = f"{BASE}/{start}_{start + timedelta(days=6)}/processed"
            meta = client.get(f"{path}/tables.json", timeout=60)
            meta.raise_for_status()
            for name, details in meta.json()["files"].items():
                official[name] += details["rows"]
            data = client.get(f"{path}/sessions.parquet", timeout=60)
            data.raise_for_status()
            table = pq.ParquetFile(io.BytesIO(data.content)).read(
                columns=["session_id", "parent_session_id"]
            )
            for r in table.to_pylist():
                parents[r["session_id"]] = r["parent_session_id"]
    early, _ = collect(WEEKS[:8], args.cache, "session")
    later, _ = collect(WEEKS[8:], args.cache, "session", [r[0] for r in early])
    rows = early + later
    if describe(rows) != {
        "sessions": official["sessions.parquet"],
        "requests": official["requests.parquet"],
    }:
        raise ValueError("Registered population disagrees with pinned weekly metadata")
    top = [r for r in rows if parents[r[0]] is None]
    subset = [r for r in later if parents[r[0]] is None and r[2] != "eval:swe-bench"]
    frozen = json.loads((args.evidence / "catalogue.json").read_text())
    result = score(subset, frozen, {r[1] for r in early})
    save(
        args.evidence / "population.json",
        {
            "weekly_metadata_sums": official,
            "all": describe(rows),
            "top_level": describe(top),
            "top_level_non_benchmark": describe(
                [r for r in top if r[2] != "eval:swe-bench"]
            ),
            "later_top_level_non_benchmark_frozen_catalogues": result["total"]["all"],
            "later_top_level_non_benchmark_ci95": result["paired_difference_ci95"],
        },
    )


if __name__ == "__main__":
    main()
