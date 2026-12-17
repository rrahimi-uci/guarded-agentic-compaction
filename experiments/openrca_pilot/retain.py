"""Retain the completed development runs for provider-free reanalysis."""
import gzip
import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path

from acquire import HERE, REV, TABLES
from analyze import analyze


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def retain(root, destination):
    cohort = json.loads((HERE / "cohort.json").read_text())
    report = analyze(root)
    destination.mkdir(parents=True, exist_ok=True)
    source_hashes = {}
    archive = destination / "runs-and-labels.tar.gz"
    with archive.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w|") as tar:
            for row in cohort:
                name = row["name"]
                for part in ("runs", "grades"):
                    path = Path(part) / (name + ".json")
                    data = (root / path).read_bytes()
                    info = tarfile.TarInfo(path.as_posix())
                    info.size = len(data)
                    tar.addfile(info, io.BytesIO(data))
                for table in TABLES:
                    path = Path("inputs") / name / (table + ".parquet")
                    source_hashes[path.as_posix()] = digest(root / path)
    provenance = {"dataset": REV, "telemetry_sha256": source_hashes,
                  "manifest_sha256": digest(root / "manifest.jsonl"), "archive_sha256": digest(archive)}
    for file, data in [("report.json", report), ("provenance.json", provenance)]:
        (destination / file).write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    retain(Path(sys.argv[1]), Path(sys.argv[2]))
