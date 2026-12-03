"""Measure a synthesized prefix on development records before prospective certification."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

import substitution_pilot_agent as agent
from pypi_provenance_pilot import read


def evaluate(domain, directory, client):
    proposals = read(directory / "compiler-sequential.json")["proposals"]
    if len(proposals) != 1:
        raise ValueError("Expected one selected development proposal from sequential discovery")
    observations = {r["id"]: r for r in proposals[0]["probes"]}
    def run(pair):
        key, case = pair
        probe = observations.get(key, {})
        prefix = probe.get("reads") if probe.get("executed") else None
        return agent.run_case(client, agent.MODEL, directory, domain, key, case, arm="forced", prefix=prefix)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run, agent.cases(directory, domain)[40:]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("domain", choices=("pypi", "github"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--env-file", type=Path, required=True)
    args = parser.parse_args()
    load_dotenv(args.env_file)
    evaluate(args.domain, args.directory, OpenAI(timeout=75, max_retries=0))
