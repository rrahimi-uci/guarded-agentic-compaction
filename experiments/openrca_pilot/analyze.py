"""Grade retained final answers and mine the observed model/tool boundaries."""
from collections import Counter
import hashlib
import json
import re
from pathlib import Path
import statistics
import sys

from guarded_agentic_compaction.capture.manifests import build_manifest
from guarded_agentic_compaction.evaluation.splits import Splits
from guarded_agentic_compaction.grc.compile import GrcConfig, compile_grc
from guarded_agentic_compaction.schema.effects import EffectCatalog
from guarded_agentic_compaction.schema.traces import Episode, EventKind, EventNode, OutcomeLabels, TraceEnvelope

from acquire import HERE, REV
from run import MODEL, PROMPT, TOOLS


def answer(text):
    text = (text or "").strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.partition("\n")[2][:-3].strip()
    try:
        parsed = json.loads(text)
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def embedded_answer(text):
    """Sensitivity: accept exactly one fenced JSON object surrounded by prose."""
    strict = answer(text)
    if strict:
        return strict
    blocks = re.findall(r"```(?:json)?[ \t]*\n(.*?)```", text or "", flags=re.S | re.I)
    return answer(blocks[0]) if len(blocks) == 1 else {}


def grade(pred, label):
    faults = label["faults"]
    required = [set([f["service"], *f.get("also_accept", [])]) for f in faults if f["role"] == "required"]
    allowed = {s for f in faults if f["role"] in ("required", "optional")
               for s in [f["service"], *f.get("also_accept", [])]}
    roots = pred.get("roots")
    valid = isinstance(roots, list) and all(isinstance(x, str) for x in roots)
    correct = valid and set(roots) <= allowed and all(set(roots) & choices for choices in required)
    edges = pred.get("edges")
    valid_edges = isinstance(edges, list) and all(isinstance(e, list) and len(e) == 2
                        and all(isinstance(s, str) for s in e) for e in edges)
    gold = set(map(tuple, label["service_edges"]))
    edge_f1 = None
    if label["process_applicable"]:
        observed = set(map(tuple, edges)) if valid_edges else set()
        edge_f1 = 2 * len(observed & gold) / (len(observed) + len(gold))
    return {"valid_roots": valid, "exact_roots": bool(correct), "edge_f1": edge_f1}


def compile_openings(runs, cohort, scores):
    specs = {t["function"]["name"]: {"effect": "READ_LOCAL", "key": t["function"]["parameters"]["required"],
             "capabilities": ["speculatable", "replayable", "cacheable"], "resource": "incident"}
             for t in TOOLS}
    # Arbitrary SELECTs can reference SQLite random/time; read-only alone is insufficient for replay.
    specs["query"]["capabilities"] = []
    catalog = EffectCatalog.from_dict({"version": 1, "name": "openrca", "tools": specs})
    manifest = build_manifest(commit=hashlib.sha256((HERE / "run.py").read_bytes()).hexdigest(),
        model=MODEL, prompt=PROMPT, tools=TOOLS, policy="development", guardrails="isolated-readonly-sqlite",
        catalog=catalog, entry_contract_version="incident-v1")
    episodes = []
    for row in cohort:
        name = row["name"]
        events = []

        def add(kind, **fields):
            events.append(EventNode(node_id=f"n{len(events)}", kind=kind, index=len(events), **fields))

        for turn in runs[name]["turns"]:
            rid = turn["id"]
            add(EventKind.MODEL_REQ, request_id=rid)
            add(EventKind.MODEL_RESP, request_id=rid, output={"text": turn["text"]})
            for i, call in enumerate(turn["calls"]):
                fields = {"tool": call["name"], "call_id": f"{rid}-{i}"}
                add(EventKind.TOOL_CALL, input=call["arguments"], **fields)
                add(EventKind.TOOL_RESULT, output=call["result"],
                    status="error" if "error" in call["result"] else "ok", **fields)
        envelope = TraceEnvelope(name, name, name, manifest.manifest_id, principal="pilot",
                                 tenant_partition="openrca", day="2026-12-17", external_state_version=REV + "/" + name)
        episodes.append(Episode(envelope, manifest, {}, events, OutcomeLabels(task_success=scores[name]["exact_roots"])))
    groups = {s: frozenset(r["name"] for r in cohort if r["split"] == s) for s in ("train", "dev")}
    cfg = GrcConfig(w_min=2, w_max=3, b_min=2, s_min=5, min_days=1, synthesize_composites=False,
                    freeze_one_candidate_before_calibration=True, mode="replay", owner="openrca-pilot")
    res = compile_grc(episodes, catalog, Splits(**groups), manifest, cfg, sandbox=None, perturbations=())
    assert not res.artifacts, "No calibration data provided"
    return {"candidates": [c.as_dict() for c in res.candidates], "artifacts": len(res.artifacts),
            "report": res.report(), "rejections": dict(res.rejection_by_stage)}


def whole_round_openings(runs, cohort, include_sql=False):
    """Exact two-round controls; every call in both batches must be represented."""
    tools = {"schema", "log_summary", "span_summary"}
    if include_sql:
        tools.add("query")
    counts = {"train": Counter(), "dev": Counter()}
    for row in cohort:
        turns = runs[row["name"]]["turns"]
        if len(turns) < 2:
            continue
        rounds = []
        for turn in turns[:2]:
            calls = turn["calls"]
            if not calls or any(c["name"] not in tools
                                or "error" in c["result"] for c in calls):
                break
            rounds.append([(c["name"], c["arguments"]) for c in calls])
        if len(rounds) == 2:
            counts[row["split"]][json.dumps(rounds, sort_keys=True)] += 1
    return [{"rounds": json.loads(key), "train": n, "dev": counts["dev"][key]}
            for key, n in counts["train"].most_common()]


def analyze(root):
    cohort = json.loads((HERE / "cohort.json").read_text())
    runs, scores = {}, {}
    signatures = {"train": set(), "dev": set()}
    for row in cohort:
        name = row["name"]
        run = json.loads((root / "runs" / (name + ".json")).read_text())
        assert run["name"] == name
        runs[name] = run
        turns = run["turns"]
        calls = [call for t in turns for call in t["calls"]]
        label = json.loads((root / "grades" / (name + ".json")).read_text())
        assert label["case"] == name
        signature = tuple(sorted((f["service"], f["chaos_type"]) for f in label["faults"]
                                 if f["role"] == "required"))
        signatures[row["split"]].add((row["system"], signature))
        score = grade(answer(turns[-1]["text"]), label)
        tolerant = grade(embedded_answer(turns[-1]["text"]), label)
        score["embedded_json"] = tolerant
        scores[name] = dict(score, system=row["system"], split=row["split"], turns=len(turns),
                            calls=len(calls),
                            input_tokens=sum(t["usage"]["prompt_tokens"] for t in turns),
                            output_tokens=sum(t["usage"]["completion_tokens"] for t in turns),
                            errors=sum("error" in c["result"] for c in calls),
                            first_batch=[c["name"] for c in turns[0]["calls"]],
                            batched=any(len(t["calls"]) > 1 for t in turns),
                            tool_rounds=sum(bool(t["calls"]) for t in turns))
    groups = {}
    for system in ["hs", "otel-demo", "ts", "all"]:
        subset = [s for s in scores.values() if s["system"] == system or system == "all"]
        edges = [s["edge_f1"] for s in subset if s["edge_f1"] is not None]
        groups[system] = {"n": len(subset), "exact": sum(s["exact_roots"] for s in subset),
            "valid_roots": sum(s["valid_roots"] for s in subset), "n_edge": len(edges),
            "mean_edge_f1": statistics.mean(edges) if edges else None,
            **{key: sum(s[key] for s in subset) for key in ["turns", "calls", "errors", "batched", "input_tokens", "output_tokens"]}}
        tolerant = [s["embedded_json"] for s in subset]
        edge_scores = [s["edge_f1"] for s in tolerant if s["edge_f1"] is not None]
        groups[system]["embedded_json"] = {
            "valid": sum(s["valid_roots"] for s in tolerant),
            "exact": sum(s["exact_roots"] for s in tolerant),
            "mean_edge_f1": statistics.mean(edge_scores) if edge_scores else None}
    signature_counts = {"train": len(signatures["train"]), "dev": len(signatures["dev"]),
                        "shared": len(signatures["train"] & signatures["dev"]),
                        "union": len(signatures["train"] | signatures["dev"])}
    return {"fault_signature_counts": signature_counts, "by_system": groups, "scores": scores, "gac": compile_openings(runs, cohort, scores),
            "complete_two_round_openings": whole_round_openings(runs, cohort),
            "two_round_literals_including_successful_sql": whole_round_openings(runs, cohort, include_sql=True),
            "opening_batches": dict(Counter(" + ".join(s["first_batch"]) for s in scores.values()))}


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1])), indent=2, sort_keys=True))
