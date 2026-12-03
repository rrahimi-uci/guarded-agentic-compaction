"""Recompute paired policy savings and the registered source matrix from retained groups."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from scipy.stats import beta, binom


def upper(losses, groups, error):
    return 1.0 if groups == losses else float(beta.ppf(1 - error, losses + 1, groups - losses))


def load(path):
    return json.loads(path.read_text())


def compare(pairs):
    completed = [(a, b) for a, b in pairs if not a["failed"] and not b["failed"]]
    reference_cost = sum(b["cost_usd"] for _, b in completed)
    return {"groups": len(pairs), "completed_cost_pairs": len(completed),
            "policy_met": sum(a["contract_met"] for a, _ in pairs),
            "reference_met": sum(b["contract_met"] for _, b in pairs),
            "losses": sum(b["contract_met"] and not a["contract_met"] for a, b in pairs),
            "gains": sum(a["contract_met"] and not b["contract_met"] for a, b in pairs),
            "cost_saving": 1 - sum(a["cost_usd"] for a, _ in completed) / reference_cost if reference_cost else None}


def analyse(root):
    paired = root / "source_neutral_paired"
    preflight = load(paired / "preflight.json")["repositories"]
    cells = {}
    policies = {name: [] for name in ("always_compiled_vs_parallel", "sequential_fallback_vs_sequential",
                                      "sequential_fallback_vs_parallel", "parallel_fallback_vs_parallel")}
    for folder in sorted(paired.glob("*/groups.json")):
        rows = load(folder)
        repo = rows[0]["repo"]
        history = load(root / "multirepo_end_to_end" / folder.parent.name / "calibration_groups.json")
        if {r["number"] for r in history} & {r["record_number"] for r in rows}:
            raise ValueError(f"Prior record reused in {repo}")
        old_misses = sum(not r["arms"]["compiled"]["contract_met"] for r in history)
        admit = upper(old_misses, len(history), .1 / 11) <= .05
        aliases = preflight[repo]["aliases"]
        for arm in ("compiled", "manual", "model_a", "model_b"):
            executed = aliases.get(arm, arm)
            pairs = [(r["arms"][executed], r["arms"]["baseline"]) for r in rows]
            if any(arm in r["arms"] and r["arms"][arm] != r["arms"][executed] for r in rows):
                raise ValueError(f"Inconsistent alias {arm} in {repo}")
            dispatched = [(a, b) for a, b in pairs if a["dispatched"]]
            k = sum(b["contract_met"] and not a["contract_met"] for a, b in dispatched)
            cells[(repo, arm)] = {"repository": repo, "source": arm, "executed_as": executed,
                                  "n": len(dispatched), "k": k}
        for r in rows:
            a = r["arms"]
            policies["always_compiled_vs_parallel"].append((a["compiled"], a["parallel"]))
            for fallback, ref, name in (("baseline", "baseline", "sequential_fallback_vs_sequential"),
                                        ("baseline", "parallel", "sequential_fallback_vs_parallel"),
                                        ("parallel", "parallel", "parallel_fallback_vs_parallel")):
                policies[name].append((a["compiled"] if admit else a[fallback], a[ref]))
    if len(cells) != 28:
        raise ValueError(f"Registered 7 × 4 matrix incomplete: {len(cells)} cells")
    for cell in cells.values():
        cell["upper_simultaneous"] = upper(cell["k"], cell["n"], .1 / len(cells))
        cell["admit_simultaneous"] = cell["upper_simultaneous"] <= .05
    issue = load(root / "issue_type_end_to_end/groups.json")
    attempted = [r for r in issue if r["arms"]["compiled"]["eligible"]]
    committed = [r for r in attempted if r["arms"]["compiled"]["dispatched"]]
    def paired_bound(rows):
        k = sum(not r["arms"]["compiled"]["contract_met"] and r["arms"]["baseline"]["contract_met"] for r in rows)
        return {"k": k, "n": len(rows), "upper": upper(k, len(rows), .1 / 11)}
    return {"matrix": list(cells.values()), "policies": {k: compare(v) for k, v in policies.items()},
            "issue_type": {"attempt": paired_bound(attempted), "commit": paired_bound(committed)},
            "boundary_power_n200_k5": float(binom.cdf(5, 200, .05))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyse(args.results), sort_keys=True, indent=2))
