"""Freeze an outcome-blind author inventory, then capture development PRs only."""

from __future__ import annotations

import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pypi_provenance_pilot import digest, read, save

REPO = "huggingface/transformers"
CUTOFF = "2026-12-03T00:00:00Z"
PREFIX = "query($after:String){repository(owner:\"huggingface\",name:\"transformers\"){"
INVENTORY = PREFIX + """
  pullRequests(first:100,after:$after,orderBy:{field:CREATED_AT,direction:DESC}){
    pageInfo{hasNextPage endCursor} nodes{number createdAt author{__typename login}}
  }}}
"""


def graphql(query, **args):
    cmd = ["gh", "api", "graphql", "-f", "query=" + query]
    for key, value in args.items():
        cmd.extend(["-F", f"{key}={value}"])
    response = json.loads(subprocess.check_output(cmd))
    return response["data"]["repository"]


def inventory(directory):
    path = directory / "selection.json"
    if path.exists():
        return read(path)
    rows = {}
    cursor = None
    for _ in range(60):
        page = graphql(INVENTORY, **({"after": cursor} if cursor else {}))["pullRequests"]
        for pr in page["nodes"]:
            author = pr["author"]
            if pr["createdAt"] >= CUTOFF or not author or author["__typename"] != "User":
                continue
            key = digest(author["login"].casefold().encode())
            rows.setdefault(key, {"number": pr["number"], "created": pr["createdAt"], "author_id": key})
        if len(rows) >= 1250 or not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    ordered = sorted(rows.values(), key=lambda r: (r["created"], r["number"]))
    # Reserve the earliest development groups. Calibration and evaluation stay unopened.
    result = {"repository": REPO, "cutoff": CUTOFF, "unique_authors": len(rows),
              "development": ordered[:120], "remaining_inventory": ordered[120:]}
    save(path, result)
    return result


def capture(directory, row):
    path = directory / "cases" / (str(row["number"]) + ".json")
    if path.exists():
        return
    query = """query($number:Int!){repository(owner:"huggingface",name:"transformers"){
      pullRequest(number:$number){number title state mergedAt updatedAt author{login}
        comments(first:3){nodes{body}}}}}"""
    pr = graphql(query, number=row["number"])["pullRequest"]
    if digest(pr["author"]["login"].casefold().encode()) != row["author_id"]:
        raise ValueError("PR author changed since selection")
    data = {"number": pr["number"], "title": pr["title"],
            "state": "open" if pr["state"] == "OPEN" else "closed",
            "pull_request": {"merged_at": pr["mergedAt"]}, "updated": pr["updatedAt"],
            "comments": [c["body"] for c in pr["comments"]["nodes"]]}
    save(path, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    selected = inventory(args.directory)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda row: capture(args.directory, row), selected["development"]))
