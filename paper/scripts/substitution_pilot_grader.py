"""Cross-check the PyPI development grader against separately exposed index metadata."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from packaging.utils import InvalidSdistFilename, parse_sdist_filename

from pypi_provenance_pilot import expected, read, save


def verify(directory):
    counts = Counter()
    mismatches = []
    for path in sorted((directory / "cases").glob("*.json")):
        case = read(path)
        if case["status"] != "ok":
            counts["unavailable"] += 1
            continue
        sources = []
        publishers = set()
        differences = []
        for file in case["index"]:
            try:
                parse_sdist_filename(file["filename"])
            except InvalidSdistFilename:
                continue
            name = file["filename"]
            sources.append(name)
            saved = case["provenance"].get(name, {})
            if bool(file.get("provenance")) != (saved.get("http") == 200):
                differences.append("index link and captured Integrity status differ")
            publishers.update(json.dumps(p, sort_keys=True) for p in saved.get("publishers", []))
        independent = {"source_files": sorted(sources), "publishers": [json.loads(p) for p in sorted(publishers)]}
        if independent != expected(case):
            differences.append("independent filename/type extraction or publisher aggregation differs")
        if differences:
            mismatches.append({"project": case["project"], "differences": differences})
        counts["with_publishers" if publishers else ("source_without_publisher" if sources else "no_source")] += 1
    return {"routes": dict(counts), "discrepancies": mismatches,
            "scope": "Source identity from Simple Index filenames versus release packagetype; index links versus Integrity status. Both publisher aggregations use the captured authoritative bundle."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    save(args.out, verify(args.directory))
