"""Fetch pinned public outcome files. Store grades only, alongside source hashes."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

DIR = Path(__file__).resolve().parent
HF = "5db0c4b69382d160a313d7ceaded915398c63e13"
TAU = "59a200c6d575d595120f1cb70fea53cef0632f6b"


def fetch(url):
    with urlopen(url, timeout=60) as response:
        data = response.read()
    return json.loads(data), hashlib.sha256(data).hexdigest()


def collect():
    repo = "ASSERT-KTH/agentic-evals-artifacts"
    listing, _ = fetch(f"https://huggingface.co/api/datasets/{repo}/revision/{HF}")
    paths = [s["rfilename"] for s in listing["siblings"]]
    sources, outcomes = [], {}
    for domain, config, folder, run_prefix in [
        ("swe", "nano", "nano-agent-Qwen_Qwen3-32B", "run_"),
        ("swe", "r2e", "r2e-gym-Qwen_Qwen3-32B", "traj_qwen32b_run_"),
    ]:
        urls = []
        for r in range(10):
            prefix = f"{folder}/{run_prefix}{r}/"
            match, = [p for p in paths if p.startswith(prefix) and p.endswith(".json")
                      and (config == "nano" or "_swebv_eval_temp_0.6_" in p)]
            urls.append(f"https://huggingface.co/datasets/{repo}/resolve/{HF}/{match}")
        runs = []
        with ThreadPoolExecutor(4) as pool:
            for url, (data, digest) in zip(urls, pool.map(fetch, urls)):
                ids = sorted(data["submitted_ids"])
                categories = ["resolved_ids", "unresolved_ids", "empty_patch_ids", "error_ids", "incomplete_ids"]
                counts = Counter(x for cat in categories for x in data[cat])
                assert len(ids) == len(set(ids)) == data["total_instances"] == 500
                assert counts == Counter(ids), "missing or overlapping outcome classes"
                assert not runs or ids == runs[0][0]
                passed = set(data["resolved_ids"])
                runs.append((ids, [int(i in passed) for i in ids]))
                sources.append({"url": url, "sha256": digest, "counts": {k: len(data[k]) for k in categories}})
        outcomes.setdefault(domain, {})[config] = dict(zip(ids, zip(*(v for _, v in runs))))

    for config, repeats in [("gpt-4o", 4), ("sonnet-35-new", 8)]:
        url = f"https://raw.githubusercontent.com/sierra-research/tau-bench/{TAU}/historical_trajectories/{config}-retail.json"
        rows, digest = fetch(url)
        by_id = {}
        for row in rows:
            trial = row["trial"]
            vals = by_id.setdefault(str(row["task_id"]), {})
            assert trial not in vals and row["reward"] in (0, 1)
            vals[trial] = int(row["reward"])
        assert len(by_id) == 115 and all(set(v) == set(range(repeats)) for v in by_id.values())
        outcomes.setdefault("retail", {})[config] = {i: [v[r] for r in range(repeats)] for i, v in by_id.items()}
        sources.append({"url": url, "sha256": digest, "records": len(rows)})
    for configs in outcomes.values():
        a, b = configs.values()
        assert a.keys() == b.keys()
    (DIR / "grades.json").write_text(json.dumps(outcomes, separators=(",", ":"), sort_keys=True) + "\n")
    (DIR / "sources.json").write_text(json.dumps(sources, indent=2) + "\n")


if __name__ == "__main__":
    collect()
