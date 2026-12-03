"""Capture a development sample of registry metadata and replay read-only agent tools."""

from __future__ import annotations

import argparse
import hashlib
import heapq
import json
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

SIMPLE = "application/vnd.pypi.simple.v1+json"
SAMPLE_TAG = "substitution-pypi-development-v1"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read(path: Path):
    return json.loads(path.read_text())


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n")
    temp.replace(path)


def http_session():
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=Retry(
        total=3, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504)
    )))
    return session


def fetch(url, *, accept="application/json", optional=False, session=None):
    if session is None:
        with http_session() as managed:
            return fetch(url, accept=accept, optional=optional, session=managed)
    r = session.get(url, headers={"Accept": accept}, timeout=(10, 45))
    if r.status_code != 404 or not optional:
        r.raise_for_status()
    return r.status_code, (r.json() if r.ok else None), digest(r.content)


def capture(name: str, directory: Path, *, session=None) -> None:
    request = partial(fetch, session=session)
    path = directory / "cases" / (name + ".json")
    if path.exists():
        return
    project = quote(name, safe="")
    status, latest, latest_hash = request(f"https://pypi.org/pypi/{project}/json", optional=True)
    if status == 404:
        save(path, {"project": name, "status": "missing_project", "latest_hash": latest_hash})
        return
    version = latest["info"]["version"]
    release_path = f"{project}/{quote(version, safe='')}"
    _, release, release_hash = request(f"https://pypi.org/pypi/{release_path}/json")
    _, simple, index_hash = request(f"https://pypi.org/simple/{project}/", accept=SIMPLE)
    files = [{k: f[k] for k in ("filename", "packagetype", "core-metadata") if k in f}
             for f in release["urls"]]
    names = {f["filename"] for f in files}
    index = [{k: f[k] for k in ("filename", "provenance", "core-metadata") if k in f}
             for f in simple["files"] if f["filename"] in names]
    provenance = {}
    for file in files:
        filename = file["filename"]
        if file["packagetype"] != "sdist":
            continue
        url = f"https://pypi.org/integrity/{release_path}/{quote(filename, safe='')}/provenance"
        status, result, raw_hash = request(url, optional=True)
        provenance[filename] = {
            "http": status, "raw_sha256": raw_hash,
            "publishers": [b["publisher"] for b in result["attestation_bundles"]] if result else [],
        }
    save(path, {"project": name, "version": version, "status": "ok", "files": files,
                "index": index, "provenance": provenance,
                "response_sha256": {"latest": latest_hash, "release": release_hash, "simple": index_hash}})


def snapshot(directory: Path, count: int):
    manifest = directory / "selection.json"
    if manifest.exists():
        selected = read(manifest)
        if len(selected["projects"]) != count or selected["tag"] != SAMPLE_TAG:
            raise ValueError("Existing selection has a different design")
    else:
        _, index, raw_hash = fetch("https://pypi.org/simple/", accept=SIMPLE)
        names = {r["name"] for r in index["projects"]}
        selected = {"tag": SAMPLE_TAG, "index_serial": index["meta"]["_last-serial"],
                    "index_sha256": raw_hash,
                    "projects": heapq.nsmallest(count, names, key=lambda n: digest(f"{SAMPLE_TAG}/{n}".encode()))}
        save(manifest, selected)
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(lambda n: capture(n, directory), selected["projects"]))


def expected(case: dict) -> dict:
    """Grade from release type and Integrity response, independently of the candidate's lookup."""
    sources = [f["filename"] for f in case["files"] if f["packagetype"] == "sdist"]
    publications = set()
    for name in sources:
        record = case["provenance"][name]
        for publisher in record["publishers"]:
            publications.add(json.dumps(publisher, sort_keys=True))
    return {"source_files": sorted(sources), "publishers": [json.loads(s) for s in sorted(publications)]}


def execute(case: dict, name: str, args: dict) -> dict:
    if args.get("project") != case["project"] or args.get("version") != case["version"]:
        return {"error": "outside pinned project and release"}
    if name == "release":
        return {"files": case["files"]}
    if name == "index":
        return {"files": case["index"]}
    if name == "provenance":
        item = case["provenance"].get(args.get("filename"))
        if item is None:
            return {"error": "file outside captured source distributions"}
        return {"http": item["http"], "publishers": item["publishers"]}
    return {"error": "unknown tool"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--count", type=int, default=120)
    args = parser.parse_args()
    snapshot(args.directory, args.count)
