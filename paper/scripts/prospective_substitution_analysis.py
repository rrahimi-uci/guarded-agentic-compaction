"""Reconstruct paired receipt effects and later-period policy metrics from compact records."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import beta, binomtest

from prospective_status import (
    AGES,
    REPOS,
    calibrate,
    cell_key,
    measure_history,
    timestamp,
)
from pypi_provenance_pilot import read

SEED = 20261203


def interval(samples):
    return np.quantile(samples, [0.025, 0.975]).tolist()


def repeat_effect(rows):
    if not rows:
        return {"n": 0}
    values = np.array(
        [[r["arms"][a]["repeated"] for a in ("text", "native")] for r in rows],
        dtype=int,
    )
    changes = values[:, 0] - values[:, 1]
    more, fewer = int((changes == 1).sum()), int((changes == -1).sum())
    samples = (
        np.random.default_rng(SEED).choice(changes, (10000, len(rows))).mean(axis=1)
    )
    return {
        "n": len(rows),
        "text": int(values[:, 0].sum()),
        "native": int(values[:, 1].sum()),
        "only_text": more,
        "only_native": fewer,
        "difference": changes.mean(),
        "ci95": interval(samples),
        "p": binomtest(more, more + fewer).pvalue if more + fewer else 1.0,
    }


def receipt_summary(rows, model):
    from demos.live_runtime import MODEL_PRICES

    price = MODEL_PRICES[model]
    summary = {}
    for name in ("parallel", "text", "native"):
        arms = [r["arms"][name] for r in rows]
        latency = [a["latency"] for a in arms if a["status"] == "completed"]
        summary[name] = {
            "successes": sum(a["met"] for a in arms),
            "status": dict(Counter(a["status"] for a in arms)),
            "requests": sum(a["requests"] for a in arms),
            "estimated_usd": sum(a["usd"] for a in arms),
            "mean_latency_s": float(np.mean(latency)) if latency else None,
            "median_latency_s": float(np.median(latency)) if latency else None,
        }
    comparisons = {}
    for ref in ("text", "parallel"):
        pairs = [(r["arms"]["native"], r["arms"][ref]) for r in rows]
        complete = [
            (a, b) for a, b in pairs if a["status"] == b["status"] == "completed"
        ]

        def uncache(a):
            return (a["input"] * price.input + a["output"] * price.output) / 1e6

        if not complete:
            comparisons[ref] = {"completed": 0}
            continue
        charges = np.array(
            [[a["usd"], b["usd"], uncache(a), uncache(b)] for a, b in complete]
        )
        sums = charges[
            np.random.default_rng(SEED).integers(
                len(complete), size=(10000, len(complete))
            )
        ].sum(axis=1)
        costs = charges.sum(axis=0)
        comparisons[ref] = {
            "completed": len(complete),
            "saving": 1 - costs[0] / costs[1],
            "ci95": interval(1 - sums[:, 0] / sums[:, 1]),
            "uncached_saving": 1 - costs[2] / costs[3],
            "quality_losses": sum(b["met"] and not a["met"] for a, b in pairs),
            "quality_gains": sum(a["met"] and not b["met"] for a, b in pairs),
        }
    return {
        "incoming": repeat_effect(rows),
        "committed": repeat_effect([r for r in rows if r["committed"]]),
        "complete_pairs": repeat_effect(
            [
                r
                for r in rows
                if all(
                    r["arms"][a]["status"] == "completed" for a in ("native", "text")
                )
            ]
        ),
        "order": {
            first: repeat_effect(
                [
                    r
                    for r in rows
                    if (r["order"].index("native") < r["order"].index("text")) == first
                ]
            )
            for first in (True, False)
        },
        "arms": summary,
        "native_vs": comparisons,
    }


def policy_result(rows, allowed, boot):
    # Each row contributes all query ages for one author, retaining within-PR dependence.
    units = []
    weeks = {}
    for r in rows:
        outcomes = r["loss"]
        served = [
            wrong
            for age, wrong in outcomes.items()
            if cell_key(r["repo"], age) in allowed
        ]
        v = np.array([len(outcomes), len(served), sum(served)], dtype=int)
        units.append(v)
        week = timestamp(r["created"]).date().isocalendar()[:2]
        weeks[week] = weeks.get(week, np.zeros(3, dtype=int)) + v
    a = np.array(units)

    def calculate(x):
        n, s, k = x
        return [s / n if n else 0.0, k / n if n else 0.0, k / s if s else None]

    total = a.sum(axis=0)
    result = {
        "queries": int(total[0]),
        "served": int(total[1]),
        "wrong": int(total[2]),
        "rates": calculate(total),
    }
    if boot:
        for label, sample in (("pr", a), ("calendar", np.array(list(weeks.values())))):
            rng = np.random.default_rng(SEED)
            blocks = []
            conditional = []
            for _ in range(100):
                idx = rng.integers(len(sample), size=(100, len(sample)))
                draws = sample[idx].sum(axis=1)
                positive = draws[:, 1] > 0
                conditional.extend((draws[positive, 2] / draws[positive, 1]).tolist())
                blocks.append(
                    np.divide(
                        draws[:, 1:],
                        draws[:, [0]],
                        out=np.zeros((100, 2)),
                        where=draws[:, [0]] > 0,
                    )
                )
            result[label + "_conditional_ci95"] = (
                interval(conditional) if conditional else None
            )
            result[label + "_ci95"] = np.quantile(
                np.concatenate(blocks), [0.025, 0.975], axis=0
            ).T.tolist()
    return result


def status_summary(cal, test, frozen):
    if calibrate(cal) != frozen:
        raise ValueError("Frozen rule disagrees with calibration evidence")
    earlier = {r["author"] for r in cal}
    later = {r["author"] for r in test}
    if len(earlier) != len(cal) or len(later) != len(test) or earlier & later:
        raise ValueError("Duplicate or overlapping author")
    cells = {}
    for repo in REPOS:
        for age in AGES:
            key = cell_key(repo, age)
            l = [
                r["loss"][str(age)]
                for r in test
                if r["repo"] == repo and str(age) in r["loss"]
            ]
            cells[key] = {
                "n": len(l),
                "k": sum(l),
                "risk": sum(l) / len(l) if l else None,
                "evaluation_upper_simultaneous": 1.0
                if sum(l) == len(l)
                else float(beta.ppf(1 - 0.1 / 6, sum(l) + 1, len(l) - sum(l))),
            }
    rules = {
        "fresh": set(),
        "stale": set(cells),
        "age7": {cell_key(r, a) for r in REPOS for a in AGES if a >= 7},
        "age30": {cell_key(r, 30) for r in REPOS},
        "plugin": {k for k, v in frozen.items() if v["plugin"]},
        "bounded": {k for k, v in frozen.items() if v["admit"]},
    }
    return {
        "calibration_groups": len(cal),
        "test_groups": len(test),
        "cells": cells,
        "exclusions_cal": dict(Counter(r["excluded"] for r in cal if r["excluded"])),
        "exclusions_test": dict(Counter(r["excluded"] for r in test if r["excluded"])),
        "policies": {
            name: policy_result(test, allowed, True) for name, allowed in rules.items()
        },
    }


def verify_cohorts(directory):
    selection = read(directory / "receipt-selection.json")
    replicate = read(directory / "replication-selection.json")["github"]
    authors = [row["author_id"] for row in selection["github"] + replicate]
    if len(authors) != len(set(authors)):
        raise ValueError("Receipt cohorts overlap")
    for label, expected in (
        ("github", selection["github"]),
        ("pypi", selection["pypi"]),
        ("replication", replicate),
    ):
        rows = read(directory / f"{label}-rows.json")
        if [(r["id"], r["order"]) for r in rows] != [
            (r["id"], r["order"]) for r in expected
        ]:
            raise ValueError(f"Receipt identifiers or arm orders changed in {label}")
    with gzip.open(directory / "status-selection.json.gz", "rb") as file:
        inventory_bytes = file.read()
    expected_digest = (directory / "status-selection.sha256").read_text().strip()
    if hashlib.sha256(inventory_bytes).hexdigest() != expected_digest:
        raise ValueError("Status selection digest mismatch")
    inventory = json.loads(inventory_bytes)
    with gzip.open(directory / "status-histories.json.gz", "rt") as file:
        histories = json.load(file)
    for phase in ("calibration", "evaluation"):
        selected = [
            {k: r[k] for k in ("created", "author", "number", "repo")}
            for r in inventory[phase]
        ]
        if selected != [r["group"] for r in histories[phase]]:
            raise ValueError(f"History groups differ from selection in {phase}")
        measured = [measure_history(r["group"], r["history"]) for r in histories[phase]]
        if measured != read(directory / f"{phase}-rows.json"):
            raise ValueError(f"Status outcomes differ from timelines in {phase}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    d = args.directory
    verify_cohorts(d)
    receipts = {
        label: receipt_summary(read(d / f"{label}-rows.json"), model)
        for label, model in (
            ("github", "gpt-6-luna"),
            ("pypi", "gpt-6-luna"),
            ("replication", "anthropic/claude-sonnet-5"),
        )
    }
    print(
        json.dumps(
            {
                "receipts": receipts,
                "status": status_summary(
                    read(d / "calibration-rows.json"),
                    read(d / "evaluation-rows.json"),
                    read(d / "freeze.json"),
                ),
            },
            indent=2,
        )
    )
