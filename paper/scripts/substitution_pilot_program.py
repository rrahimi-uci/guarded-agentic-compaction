"""Compare a specification-only writer with a writer given discovery traces."""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

import substitution_pilot_agent as agent
from guarded_agentic_compaction.grc.dsl import Op, TypeMismatch, apply_chain
from pypi_provenance_pilot import read, save

FORMAT = """Write one frozen deterministic read-only prefix for use before the first model
request. Return a JSON object with steps, up to three ordered entries with tool and args.
Use the available tool names and their declared arguments. A value is either a literal
integer/string, {"entry":"field"}, or a reference to an earlier step (zero-based)
{"step":0,"path":"field","ops":[...]}. Operations are an optional list of at most two
objects {"name":"filter","params":["field","==",literal]}, {"name":"project","params":["field"]},
{"name":"first","params":[]} or {"name":"last","params":[]}. Select a unique filename for
a scalar argument; if unavailable the engine abstains. Each program tool may be used
once. There are no loops or external calls. Return an empty step list if you abstain.
Programs return the full captured responses to the same agent for continuation."""


def validate(program, domain):
    schemas = {t["name"]: t["parameters"] for t in agent.tools_for(domain)}
    steps = program["steps"]
    if not isinstance(steps, list) or len(steps) > 3:
        raise ValueError("invalid step count")
    seen = set()
    for i, step in enumerate(steps):
        name = step["tool"]
        if name in seen or name not in schemas:
            raise ValueError("repeated or unknown tool")
        seen.add(name)
        if set(step["args"]) != set(schemas[name]["required"]):
            raise ValueError("argument names")
        for binding in step["args"].values():
            if type(binding) in (int, str):
                continue
            if "entry" in binding:
                if binding["entry"] not in ({"project", "version"} if domain == "pypi" else {"record_number"}):
                    raise ValueError("unknown entry")
                continue
            if not 0 <= binding["step"] < i or len(binding.get("ops", [])) > 2:
                raise ValueError("invalid reference")
            for op in binding.get("ops", []):
                if op["name"] not in {"filter", "project", "first", "last"}:
                    raise ValueError("unknown transform")
    return steps


def run_prefix(domain, case, program):
    context = agent.entry(domain, case)
    reads = []
    for step in program["steps"]:
        args = {}
        for name, binding in step["args"].items():
            if type(binding) in (int, str):
                value = binding
            elif "entry" in binding:
                value = context[binding["entry"]]
            else:
                try:
                    value = reads[binding["step"]]["out"][binding["path"]]
                    chain = [Op(o["name"], tuple(o["params"])) for o in binding.get("ops", [])]
                    value = apply_chain(value, chain)
                except (TypeError, ValueError, KeyError, IndexError, TypeMismatch):
                    return reads, False
            if type(value) not in (int, str):
                return reads, False
            args[name] = value
        try:
            out = agent.execute(domain, case, step["tool"], args)
        except (KeyError, ValueError, TypeError):
            return reads, False
        reads.append({"tool": step["tool"], "args": args, "out": out})
        if "error" in out:
            return reads, False
    return reads, bool(reads)


def write(client, domain, directory, mode):
    path = directory / f"{mode}-program.json"
    if path.exists():
        return read(path)
    prompt = agent.PYPI_PROMPT if domain == "pypi" else agent.PR.prompt
    message = prompt + "\n" + json.dumps(agent.tools_for(domain)) + "\n" + FORMAT
    if mode == "matched":
        # The GAC compiler receives the same full training observations, including outputs.
        trace_rows = [read(directory / "parallel" / f"{key}.json")["turns"]
                      for key, _ in agent.cases(directory, domain)[:40]]
        message += "\nDiscovery tool observations:\n" + json.dumps(trace_rows)
    writer = "gpt-5.6-sol"
    response = client.responses.create(model=writer, input=message, store=False,
                                       text={"format": {"type": "json_object"}})
    program = json.loads(response.output_text)
    result = {"model": writer, "prompt_sha256": agent.digest(message.encode()), "program": program,
              "usage": agent.request_cost(response, writer), "valid": False, "raw": response.output_text}
    try:
        validate(program, domain)
        result["valid"] = True
    except (TypeError, KeyError, ValueError) as exc:
        result["parse_error"] = str(exc)
    save(path, result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("domain", choices=("pypi", "github"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("mode", choices=("spec", "matched"))
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    load_dotenv(args.env_file)
    client = OpenAI(timeout=180, max_retries=0)
    written = write(client, args.domain, args.directory, args.mode)
    if args.execute and written["valid"]:
        def evaluate(pair):
            key, case = pair
            records, committed = (run_prefix(args.domain, case, written["program"])
                                  if case.get("status") != "missing_project" else ([], False))
            result = agent.run_case(client, agent.MODEL, args.directory, args.domain, key, case,
                                    arm=args.mode, prefix=records if committed else None)
            return result
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(evaluate, agent.cases(args.directory, args.domain)[40:]))
