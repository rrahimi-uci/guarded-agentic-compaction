import json

from fleet_discovery import cluster_interval, opening, score, select


def read(name="read", args='{"file":"<str>"}'):
    return {
        "name": name,
        "category": "Read",
        "outcome": "ok",
        "arguments_skeleton": args,
    }


def test_pair_requires_two_separate_tool_steps_and_parsed_read_arguments():
    triggers = {0: "user", 1: "tool"}
    calls = {0: [read()], 1: [read()]}
    sig, reason = opening(triggers, calls)
    assert reason == "eligible" and len(json.loads(sig)) == 2
    assert opening({0: "user", 1: "user"}, calls)[0] is None
    for invalid in [
        [],
        [read(), read()],
        [read(args="<unparsed>")],
        [read("other")],
        [dict(read(), category="Write")],
        [dict(read(), outcome="error")],
    ]:
        assert opening(triggers, {0: [read()], 1: invalid})[0] is None


def test_pooling_three_accounts_and_transfer_to_an_unseen_harness():
    rows = [
        [str(i), str(i), h, "week", "A", 5, "eligible"]
        for i, h in enumerate(["h1", "h1", "h2"])
    ]
    frozen = select(rows)
    assert frozen["pooled"] == ["A"] and frozen["local"] == []
    assert not select([rows[0]] * 100)["pooled"]
    test = [
        ["x", "4", "h3", "later", "A", 12, "eligible"],
        ["y", "4", "h3", "later", None, 1, "missing_second_or_first_request"],
    ]
    result = score(test, frozen, {"0"})
    total = result["total"]["all"]
    assert (total["sessions"], total["requests"], total["only_pooled"]) == (2, 13, 1)
    assert result["account_history"]["new"] == total
    assert result["paired_difference_ci95"] == [0.5, 0.5]


def test_equal_and_per_harness_budgets_and_paired_zero():
    rows = [
        [f"{h}-{s}-{a}", str(a), h, "week", str(s), 3, "eligible"]
        for h in ("b", "a")
        for s in range(12)
        for a in range(3)
    ]
    f = select(rows)
    assert len(f["pooled"]) == len(f["local"]) == 8
    assert all(len(v) == 8 for v in f["per_harness"].values())
    assert cluster_interval(
        {"one": {"only_pooled": 1, "only_local": 1, "sessions": 10}}
    ) == [0, 0]


def test_user_turns_reset_and_do_not_cross_the_next_user_message():
    from fleet_discovery import turn_records

    session = {"session_id": "s", "user_id": "u", "harness": "h"}
    steps = {0: "tool", 1: "user", 2: "user", 3: "tool", 4: "tool"}
    calls = {i: [read()] for i in steps}
    rows = turn_records(session, "week", steps, calls)
    assert [r[0] for r in rows] == ["s:1", "s:2"]
    assert [r[5] for r in rows] == [1, 3]
    assert [r[-1] for r in rows] == ["missing_second_or_first_request", "eligible"]


def test_published_aggregates_reconstruct_from_each_partition():
    from pathlib import Path

    directory = Path(__file__).resolve().parents[1] / "results" / "fleet_discovery"
    for name, unit in [("", "sessions"), ("turns", "user_turns")]:
        r = json.loads((directory / name / "evaluation.json").read_text())
        total = r["total"]["all"]
        for dimension in ["account", "harness", "week", "account_history"]:
            for metric, value in total.items():
                assert sum(row[metric] for row in r[dimension].values()) == value
        account = {
            k: dict(v, sessions=v[unit])
            for k, v in sorted(r["account"].items(), key=lambda p: int(p[0]))
        }
        assert r["paired_difference_ci95"] == cluster_interval(account)
        assert (
            total["pooled"] - total["local"]
            == total["only_pooled"] - total["only_local"]
        )
        assert sum(r["exclusion_counts"].values()) == total[unit]
    p = json.loads((directory / "population.json").read_text())
    assert p["all"]["requests"] == p["weekly_metadata_sums"]["requests.parquet"]
    assert p["all"]["sessions"] == p["weekly_metadata_sums"]["sessions.parquet"]


def test_public_execution_repricing_preserves_shared_controls():
    from pathlib import Path
    from fleet_discovery_execution import summarize

    directory = Path(__file__).resolve().parents[1] / "results"
    report = json.loads(
        (directory / "fleet_discovery/public-execution.json").read_text()
    )
    for domain, recorded in report.items():
        data = json.loads(
            (directory / "substitution_development" / (domain + ".json")).read_text()
        )
        assert summarize(data) == recorded
    assert report["github"]["same_recorded_execution"] == 80
    assert report["pypi"]["same_recorded_execution"] == 0
