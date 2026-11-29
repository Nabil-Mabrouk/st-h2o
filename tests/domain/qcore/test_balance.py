"""Brique `balance` : cas B1 à B5 (qcore 8.2)."""

import pytest

from app.domain.qcore.balance import BFlow, solve_balance


def codes(sol):
    return [d.code for d in sol.diagnostics]


def test_b1_chain():
    sol = solve_balance(
        ["A", "B"],
        [
            BFlow("s", "S", "A", 10.0),
            BFlow("ab", "A", "B", None, closure_of="A"),
            BFlow("bx", "B", "X", 3.0),
            BFlow("by", "B", "Y", None, closure_of="B"),
        ],
    )
    assert sol.ok, sol.diagnostics
    assert sol.rates["ab"] == pytest.approx(10.0)
    assert sol.rates["by"] == pytest.approx(7.0)
    assert all(c.passed for c in sol.checks)
    assert {c.name for c in sol.checks} == {"balance:node:A", "balance:node:B", "balance:global"}


def test_b2_deficit():
    sol = solve_balance(
        ["A"],
        [BFlow("s", "S", "A", 2.0), BFlow("x", "A", "X", 5.0), BFlow("y", "A", "Y", None, closure_of="A")],
    )
    assert not sol.ok
    (d,) = sol.diagnostics
    assert d.code == "NEGATIVE_CLOSURE" and d.blocks == "inconsistent"
    assert d.data["node"] == "A"
    assert d.data["value"] == pytest.approx(-3.0)
    assert d.data["sense"] == "deficit"


def test_b2_excess_on_inflow_closure():
    sol = solve_balance(
        ["A"],
        [BFlow("s", "S", "A", 8.0), BFlow("x", "A", "X", 5.0), BFlow("in", "W", "A", None, closure_of="A")],
    )
    (d,) = sol.diagnostics
    assert d.code == "NEGATIVE_CLOSURE" and d.data["sense"] == "excess"
    assert d.data["value"] == pytest.approx(-3.0)


def test_b3_closed_loop_is_singular():
    sol = solve_balance(
        ["A", "B"],
        [BFlow("ab", "A", "B", None, closure_of="A"), BFlow("ba", "B", "A", None, closure_of="B")],
    )
    assert not sol.ok
    (d,) = sol.diagnostics
    assert d.code == "SINGULAR_BALANCE" and d.blocks == "no_solution"
    assert set(d.data["nodes"]) == {"A", "B"}


def test_b4_missing_and_duplicate_reported_together():
    sol = solve_balance(
        ["A", "B"],
        [
            BFlow("s", "S", "A", 1.0),
            BFlow("a1", "A", "X", None, closure_of="A"),
            BFlow("a2", "A", "Y", None, closure_of="A"),
            BFlow("b", "S", "B", 1.0),
        ],
    )
    assert sorted(codes(sol)) == ["CLOSURE_DUPLICATE", "CLOSURE_MISSING"]
    assert not sol.ok


def test_b5_parallel_flows_add_up():
    sol = solve_balance(
        ["A"],
        [BFlow("s1", "S", "A", 1.0), BFlow("s2", "S", "A", 2.0), BFlow("x", "A", "X", None, closure_of="A")],
    )
    assert sol.ok
    assert sol.rates["x"] == pytest.approx(3.0)


def test_tiny_negative_is_clamped_to_zero():
    sol = solve_balance(
        ["A"],
        [BFlow("s", "S", "A", 5.0), BFlow("x", "A", "X", 5.0 + 1e-13), BFlow("y", "A", "Y", None, closure_of="A")],
    )
    assert sol.ok
    assert sol.rates["y"] == 0.0


def test_cascade_between_internal_nodes():
    # Deux nœuds : la fermeture de B alimente A (cascade), A ferme vers l'extérieur.
    sol = solve_balance(
        ["A", "B"],
        [
            BFlow("w", "W", "B", 200.0),
            BFlow("ba", "B", "A", None, closure_of="B"),
            BFlow("ax", "A", "X", None, closure_of="A"),
            BFlow("ab", "A", "B", 15.0),
            BFlow("in", "P", "A", 15.0),
            BFlow("bo", "B", "O", 15.0),
        ],
    )
    assert sol.ok
    assert sol.rates["ba"] == pytest.approx(200.0)
    assert sol.rates["ax"] == pytest.approx(200.0)


@pytest.mark.parametrize(
    "flows",
    [
        [BFlow("a", "A", "A", 1.0)],
        [BFlow("a", "S", "A", None)],
        [BFlow("a", "S", "A", 1.0, closure_of="A")],
        [BFlow("a", "S", "B", None, closure_of="A")],
        [BFlow("a", "S", "A", -1.0)],
        [BFlow("a", "S", "A", 1.0), BFlow("a", "A", "X", None, closure_of="A")],
    ],
)
def test_programming_errors_raise(flows):
    with pytest.raises(ValueError):
        solve_balance(["A"], flows)
