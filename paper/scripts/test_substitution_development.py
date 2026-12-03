"""Boundary cases that can change the pilot's deployment decision."""

from pathlib import Path

import pytest

import substitution_pilot_agent as agent
from guarded_agentic_compaction.schema.traces import EventKind
from pypi_provenance_pilot import execute, expected
from substitution_pilot_compile import events_for
from substitution_pilot_program import run_prefix, validate
from substitution_retained_analysis import compare, upper


@pytest.fixture
def case():
    return {"project": "example", "version": "1", "files": [
        {"filename": "b.whl", "packagetype": "bdist_wheel", "core-metadata": False},
        {"filename": "a.tar.gz", "packagetype": "sdist", "core-metadata": False}],
        "provenance": {"a.tar.gz": {"http": 200, "publishers": [{"kind": "GitHub", "repository": "a/b"}]}}}


def program(field, value):
    entry = {"project": {"entry": "project"}, "version": {"entry": "version"}}
    return {"steps": [{"tool": "release", "args": entry}, {"tool": "provenance", "args": {**entry,
            "filename": {"step": 0, "path": "files", "ops": [
                {"name": "filter", "params": [field, "==", value]}, {"name": "project", "params": ["filename"]}]}}}]}


def test_semantic_binding_and_proxy_diverge_on_realistic_files(case):
    steps = program("packagetype", "sdist")
    validate(steps, "pypi")
    rows, committed = run_prefix("pypi", case, steps)
    assert committed and rows[-1]["args"]["filename"] == "a.tar.gz"
    assert not run_prefix("pypi", case, program("core-metadata", False))[1]
    case["files"].reverse()
    assert run_prefix("pypi", case, steps)[1]
    assert agent.grade("pypi", case, expected(case), [])


def test_no_source_and_missing_provenance_are_different(case):
    case["provenance"]["a.tar.gz"] = {"http": 404, "publishers": []}
    assert expected(case) == {"source_files": ["a.tar.gz"], "publishers": []}
    wrong = {"project": "example", "version": "1", "filename": "b.whl"}
    assert "error" in execute(case, "provenance", wrong)
    case["files"] = case["files"][:1]
    assert expected(case) == {"source_files": [], "publishers": []}


def test_parallel_calls_share_a_model_boundary():
    c = {"tool": "release", "args": {}, "out": {}}
    events = events_for([[c, c], []])
    assert [v.kind for v in events].count(EventKind.MODEL_REQ) == 2
    assert [v.kind for v in events][2:6] == [EventKind.TOOL_CALL] * 2 + [EventKind.TOOL_RESULT] * 2
    assert len({v.call_id for v in events if v.kind == EventKind.TOOL_CALL}) == 2


def test_timeout_retained_in_quality_and_excluded_from_complete_pair_cost():
    yes = {"contract_met": True, "failed": False, "cost_usd": 2}
    fast = dict(yes, cost_usd=1)
    fail = {"contract_met": False, "failed": True, "cost_usd": 0}
    result = compare([(fast, yes), (fail, yes)])
    assert result["groups"] == 2 and result["completed_cost_pairs"] == 1
    assert result["cost_saving"] == .5 and result["losses"] == 1


def test_issue_type_bound_changes_sides():
    assert upper(3, 200, .1 / 11) < .05 < upper(3, 199, .1 / 11)
