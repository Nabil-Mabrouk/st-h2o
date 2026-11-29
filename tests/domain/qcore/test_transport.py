"""Brique `transport` : cas B6 à B10 (qcore 8.2)."""

import pytest

from app.domain.qcore.transport import TFlow, solve_transport


def test_b6_mixing():
    sol = solve_transport(
        ["A"], {"S1": 10.0, "S2": 0.0},
        [TFlow("1", "S1", "A", 2.0), TFlow("2", "S2", "A", 3.0), TFlow("o", "A", "X", 5.0)],
    )
    assert sol.ok
    assert sol.values["A"] == pytest.approx(4.0)
    assert sol.fluxes["o"] == pytest.approx(20.0)
    assert all(c.passed for c in sol.checks)


def test_b7_fixed_internal_node_and_imbalance():
    sol = solve_transport(
        ["F", "A"], {"F": 100.0, "S": 0.0},
        [TFlow("fa", "F", "A", 1.0), TFlow("sa", "S", "A", 9.0), TFlow("ax", "A", "X", 10.0)],
    )
    assert sol.ok
    assert sol.values["A"] == pytest.approx(10.0)
    assert sol.imbalance["F"] == pytest.approx(100.0)


def test_b8_accumulation():
    sol = solve_transport(
        ["A"], {"S": 5.0},
        [TFlow("sa", "S", "A", 1.0), TFlow("ax", "A", "X", 1.0, carries=False)],
    )
    assert not sol.ok
    (d,) = sol.diagnostics
    assert d.code == "ACCUMULATION" and d.blocks == "no_solution"
    assert d.data["nodes"] == ["A"]
    assert sol.values == {}


def test_b9_missing_boundary_value():
    sol = solve_transport(["A"], {}, [TFlow("sa", "S", "A", 1.0), TFlow("ax", "A", "X", 1.0)])
    (d,) = sol.diagnostics
    assert d.code == "MISSING_BOUNDARY_VALUE" and d.blocks == "incomplete"
    assert d.data["node"] == "S"


def test_b10_undetermined_value():
    sol = solve_transport(
        ["A", "B"], {"S": 1.0}, [TFlow("sa", "S", "A", 1.0), TFlow("ax", "A", "X", 1.0)],
    )
    assert sol.ok
    assert sol.values["B"] is None
    assert [d.code for d in sol.diagnostics] == ["UNDETERMINED_VALUE"]


def test_counter_current_cascade_reference():
    # Forme abstraite d'une cascade à contre-courant à deux étages :
    # F (imposé 40) → A → B → sortie, flux porteur 15 ; eau neuve 200 dans B,
    # B → A (200), A → X (200). Attendu : A = 600 / (215 − 200·15/215).
    sol = solve_transport(
        ["F", "A", "B"], {"F": 40.0, "W": 0.0},
        [
            TFlow("fa", "F", "A", 15.0), TFlow("ab", "A", "B", 15.0), TFlow("bo", "B", "OUT", 15.0),
            TFlow("wb", "W", "B", 200.0), TFlow("ba", "B", "A", 200.0), TFlow("ax", "A", "X", 200.0),
        ],
    )
    assert sol.ok
    a = 600.0 / (215.0 - 200.0 * 15.0 / 215.0)
    assert sol.values["A"] == pytest.approx(a, rel=1e-12)
    assert sol.values["B"] == pytest.approx(15.0 * a / 215.0, rel=1e-12)
    assert sol.imbalance["F"] == pytest.approx(600.0)


def test_non_carrying_and_zero_flows_are_ignored():
    sol = solve_transport(
        ["A"], {"S": 6.0},
        [TFlow("sa", "S", "A", 3.0), TFlow("ax", "A", "X", 3.0), TFlow("ae", "A", "E", 2.0, carries=False),
         TFlow("z", "S", "A", 0.0)],
    )
    assert sol.ok
    assert sol.values["A"] == pytest.approx(6.0)
    assert "ae" not in sol.fluxes


def test_negative_fixed_values_are_allowed():
    # Une grandeur transportée peut être négative (une température, par exemple).
    sol = solve_transport(["A"], {"S": -5.0}, [TFlow("sa", "S", "A", 1.0), TFlow("ax", "A", "X", 1.0)])
    assert sol.ok
    assert sol.values["A"] == pytest.approx(-5.0)


def test_negative_rate_raises():
    with pytest.raises(ValueError):
        solve_transport(["A"], {"S": 1.0}, [TFlow("sa", "S", "A", -1.0)])
