"""Fetch only the sealed development sample from the pinned dataset."""
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REV = "581eba39d0bfd2d397eded6cd7cbe3303255521a"
BASE = f"https://huggingface.co/datasets/anon-ops/ops-lite/resolve/{REV}"
SIGNALS = ("traces", "logs", "metrics", "metrics_sum", "metrics_histogram")
TABLES = [f"{phase}_{signal}" for phase in ("normal", "abnormal") for signal in SIGNALS]
HERE = Path(__file__).resolve().parent


def download(name, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_suffix(".part")
    subprocess.run(["curl", "-fsSL", "--retry", "4", "--max-time", "150",
                    f"{BASE}/{name}", "-o", str(tmp)], check=True)
    tmp.replace(destination)


def acquire(root):
    manifest = root / "manifest.jsonl"
    download("manifest.jsonl", manifest)
    rows = [json.loads(line) for line in manifest.read_text().splitlines()]
    cohort = []
    for system in ("hs", "otel-demo", "ts"):
        ids = [row["name"] for row in rows if row["system"] == system]
        ids.sort(key=lambda name: hashlib.sha256(("gac-openrca-dev-v1/" + name).encode()).digest())
        cohort.extend({"system": system, "name": name, "split": "train" if i < 7 else "dev"}
                      for i, name in enumerate(ids[:10]))
    seal = json.loads((HERE / "cohort.json").read_text()) if (HERE / "cohort.json").exists() else None
    if seal is not None and cohort != seal:
        raise ValueError("Cohort differs from recorded sample")
    (root / "cohort.json").write_text(json.dumps(cohort, indent=2) + "\n")
    files = [(f"cases/{r['name']}/{t}.parquet", root / "inputs" / r["name"] / f"{t}.parquet")
             for r in cohort for t in TABLES]
    files += [(f"cases/{r['name']}/label.json", root / "grades" / (r["name"] + ".json")) for r in cohort]
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda pair: download(*pair), files))


if __name__ == "__main__":
    acquire(Path(sys.argv[1]))
