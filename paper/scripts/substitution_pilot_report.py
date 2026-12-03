"""Build compact per-group evidence and recompute paired development summaries."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from pypi_provenance_pilot import digest, read, save
import substitution_pilot_agent as agent
from substitution_pilot_program import run_prefix

ARMS = ("sequential", "parallel", "spec", "matched", "forced", "parallel_repeat",
        "native_spec", "native_matched", "native_forced")


def compact(row):
    costs = row["costs"]
    return {"met": row["contract_met"], "status": row["status"], "requests": len(costs),
            "input": sum(t["input"] for t in costs), "cached": sum(t["cached"] for t in costs),
            "output": sum(t["output"] for t in costs), "usd": sum(t["estimated_usd"] for t in costs),
            "model_tool_calls": sum(map(len, row["turns"]))}


def export(root, out):
    out.mkdir(parents=True, exist_ok=True)
    for domain in ("github", "pypi"):
        directory = root / domain
        programs = {a: read(directory / f"{a}-program.json") for a in ("spec", "matched")}
        candidates = {s: read(directory / f"compiler-{s}.json") for s in ("sequential", "parallel")}
        rows = []
        for i, (key, case) in enumerate(agent.cases(directory, domain)):
            arms = {}
            aliases = {}
            for arm in ARMS:
                path = directory / arm / f"{key}.json"
                if path.exists():
                    arms[arm] = compact(read(path))
            if not {"parallel", "sequential"} <= arms.keys():
                raise ValueError(f"Incomplete discovery for {domain}/{key}")
            evidence = {"id": key, "case_sha256": digest(json.dumps(case,sort_keys=True).encode()),
                        "split": "train" if i < 40 else ("dev" if i < 60 else "calibration_diagnostic"),
                        "arms": arms, "aliases": aliases}
            if i >= 40:
                spec = run_prefix(domain, case, programs["spec"]["program"])
                matched = run_prefix(domain, case, programs["matched"]["program"])
                probe = next(p for p in candidates["sequential"]["proposals"][0]["probes"] if p["id"] == key)
                evidence["committed"] = {"spec": spec[1], "matched": matched[1], "forced": probe["executed"]}
                for other, identical in (("matched", matched == spec), ("forced", (probe["reads"], probe["executed"]) == spec)):
                    for prefix in ("", "native_"):
                        name = prefix + other
                        if name not in arms and identical:
                            aliases[name] = prefix + "spec"
                for arm in ARMS:
                    if arm not in arms and arm not in aliases:
                        raise ValueError(f"Missing comparison {domain}/{key}/{arm}")
            rows.append(evidence)
        for result in candidates.values():
            for proposal in result["proposals"]:
                proposal.pop("probes")
        clean_programs = {k: {name: v[name] for name in ("model","prompt_sha256","program","usage","valid")}
                          for k,v in programs.items()}
        save(out / f"{domain}.json", {"writers": clean_programs, "compiler": candidates, "rows": rows})
    save(out / "openhands.json", read(root / "openhands.json"))
    save(out / "retained.json", read(root / "retained.json"))


def summarize(evidence):
    rows = evidence["rows"]
    result = {"groups": len(rows),
              "provider_episodes": sum(1 for r in rows for a in r["arms"].values() if a["requests"]),
              "requests": sum(a["requests"] for r in rows for a in r["arms"].values()),
              "writer_usd": sum(w["usage"]["estimated_usd"] for w in evidence["writers"].values()),
              "agent_usd": sum(a["usd"] for r in rows for a in r["arms"].values()),
              "discovery_status": dict(Counter(r["arms"]["parallel"]["status"] for r in rows)),
              "comparisons": {}}
    for arm in ("spec","matched","forced","native_spec","native_matched","native_forced","parallel_repeat"):
        ref = "parallel_repeat" if arm.startswith("native_") else "parallel"
        cases = [r for r in rows if r["split"] != "train"]
        pairs = [(r["arms"][r["aliases"].get(arm,arm)],r["arms"][ref]) for r in cases]
        # Separate quality over every planned group from complete-pair provider cost.
        valid = [(a,b) for a,b in pairs if a["status"] == b["status"] == "completed"]
        costs = np.asarray([[a["usd"], b["usd"]] for a,b in valid])
        samples = np.random.default_rng(20261203).integers(len(costs), size=(10000,len(costs)))
        sums = costs[samples].sum(axis=1)
        result["comparisons"][arm] = {
            "ref": ref, "groups": len(pairs), "completed_pairs": len(costs),
            "met": sum(a["met"] for a,b in pairs), "reference_met": sum(b["met"] for a,b in pairs),
            "losses": sum(b["met"] and not a["met"] for a,b in pairs),
            "gains": sum(a["met"] and not b["met"] for a,b in pairs),
            "savings": 1-costs[:,0].sum()/costs[:,1].sum(),
            "exploratory_ci95": np.quantile(1-sums[:,0]/sums[:,1], [.025,.975]).tolist(),
            "repeat_calls": sum(a["model_tool_calls"] for a,b in valid),
            "agent_requests": sum(a["requests"] for a,b in valid)}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--from-runs", type=Path)
    args = parser.parse_args()
    if args.from_runs:
        export(args.from_runs, args.evidence)
    print(json.dumps({d:summarize(read(args.evidence/f"{d}.json")) for d in ("pypi","github")}, indent=2))
