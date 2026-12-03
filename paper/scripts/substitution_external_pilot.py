"""Test whether a compiled read-only opening transfers to previously unseen repositories."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import prefix_census as census
from benchmarks.external import trajectories as traj
from guarded_agentic_compaction.evaluation.splits import Splits
from guarded_agentic_compaction.grc.compile import GrcConfig, compile_grc
from pypi_provenance_pilot import digest, save

VIEW = "str_replace_editor.view"


def replay(path, out):
    catalog = census.load_catalog(census.CORPORA["openhands"]["catalog"])
    spec = census.CORPORA["openhands"]
    manifest = traj.census_manifest("openhands", revision=spec["revision"], catalog_version=catalog.catalog_version,
                                   tools=spec["tools"], scaffold=spec["scaffold"], entry_contract=spec["entry_contract"])
    pools = {"development": {}, "reserved": {}}
    for record in traj.iter_openhands(path):
        calls = [c.tool for turn in record.turns for c in turn.calls][:3]
        if calls != [VIEW] * 3:
            continue
        repo = record.attributes["repo"]
        bucket = "reserved" if int(digest(repo.encode())[:8], 16) % 4 == 0 else "development"
        if record.group_id in pools[bucket]:
            continue
        # Keep only the context needed for a verified three-read prefix. No upstream command runs.
        episode = traj.build_episode(record, manifest, tools=spec["tools"], max_calls=3,
                                     barrier=lambda tool: tool != VIEW)
        pools[bucket][record.group_id] = (repo, episode)
    groups = sorted(pools["development"], key=lambda k: digest(k.encode()))
    reserved = sorted(pools["reserved"], key=lambda k: digest(k.encode()))
    ids = [groups[:40], groups[40:60], groups[60:120]]
    episodes = [pools["development"][k][1] for part in ids for k in part]
    config = GrcConfig(entry_schema=("inputs",), partition_by=(), w_min=3, w_max=3, b_min=2, s_min=5,
                       min_days=1, freeze_one_candidate_before_calibration=True, mode="replay",
                       owner="external-read-only-development")
    result = compile_grc(episodes, catalog, Splits(*(frozenset(part) for part in ids), seed=20261203),
                         manifest, config)
    proposals = [c.synthesis.program for c in result.candidates if c.synthesis and c.synthesis.program]
    report = {"source_revision": spec["revision"], "source_sha256": sha256_file(path),
              "scope": "First three observed calls are editor views, one trace per task. This screen precedes grounding.",
              "distinct_groups": {name: len(v) for name, v in pools.items()},
              "repositories": {name: len({r for r, _ in v.values()}) for name, v in pools.items()},
              "train_dev_calibration": list(map(len, ids)), "compiler": result.report(),
              "programs": [p.to_dict() for p in proposals], "reserved_replay": []}
    if proposals:
        from guarded_agentic_compaction.runtime.facade import Recording, ToolFacade
        from guarded_agentic_compaction.runtime.interp import run_program
        from guarded_agentic_compaction.schema.traces import EventKind
        for p in proposals:
            counts = Counter()
            for key in reserved:
                episode = pools["reserved"][key][1]
                recorded = Recording()
                results_by_call = {e.call_id: e for e in episode.events if e.kind == EventKind.TOOL_RESULT}
                for call in episode.tool_calls():
                    if call.call_id in results_by_call:
                        recorded.add(call.tool, call.input, results_by_call[call.call_id].output)
                attempt = run_program(p, episode.entry_state, ToolFacade(catalog, recording=recorded))
                counts["observable_complete" if attempt.ok else "incomplete_or_unobserved"] += 1
            report["reserved_replay"].append(dict(counts))
    save(out, report)


def sha256_file(path):
    import hashlib
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parquet", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    replay(args.parquet, args.out)
