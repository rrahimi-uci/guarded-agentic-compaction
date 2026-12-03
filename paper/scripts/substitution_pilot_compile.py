"""Compile captured parallel-agent development traces without serializing parallel calls."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from guarded_agentic_compaction.capture.manifests import build_manifest
from guarded_agentic_compaction.evaluation.splits import Splits
from guarded_agentic_compaction.grc.compile import GrcConfig, compile_grc
from guarded_agentic_compaction.schema.effects import EffectCatalog
from guarded_agentic_compaction.runtime.facade import ToolFacade, FacadeMode
from guarded_agentic_compaction.runtime.interp import run_program
from guarded_agentic_compaction.schema.traces import Episode, EventKind, EventNode, OutcomeLabels, TraceEnvelope

import substitution_pilot_agent as agent
from pypi_provenance_pilot import read, save


def events_for(turns):
    events = []
    for turn_index, turn in enumerate(turns):
        def add(kind, **kwargs):
            index = len(events)
            events.append(EventNode(f"e{index}", kind, index, **kwargs))
        add(EventKind.MODEL_REQ)
        add(EventKind.MODEL_RESP)
        for i, call in enumerate(turn):
            add(EventKind.TOOL_CALL, tool=call["tool"], input=call["args"],
                call_id=f"t{turn_index}c{i}", declared_effect="READ_LOCAL")
        for i, call in enumerate(turn):
            add(EventKind.TOOL_RESULT, tool=call["tool"], output=call["out"], call_id=f"t{turn_index}c{i}")
    return events


def compile_pilot(domain, directory, source="parallel"):
    cases = agent.cases(directory, domain)
    tools = agent.tools_for(domain)
    entry_keys = ("record_number",) if domain == "github" else ("project", "version")
    catalog = EffectCatalog.from_dict({"name": "substitution-pilot-" + domain, "tools": {
        t["name"]: {"effect": "READ_LOCAL", "capabilities": ["speculatable", "replayable", "cacheable", "batchable"],
                    "resource": "development-snapshot", "key": list(t["parameters"]["required"])}
        for t in tools}})
    manifest = build_manifest(commit="substitution-pilot-v1", model=agent.MODEL,
                              prompt=agent.PR.prompt if domain == "github" else agent.PYPI_PROMPT,
                              tools=tools, policy="snapshot-only", guardrails="read-only",
                              catalog=catalog, entry_contract_version="v1")
    parts = [frozenset(str(key) for key, _ in part) for part in (cases[:40], cases[40:60], cases[60:])]
    episodes = []
    statuses = Counter()
    for key, case in cases:
        row = read(directory / source / f"{key}.json")
        statuses[row["status"]] += 1
        if not row["turns"]:
            continue
        group = str(key)
        env = TraceEnvelope(group, group, group, manifest.manifest_id, principal="pilot-runner",
                            day="2026-12-03", external_state_version="frozen-development")
        episodes.append(Episode(env, manifest, agent.entry(domain, case), events_for(row["turns"]),
                                OutcomeLabels(task_success=row["contract_met"])))
    config = GrcConfig(entry_schema=entry_keys, partition_by=(), w_min=2, w_max=3, s_min=5,
                       min_days=1, b_min=2, freeze_one_candidate_before_calibration=True,
                       alpha=0.05, delta=0.10, mode="replay", owner="substitution-development")
    result = compile_grc(episodes, catalog, Splits(train=parts[0], dev=parts[1], calibration=parts[2], seed=20261203),
                         manifest, config)
    proposals = []
    for candidate in result.candidates:
        if not candidate.synthesis or not candidate.synthesis.program:
            continue
        program = candidate.synthesis.program
        probes = []
        for key, case in cases[40:]:
            if case.get("status") == "missing_project":
                continue
            def execute(name, args):
                value = agent.execute(domain, case, name, args)
                if "error" in value:
                    raise ValueError(value["error"])
                return value
            facade = ToolFacade(catalog, mode=FacadeMode.SANDBOX, executor=execute)
            outcome = run_program(program, agent.entry(domain, case), facade)
            probes.append({"id": key, "executed": outcome.ok, "steps_run": outcome.steps_run,
                           "reads": [{"tool": t, "args": a, "out": o}
                                     for (t, a), o in zip(facade.calls, facade.results)]})
        proposals.append({"id": candidate.candidate_id, "program": program.to_dict(), "probes": probes})
    return {"source": source, "proposals": proposals, "groups": len(cases), "traced": len(episodes), "statuses": dict(statuses),
            "split_sizes": list(map(len, parts)), "config_digest": config.digest(),
            "candidates": [c.as_dict() for c in result.candidates],
            "artifacts": [{"name": a.name, "retired": a.gate.retire,
                           "calibration_groups": a.gate.n_calibration_groups,
                           "upper": a.gate.risk_upper_bound, "program": a.program.to_dict() if a.program else None}
                          for a in result.artifacts],
            "mining_report": result.report(), "rejection_by_stage": dict(result.rejection_by_stage)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("domain", choices=("pypi", "github"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--source", choices=("parallel", "sequential"), default="parallel")
    args = parser.parse_args()
    save(args.directory / f"compiler-{args.source}.json", compile_pilot(args.domain, args.directory, args.source))
