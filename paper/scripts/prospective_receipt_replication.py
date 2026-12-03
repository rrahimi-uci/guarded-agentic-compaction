"""Independent provider replication using the Messages API's native tool evidence."""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

import prospective_receipts as study
from demos.live_runtime import MODEL_PRICES
from pypi_provenance_pilot import digest, read, save
from substitution_pilot_program import run_prefix

agent = study.agent
MODEL = "claude-sonnet-5"


def receipts(prefix):
    uses, results = [], []
    for index, obs in enumerate(prefix):
        call_id = f"toolu_local_{index}"
        uses.append(
            {
                "type": "tool_use",
                "id": call_id,
                "name": obs["tool"],
                "input": obs["args"],
            }
        )
        results.append(
            {
                "type": "tool_result",
                "tool_use_id": call_id,
                "content": json.dumps(obs["out"]),
            }
        )
    return [
        {"role": "assistant", "content": uses},
        {"role": "user", "content": results},
    ]


def parse_answer(text):
    value = text.strip()
    if value.startswith("```") and value.endswith("```"):
        value = value.partition("\n")[2][:-3].strip()
    return json.loads(value)


def episode(client, directory, key, case, prefix, name):
    path = directory / name / f"{key}.json"
    identity = digest(json.dumps([MODEL, case, prefix, name], sort_keys=True).encode())
    if path.exists():
        row = read(path)
        if row["identity"] != identity:
            raise ValueError("Changed replication inputs")
        return row
    row = {
        "identity": identity,
        "model": MODEL,
        "status": "turn_limit",
        "contract_met": False,
        "turns": [],
        "costs": [],
    }
    schema = [
        {
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["parameters"],
        }
        for t in agent.tools_for("github")
    ]
    system = (
        agent.PR.prompt
        + " Return a JSON object with record_number, title, outcome and comment_evidence."
    )
    messages = [
        {
            "role": "user",
            "content": "Return JSON for " + json.dumps(agent.entry("github", case)),
        }
    ]
    tools_seen = []
    if name != "parallel" and prefix:
        tools_seen.extend(r["tool"] for r in prefix)
        if name == "native":
            messages.extend(receipts(prefix))
        else:
            messages.append(
                {
                    "role": "user",
                    "content": "Captured read-only tool results: " + json.dumps(prefix),
                }
            )
    start = time.monotonic()
    try:
        for _ in range(6):
            response = client.messages.create(
                model=MODEL,
                system=system,
                messages=messages,
                tools=schema,
                max_tokens=1024,
            )
            u = response.usage
            read_tokens = int(u.cache_read_input_tokens or 0)
            write_tokens = int(u.cache_creation_input_tokens or 0)
            prices = MODEL_PRICES["anthropic/" + MODEL]
            row["costs"].append(
                {
                    "input": u.input_tokens + read_tokens + write_tokens,
                    "cached": read_tokens,
                    "output": u.output_tokens,
                    "estimated_usd": (
                        u.input_tokens * prices.input
                        + read_tokens * prices.cached_input
                        + write_tokens * prices.cache_write
                        + u.output_tokens * prices.output
                    )
                    / 1e6,
                }
            )
            messages.append(
                {
                    "role": "assistant",
                    "content": [
                        b.model_dump(exclude_none=True) for b in response.content
                    ],
                }
            )
            calls = [b for b in response.content if b.type == "tool_use"]
            turn = []
            row["turns"].append(turn)
            if not calls:
                answer = parse_answer(
                    "".join(b.text for b in response.content if b.type == "text")
                )
                row["answer"] = answer
                row["contract_met"] = agent.grade("github", case, answer, tools_seen)
                row["status"] = "completed"
                break
            outputs = []
            for call in calls:
                try:
                    value = agent.execute("github", case, call.name, call.input)
                except (KeyError, ValueError, TypeError):
                    value = {"error": "invalid snapshot arguments"}
                tools_seen.append(call.name)
                turn.append({"tool": call.name, "args": call.input, "out": value})
                outputs.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": call.id,
                        "content": json.dumps(value),
                    }
                )
            messages.append({"role": "user", "content": outputs})
    except Exception as exc:
        row["status"] = type(exc).__name__
        row["http_status"] = getattr(exc, "status_code", None)
    row["wall_seconds"] = time.monotonic() - start
    save(path, row)
    return row


def run(directory, client):
    selection = read(directory / "selection.json")
    program = read(study.EVIDENCE / "github.json")["writers"]["spec"]["program"]

    def block(row):
        case = read(directory / "github" / "cases" / f"{row['id']}.json")
        prefix, ok = run_prefix("github", case, program)
        for name in row["order"]:
            result = episode(
                client,
                directory / "github",
                row["id"],
                case,
                prefix if ok else [],
                name,
            )
            if result.get("http_status") in {400, 401, 403, 404, 429}:
                raise RuntimeError(
                    f"Provider returned {result['http_status']}; stored the outcome"
                )

    block(selection["github"][0])
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(block, selection["github"][1:]))
    save(directory / "github-rows.json", study.compact(directory, selection, "github"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--env-file", type=Path, required=True)
    args = p.parse_args()
    load_dotenv(args.env_file)
    run(args.directory, Anthropic(max_retries=0, timeout=75))
