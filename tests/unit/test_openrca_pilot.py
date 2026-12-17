import json
import sqlite3
import sys
from pathlib import Path

import pytest

pa = pytest.importorskip("pyarrow")
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "experiments" / "openrca_pilot"))
from acquire import HERE, TABLES
from analyze import answer, compile_openings, embedded_answer, grade, whole_round_openings
from run import database, read
sys.path.pop(0)


def test_balanced_cohort():
    cohort = json.loads((HERE / "cohort.json").read_text())
    assert len({row["name"] for row in cohort}) == 30
    for system in {"hs", "otel-demo", "ts"}:
        splits = [row["split"] for row in cohort if row["system"] == system]
        assert sorted(splits) == ["dev"] * 3 + ["train"] * 7


def test_propagation_direction_and_alternative_faults():
    label = {"faults": [{"service": "a", "role": "required", "also_accept": ["b"]},
                        {"service": "c", "role": "optional"}, {"service": "d", "role": "not_effective"}],
             "service_edges": [["a", "x"]], "process_applicable": True}
    assert grade({"roots": ["b", "c"], "edges": [["x", "a"]]}, label) == {
        "valid_roots": True, "exact_roots": True, "edge_f1": 0}
    assert not grade({"roots": ["a", "d"], "edges": []}, label)["exact_roots"]
    assert grade({"roots": ["a"], "edges": [["a", "x"]]}, label)["edge_f1"] == 1
    assert not grade(answer("no final diagnosis"), label)["exact_roots"]
    assert grade({}, dict(label, process_applicable=False))["edge_f1"] is None


def test_sql_boundary(tmp_path):
    for name in TABLES:
        pq.write_table(pa.table({"value": [3]}), tmp_path / (name + ".parquet"))
    (tmp_path / "label.json").write_text('{"root":"held back"}')
    db = database(tmp_path)
    assert read(db, "query", {"sql": "SELECT value FROM normal_logs"})["rows"] == [[3]]
    assert read(db, "schema", {"table": "normal_logs"})["columns"] == ["value"]
    for sql in ["SELECT * FROM label", "DELETE FROM normal_logs", "ATTACH ':memory:' AS extra",
                "SELECT load_extension('example')", "PRAGMA database_list"]:
        with pytest.raises(sqlite3.Error):
            read(db, "query", {"sql": sql})
    db.close()


def test_extraction_sensitivity():
    reply = 'Diagnosis follows.\n```json\n{"roots":["search"]}\n```'
    assert not answer(reply)
    assert embedded_answer(reply) == {"roots": ["search"]}
    assert not embedded_answer(reply + "\n" + reply)


@pytest.mark.parametrize("batched", [False, True])
def test_real_compiler_distinguishes_two_decisions_from_two_reads(batched):
    cohort = json.loads((HERE / "cohort.json").read_text())
    runs = {}
    for row in cohort:
        calls = [{"name": tool, "arguments": {}, "result": {"rows": [["service", 1]]}}
                 for tool in ("span_summary", "log_summary")]
        batches = [calls, []] if batched else [[calls[0]], [calls[1]], []]
        runs[row["name"]] = {"turns": [
            {"id": f"t{i}", "text": "", "calls": batch} for i, batch in enumerate(batches)
        ]}
    scores = {name: {"exact_roots": False} for name in runs}
    result = compile_openings(runs, cohort, scores)
    assert result["artifacts"] == 0
    assert len(result["candidates"]) == (0 if batched else 1)
    matched = whole_round_openings(runs, cohort)
    if batched:
        assert matched == []
    else:
        assert [(match["train"], match["dev"]) for match in matched] == [(21, 9)]
