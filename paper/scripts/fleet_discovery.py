"""Screen released production traces for transferable, sequential read openings."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np

REVISION = "8e19f778bea4574b727df4f3b6f3faf598fa3dd4"
BASE = f"https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/resolve/{REVISION}/release"
WEEKS = [date(2026, 5, 17) + timedelta(weeks=i) for i in range(16)]
CAP = 8
SUPPORT = 3


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def opening(triggers, calls):
    pair = []
    if 0 not in triggers or 1 not in triggers:
        return None, "missing_second_or_first_request"
    if triggers[1] != "tool":
        return None, "second_request_not_tool_triggered"
    for step in (0, 1):
        batch = calls.get(step, [])
        if len(batch) != 1:
            return None, "batch_or_missing_call"
        row = batch[0]
        if row["category"] != "Read" or not row["name"] or row["name"] == "other":
            return None, "outside_visible_read_category"
        if row["outcome"] != "ok" or not row["arguments_skeleton"]:
            return None, "missing_success_or_skeleton"
        try:
            skeleton = json.loads(row["arguments_skeleton"])
        except json.JSONDecodeError:
            # The release marks an unavailable argument skeleton as <unparsed>.
            return None, "missing_success_or_skeleton"
        if skeleton is None:
            return None, "missing_success_or_skeleton"
        pair.append([row["name"], skeleton])
    return json.dumps(pair, sort_keys=True, separators=(",", ":")), "eligible"


def turn_records(session, key, steps, calls):
    starts = sorted(i for i in steps if steps[i] == "user")
    records = []
    for i, start in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else max(steps) + 1
        pair = {
            j: steps[start + j]
            for j in (0, 1)
            if start + j < end and start + j in steps
        }
        batches = {j: calls.get(start + j, []) for j in (0, 1)}
        sig, reason = opening(pair, batches)
        size = sum(j in steps for j in range(start, end))
        records.append(
            [
                f"{session['session_id']}:{start}",
                session["user_id"],
                session["harness"],
                key,
                sig,
                size,
                reason,
            ]
        )
    return records


def week_rows(start, cache, unit):
    import fsspec
    import pyarrow.parquet as pq
    import requests

    key = start.isoformat()
    path = (
        cache / REVISION / ("v2" if unit == "session" else "turn-v1") / (key + ".json")
    )
    if path.exists():
        return json.loads(path.read_text())
    url = f"{BASE}/{start}_{start + timedelta(days=6)}/processed"
    with requests.Session() as http:

        def small(name):
            response = http.get(f"{url}/{name}.parquet", timeout=120)
            response.raise_for_status()
            return (
                pq.ParquetFile(io.BytesIO(response.content))
                .read(use_threads=False)
                .to_pylist()
            )

        sessions = small("sessions")
        calls = defaultdict(lambda: defaultdict(list))
        for row in small("tool_calls"):
            if unit == "turn" or row["step"] in (0, 1):
                calls[row["session_id"]][row["step"]].append(row)

    triggers = defaultdict(dict)
    volume = Counter()
    # Fetch only three columns, avoiding the large cache-block vectors.
    with fsspec.open(f"{url}/requests.parquet", "rb", block_size=65536) as stream:
        requests_file = pq.ParquetFile(stream)
        for batch in requests_file.iter_batches(
            columns=["session_id", "step", "step_trigger"], use_threads=False
        ):
            for row in batch.to_pylist():
                volume[row["session_id"]] += 1
                if unit == "turn" or row["step"] in (0, 1):
                    steps = triggers[row["session_id"]]
                    if row["step"] in steps:
                        raise ValueError("Duplicate request in weekly session")
                    steps[row["step"]] = row["step_trigger"]
    records = []
    for session in sessions:
        sid = session["session_id"]
        if unit == "turn":
            records.extend(turn_records(session, key, triggers[sid], calls[sid]))
            continue
        sig, reason = opening(triggers[sid], calls[sid])
        records.append(
            [sid, session["user_id"], session["harness"], key, sig, volume[sid], reason]
        )
    save(path, records)
    return records


def collect(weeks, cache, unit, earlier=()):
    seen = set(earlier)
    rows = []
    duplicates = 0
    for start in weeks:
        for row in week_rows(start, cache, unit):
            if row[0] in seen:
                duplicates += 1
                continue
            seen.add(row[0])
            rows.append(row)
    return rows, duplicates


def select(rows):
    counts = Counter()
    authors = defaultdict(set)
    by_signature = Counter()
    users = defaultdict(set)
    for _, account, harness, _, sig, _, _ in rows:
        if sig:
            counts[harness, sig] += 1
            by_signature[sig] += 1
            if account:
                authors[harness, sig].add(account)
                users[sig].add(account)
    pooled = sorted(
        (s for s in users if len(users[s]) >= SUPPORT),
        key=lambda s: (-by_signature[s], s),
    )
    local = sorted(
        (key for key in authors if len(authors[key]) >= SUPPORT),
        key=lambda k: (-counts[k], k[1], k[0]),
    )
    per_harness = defaultdict(list)
    for harness, sig in local:
        if len(per_harness[harness]) < CAP:
            per_harness[harness].append(sig)
    return {
        "pooled": pooled[:CAP],
        "local": [list(k) for k in local[:CAP]],
        "per_harness": dict(per_harness),
        "seen": sorted(by_signature),
        "discovery_harnesses": {
            s: sorted({h for h, t in counts if t == s}) for s in pooled[:CAP]
        },
    }


def score(rows, frozen, earlier_accounts):
    pooled = set(frozen["pooled"])
    local = {tuple(k) for k in frozen["local"]}
    known = set(frozen["seen"])
    grouped = defaultdict(lambda: defaultdict(Counter))
    matches = defaultdict(Counter)
    anonymous = {}
    for _, account, harness, week, sig, requests, _ in rows:
        if not account:
            raise ValueError(
                "Missing account ID prevents registered clustered analysis"
            )
        anonymous.setdefault(account, str(len(anonymous) + 1))
        p, l = sig in pooled, (harness, sig) in local
        counts = {
            "sessions": 1,
            "requests": requests,
            "eligible": int(sig is not None),
            "pooled": int(p),
            "local": int(l),
            "per_harness": int(sig in frozen["per_harness"].get(harness, [])),
            "previously_seen_signature": int(sig in known),
            "only_pooled": int(p and not l),
            "only_local": int(l and not p),
        }
        for dimension, key in [
            ("total", "all"),
            ("week", week),
            ("harness", harness),
            ("account", anonymous[account]),
            ("account_history", "seen" if account in earlier_accounts else "new"),
        ]:
            grouped[dimension][key].update(counts)
        if p:
            matches[sig][harness] += 1
    result = dict(grouped)
    result["matched_pooled_by_signature_and_harness"] = dict(matches)
    result["exclusion_counts"] = Counter(row[-1] for row in rows)
    result["paired_difference_ci95"] = cluster_interval(result["account"])
    return result


def cluster_interval(accounts):
    units = np.array(
        [[a["only_pooled"] - a["only_local"], a["sessions"]] for a in accounts.values()]
    )
    rng = np.random.default_rng(20261203)
    draws = units[rng.integers(len(units), size=(10000, len(units)))].sum(axis=1)
    return np.quantile(draws[:, 0] / draws[:, 1], [0.025, 0.975]).tolist()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["discovery", "evaluation"])
    parser.add_argument("cache", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--frozen-sha256")
    parser.add_argument("--unit", choices=["session", "turn"], default="session")
    args = parser.parse_args()
    frozen_path = args.evidence / "catalogue.json"
    early, duplicates = collect(WEEKS[:8], args.cache, args.unit)
    catalogue = select(early)
    if args.phase == "discovery":
        save(frozen_path, catalogue)
        save(
            args.evidence / "discovery.json",
            {
                ("sessions" if args.unit == "session" else "user_turns"): len(early),
                "accounts": len({r[1] for r in early}),
                "harnesses": sorted({r[2] for r in early}),
                (
                    "duplicate_sessions"
                    if args.unit == "session"
                    else "duplicate_turns"
                ): duplicates,
                "counts": Counter(r[-1] for r in early),
            },
        )
        return
    if hashlib.sha256(frozen_path.read_bytes()).hexdigest() != args.frozen_sha256:
        parser.error("Supply the published SHA-256 of the frozen catalogue")
    if json.loads(frozen_path.read_text()) != catalogue:
        raise ValueError("Catalogue differs from earlier records")
    later, duplicates = collect(WEEKS[8:], args.cache, args.unit, [r[0] for r in early])
    results = score(later, catalogue, {r[1] for r in early})
    if args.unit == "turn":
        for dim in ("total", "week", "account", "harness", "account_history"):
            for counts in results[dim].values():
                counts["user_turns"] = counts.pop("sessions")
    results["duplicate_sessions" if args.unit == "session" else "duplicate_turns"] = (
        duplicates
    )
    save(args.evidence / "evaluation.json", results)


if __name__ == "__main__":
    main()
