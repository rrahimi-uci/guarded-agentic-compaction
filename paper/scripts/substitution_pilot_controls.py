"""Interleave native tool-receipt controls and parallel reruns on development groups."""

from __future__ import annotations

import argparse
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

import substitution_pilot_agent as agent
from pypi_provenance_pilot import read
from substitution_pilot_program import run_prefix


def evaluate(domain, directory, client):
    cases = agent.cases(directory, domain)[40:]
    spec = read(directory / "spec-program.json")["program"]
    matched = read(directory / "matched-program.json")["program"]
    proposals = read(directory / "compiler-sequential.json")["proposals"]
    if len(proposals) != 1:
        raise ValueError("Expected exactly one frozen proposal for this development control")
    candidate = {r["id"]: r for r in proposals[0]["probes"]}

    def run(pair):
        key, case = pair
        prefixes = {"parallel_repeat": None, "native_spec": run_prefix(domain, case, spec)}
        if matched != spec:
            prefixes["native_matched"] = run_prefix(domain, case, matched)
        probe = candidate[key]
        forced = probe["reads"], probe["executed"]
        if forced != prefixes["native_spec"]:
            prefixes["native_forced"] = forced
        names = sorted(prefixes)
        random.Random(f"substitution-native-control-v1/{domain}/{key}").shuffle(names)
        for name in names:
            prefix = prefixes[name]
            run = agent.run_case(client, agent.MODEL, directory, domain, key, case,
                                 arm=name, prefix=prefix[0] if prefix and prefix[1] else None, native=True)
            if run.get("http_status") in {400, 401, 403, 404, 429}:
                raise ValueError(f"{name} failed provider preflight: {run['status']}")
    # Check a complete block before issuing concurrent calls.
    run(cases[0])
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run, cases[1:]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("domain", choices=("pypi", "github"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--env-file", type=Path, required=True)
    args = parser.parse_args()
    load_dotenv(args.env_file)
    evaluate(args.domain, args.directory, OpenAI(timeout=75, max_retries=0))
