"""Evaluate a frozen refresh policy on dated GitHub status histories."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from scipy.stats import beta

from pypi_provenance_pilot import digest, read, save

REPOS = ("kubernetes/kubernetes", "scikit-learn/scikit-learn")
AGES = (1, 7, 30)
CUTOFF = "2026-11-01T00:00:00Z"


def timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def graphql(query, variables):
    body = json.dumps({"query": query, "variables": variables})
    response = subprocess.run(
        ["gh", "api", "graphql", "--input", "-"],
        input=body,
        capture_output=True,
        text=True,
    )
    if response.returncode:
        raise RuntimeError(response.stderr[:400])
    return json.loads(response.stdout)["data"]["repository"]


def inventory(directory):
    path = directory / "selection.json"
    if path.exists():
        return read(path)
    records = {}
    for repo in REPOS:
        owner, name = repo.split("/")
        variables = {"owner": owner, "name": name, "after": None}
        count = 0
        while count < 8000:
            page = graphql(
                """query($owner:String!,$name:String!,$after:String){
              repository(owner:$owner,name:$name){pullRequests(first:100,after:$after,
              orderBy:{field:CREATED_AT,direction:DESC}){pageInfo{endCursor hasNextPage}
              nodes{number createdAt author{__typename login}}}}}""",
                variables,
            )["pullRequests"]
            for r in page["nodes"]:
                if r["createdAt"] >= CUTOFF or count == 8000:
                    continue
                count += 1
                if not r["author"] or r["author"]["__typename"] != "User":
                    continue
                author = digest(r["author"]["login"].casefold().encode())
                rank = digest(f"cache-decision-v1/{repo}/{r['number']}".encode())
                if author not in records or rank < records[author]["rank"]:
                    records[author] = {
                        "repo": repo,
                        "number": r["number"],
                        "created": r["createdAt"],
                        "author": author,
                        "rank": rank,
                    }
            if not page["pageInfo"]["hasNextPage"]:
                break
            variables["after"] = page["pageInfo"]["endCursor"]
    result = {"calibration": [], "evaluation": [], "embargoed": []}
    for repo in REPOS:
        rows = sorted(
            (r for r in records.values() if r["repo"] == repo),
            key=lambda r: (r["created"], r["number"]),
        )
        split = len(rows) * 55 // 100
        boundary = timestamp(rows[split - 1]["created"]) + timedelta(days=31)
        result["calibration"].extend(rows[:split])
        for row in rows[split:]:
            target = (
                "evaluation" if timestamp(row["created"]) > boundary else "embargoed"
            )
            result[target].append(row)
    save(path, result)
    return result


def capture(directory, selection, phase):
    out = directory / phase
    for repo in REPOS:
        owner, name = repo.split("/")
        pending = [
            r
            for r in selection[phase]
            if r["repo"] == repo and not history_path(out, r).exists()
        ]
        for start in range(0, len(pending), 20):
            batch = pending[start : start + 20]
            fields = " ".join(
                f"r{i}:pullRequest(number:{r['number']}){{createdAt mergedAt state timelineItems(first:100,itemTypes:[CLOSED_EVENT,REOPENED_EVENT]){{filteredCount pageInfo{{hasNextPage}} nodes{{__typename ... on ClosedEvent{{createdAt}} ... on ReopenedEvent{{createdAt}}}}}}}}"
                for i, r in enumerate(batch)
            )
            result = graphql(
                "query($owner:String!,$name:String!){repository(owner:$owner,name:$name){"
                + fields
                + "}}",
                {"owner": owner, "name": name},
            )
            for i, row in enumerate(batch):
                save(history_path(out, row), result[f"r{i}"])


def history_path(directory, row):
    return directory / row["repo"].replace("/", "__") / f"{row['number']}.json"


def state_at(history, instant):
    if history["mergedAt"] and timestamp(history["mergedAt"]) <= instant:
        return "MERGED"
    state = "OPEN"
    for event in history["timelineItems"]["nodes"]:
        if timestamp(event["createdAt"]) <= instant:
            state = "CLOSED" if event["__typename"] == "ClosedEvent" else "OPEN"
    return state


def measurements(directory, rows, phase):
    result = []
    for row in rows:
        h = read(history_path(directory / phase, row))
        item = {k: row[k] for k in ("repo", "number", "created", "author")}
        reason = None
        if not h or h["createdAt"] != row["created"]:
            reason = "missing_or_changed_identity"
        elif h["timelineItems"]["pageInfo"]["hasNextPage"] or h["timelineItems"]["filteredCount"] != len(h["timelineItems"]["nodes"]):
            reason = "incomplete_history"
        elif (
            state_at(h, datetime.max.replace(tzinfo=timestamp(CUTOFF).tzinfo))
            != h["state"]
        ):
            reason = "current_state_mismatch"
        observations = {}
        if not reason:
            for age in AGES:
                at = timestamp(row["created"]) + timedelta(days=age)
                if state_at(h, at) == "OPEN":
                    observations[str(age)] = (
                        state_at(h, at + timedelta(days=1)) != "OPEN"
                    )
        result.append({**item, "excluded": reason, "loss": observations})
    return result


def cell_key(repo, age):
    return f"{repo}@{age}d"


def calibrate(rows):
    cells = {}
    for repo in REPOS:
        for age in AGES:
            losses = [
                r["loss"][str(age)]
                for r in rows
                if r["repo"] == repo and str(age) in r["loss"]
            ]
            n, k = len(losses), sum(losses)
            bound = 1.0 if k == n else float(beta.ppf(1 - 0.1 / 6, k + 1, n - k))
            cells[cell_key(repo, age)] = {
                "n": n,
                "k": k,
                "upper": bound,
                "admit": bound <= 0.05,
                "plugin": bool(n and k / n <= 0.05),
            }
    return cells


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=("select", "calibration", "evaluation"))
    p.add_argument("directory", type=Path)
    p.add_argument("--frozen-sha256")
    args = p.parse_args()
    selection = inventory(args.directory)
    if args.phase != "select":
        freeze = args.directory / "freeze.json"
        if args.phase == "evaluation":
            if (
                not freeze.exists()
                or hashlib.sha256(freeze.read_bytes()).hexdigest() != args.frozen_sha256
            ):
                p.error("Evaluation requires the published calibration decision digest")
        capture(args.directory, selection, args.phase)
        rows = measurements(args.directory, selection[args.phase], args.phase)
        save(args.directory / (args.phase + "-rows.json"), rows)
        if args.phase == "calibration":
            save(freeze, calibrate(rows))
