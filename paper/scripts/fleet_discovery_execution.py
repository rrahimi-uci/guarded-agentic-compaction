"""Reprice retained public development episodes on the same incoming records."""

import argparse
import json
import math
from pathlib import Path

import numpy as np


def summarize(data):
    rows = [r for r in data["rows"] if r["split"] != "train"]
    methods = ["parallel_repeat", "native_spec", "native_matched", "native_forced"]
    outputs = {}
    for method in methods:
        arms = [r["arms"][r["aliases"].get(method, method)] for r in rows]
        outputs[method] = {
            "incoming": len(arms),
            "met": sum(a["met"] for a in arms),
            "requests": sum(a["requests"] for a in arms),
            "price_card_usd_per_1000": 1000 * math.fsum(a["usd"] for a in arms) / len(arms),
        }
    differences = []
    shared = losses = gains = 0
    for row in rows:

        def resolve(method):
            return row["aliases"].get(method, method)

        f, m = resolve("native_forced"), resolve("native_matched")
        shared += f == m
        compiler, writer = row["arms"][f], row["arms"][m]
        differences.append(1000 * (compiler["usd"] - writer["usd"]))
        losses += writer["met"] and not compiler["met"]
        gains += compiler["met"] and not writer["met"]
    draws = (
        np.random.default_rng(20261203)
        .choice(differences, size=(10000, len(rows)))
        .mean(axis=1)
    )
    return {
        "arms": outputs,
        "compiler_minus_trace_writer_usd_per_1000": float(np.mean(differences)),
        "exploratory_paired_ci95": np.quantile(draws, [0.025, 0.975]).tolist(),
        "same_recorded_execution": shared,
        "compiler_only_losses": losses,
        "compiler_only_gains": gains,
        "trace_writer_setup_usd": data["writers"]["matched"]["usage"]["estimated_usd"],
        "admitted_compiler_artifacts": {
            source: len(v["artifacts"]) for source, v in data["compiler"].items()
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("development_results", type=Path)
    directory = parser.parse_args().development_results
    result = {
        domain: summarize(json.loads((directory / f"{domain}.json").read_text()))
        for domain in ("github", "pypi")
    }
    print(json.dumps(result, sort_keys=True, indent=2))
