from datetime import timedelta

import pytest

from prospective_receipts import balanced_orders
from prospective_status import (
    REPOS,
    calibrate,
    history_path,
    measurements,
    state_at,
    timestamp,
)
from prospective_substitution_analysis import (
    policy_result,
    repeat_effect,
    status_summary,
)
from prospective_receipt_replication import parse_answer, receipts


def test_all_rotations_balance_positions():
    orders = balanced_orders(150)
    assert len(set(orders)) == 6
    assert all(orders.count(order) == 25 for order in set(orders))
    assert len(set(orders[:6])) == 6


def test_reopened_snapshot_and_merge_boundary():
    start = timestamp("2026-01-01T00:00:00Z")
    h = {
        "mergedAt": "2026-01-05T00:00:00Z",
        "timelineItems": {
            "nodes": [
                {"__typename": "ClosedEvent", "createdAt": "2026-01-02T00:00:00Z"},
                {"__typename": "ReopenedEvent", "createdAt": "2026-01-03T00:00:00Z"},
            ]
        },
    }
    assert [state_at(h, start + timedelta(days=d)) for d in range(5)] == [
        "OPEN",
        "CLOSED",
        "OPEN",
        "OPEN",
        "MERGED",
    ]


def test_low_support_and_empty_cells_refuse():
    rows = [{"repo": REPOS[0], "loss": {"1": False, "7": True}} for _ in range(200)]
    c = calibrate(rows)
    assert c[REPOS[0] + "@1d"]["admit"]
    assert not c[REPOS[0] + "@7d"]["admit"]
    assert c[REPOS[0] + "@30d"]["upper"] == 1
    assert not c[REPOS[1] + "@1d"]["admit"]


def test_metrics_use_all_eligible_queries_and_count_dispatched_harm_separately():
    rows = [
        {
            "repo": REPOS[0],
            "created": "2026-01-01T00:00:00Z",
            "loss": {"1": True, "30": False},
        },
        {"repo": REPOS[0], "created": "2026-01-02T00:00:00Z", "loss": {"1": False}},
    ]
    r = policy_result(rows, {REPOS[0] + "@1d"}, False)
    assert (r["queries"], r["served"], r["wrong"]) == (3, 2, 1)
    assert r["rates"] == [2 / 3, 1 / 3, 1 / 2]
    assert policy_result(rows, set(), False)["rates"] == [0.0, 0.0, None]


def test_same_twice_is_a_tie_in_paired_test():
    rows = [{"arms": {"text": {"repeated": True}, "native": {"repeated": True}}}]
    result = repeat_effect(rows)
    assert result["difference"] == 0 and result["p"] == 1


def test_provider_native_results_retain_tool_identity_and_arguments():
    pair = receipts([{"tool": "lookup", "args": {"id": 2}, "out": {"state": "OPEN"}}])
    use, result = pair[0]["content"][0], pair[1]["content"][0]
    assert (
        use["id"] == result["tool_use_id"]
        and use["name"] == "lookup"
        and use["input"] == {"id": 2}
    )
    assert parse_answer('```json\n{"a":1}\n```') == {"a": 1}


def test_cross_split_author_leak_is_rejected():
    row = {"repo": REPOS[0], "author": "same", "loss": {}}
    with pytest.raises(ValueError, match="author"):
        status_summary([row], [row], calibrate([row]))


@pytest.mark.parametrize(
    "count, next_page, excluded",
    [
        (1, False, None),
        (2, False, "incomplete_history"),
        (1, True, "incomplete_history"),
    ],
)
def test_filtered_timeline_completeness(tmp_path, count, next_page, excluded):
    from pypi_provenance_pilot import save

    row = {
        "repo": REPOS[0],
        "number": 8,
        "created": "2025-01-01T00:00:00Z",
        "author": "one",
    }
    history = {
        "createdAt": row["created"],
        "mergedAt": None,
        "state": "CLOSED",
        "timelineItems": {
            "totalCount": 35,
            "filteredCount": count,
            "pageInfo": {"hasNextPage": next_page},
            "nodes": [
                {"__typename": "ClosedEvent", "createdAt": "2025-01-03T00:00:00Z"}
            ],
        },
    }
    save(history_path(tmp_path / "test", row), history)
    result = measurements(tmp_path, [row], "test")[0]
    assert result["excluded"] == excluded
    if excluded is None:
        assert result["loss"] == {"1": True}
