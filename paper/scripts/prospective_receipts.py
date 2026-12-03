"""Randomized comparison of three representations of the same read-only workflow."""

from __future__ import annotations

import argparse
import itertools
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

import pypi_provenance_pilot as registry
import substitution_github_pilot as github
import substitution_pilot_agent as agent
from pypi_provenance_pilot import digest, read, save
from substitution_pilot_program import run_prefix

ARMS = ("parallel", "text", "native")
EVIDENCE = Path(__file__).resolve().parents[1] / "results/substitution_development"


def balanced_orders(n):
    rng = random.Random(20261203)
    orders = []
    while len(orders) < n:
        block = list(itertools.permutations(ARMS))
        rng.shuffle(block)
        orders.extend(block)
    return orders[:n]


def select(directory, inventory_path):
    out = directory / "selection.json"
    if out.exists():
        return read(out)
    inventory = read(inventory_path)["remaining_inventory"]
    if len(inventory) < 150:
        raise ValueError("Insufficient fresh GitHub authors")
    _, simple, index_hash = registry.fetch(
        "https://pypi.org/simple/", accept=registry.SIMPLE
    )
    names = {p["name"] for p in simple["projects"]}
    prior = {r["id"] for r in read(EVIDENCE / "pypi.json")["rows"]}
    prior.update(
        sorted(
            names, key=lambda n: digest(f"icml-plan-dev-only-20261203/{n}".encode())
        )[:64]
    )
    fresh = sorted(
        names - prior,
        key=lambda n: digest(f"receipt-confirmation-20261203/{n}".encode()),
    )[:150]
    selection = {
        "simple_index_serial": simple["meta"]["_last-serial"],
        "index_sha256": index_hash,
        "github": [
            {"id": r["number"], "author_id": r["author_id"], "order": o}
            for r, o in zip(inventory, balanced_orders(150))
        ],
        "pypi": [{"id": n, "order": o} for n, o in zip(fresh, balanced_orders(150))],
    }
    save(out, selection)
    return selection


def acquire(directory, selection, domain):
    dest = directory / domain
    rows = selection[domain]

    def batch(records):
        with registry.http_session() as session:
            for row in records:
                if domain == "github":
                    github.capture(
                        dest, {"number": row["id"], "author_id": row["author_id"]}
                    )
                else:
                    registry.capture(row["id"], dest, session=session)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(batch, [rows[i::4] for i in range(4)]))


def run(directory, selection, domain, client):
    dest = directory / domain
    program = read(EVIDENCE / f"{domain}.json")["writers"]["spec"]["program"]

    def block(row):
        key = row["id"]
        case = read(dest / "cases" / f"{key}.json")
        prefix, committed = (
            run_prefix(domain, case, program)
            if case.get("status") != "missing_project"
            else ([], False)
        )
        for name in row["order"]:
            supplied = prefix if committed and name != "parallel" else None
            result = agent.run_case(
                client,
                agent.MODEL,
                dest,
                domain,
                key,
                case,
                arm=name,
                prefix=supplied,
                native=name == "native",
            )
            if result.get("http_status") in {400, 401, 403, 404, 429}:
                raise RuntimeError(
                    f"Provider {result['http_status']}; observed row retained"
                )

    block(selection[domain][0])
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(block, selection[domain][1:]))


def compact(directory, selection, domain):
    dest = directory / domain
    program = read(EVIDENCE / f"{domain}.json")["writers"]["spec"]["program"]
    rows = []
    for row in selection[domain]:
        key = row["id"]
        case = read(dest / "cases" / f"{key}.json")
        prefix, ok = (
            run_prefix(domain, case, program)
            if case.get("status") != "missing_project"
            else ([], False)
        )

        def signature(call):
            return call["tool"], json.dumps(call["args"], sort_keys=True)

        sigs = {signature(c) for c in prefix} if ok else set()
        arms = {}
        for a in ARMS:
            result = read(dest / a / f"{key}.json")
            calls = [c for turn in result["turns"] for c in turn]
            costs = result["costs"]
            arms[a] = {
                "met": result["contract_met"],
                "status": result["status"],
                "requests": len(costs),
                "repeated": any(signature(c) in sigs for c in calls)
                if a != "parallel"
                else None,
                "usd": sum(v["estimated_usd"] for v in costs),
                "cached": sum(v["cached"] for v in costs),
                "latency": result.get("wall_seconds"),
                "input": sum(v["input"] for v in costs),
                "output": sum(v["output"] for v in costs),
            }
        rows.append(
            {
                "id": key,
                "order": row["order"],
                "committed": ok,
                "arms": arms,
                "case_sha256": digest(json.dumps(case, sort_keys=True).encode()),
            }
        )
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=("select", "acquire", "run", "compact"))
    p.add_argument("directory", type=Path)
    p.add_argument("--inventory", type=Path)
    p.add_argument("--domain", choices=("github", "pypi"))
    p.add_argument("--env-file", type=Path)
    args = p.parse_args()
    selection = select(args.directory, args.inventory)
    if args.phase == "acquire":
        acquire(args.directory, selection, args.domain)
    elif args.phase == "run":
        if args.env_file:
            load_dotenv(args.env_file)
        run(args.directory, selection, args.domain, OpenAI(timeout=75, max_retries=0))
    elif args.phase == "compact":
        save(
            args.directory / f"{args.domain}-rows.json",
            compact(args.directory, selection, args.domain),
        )
