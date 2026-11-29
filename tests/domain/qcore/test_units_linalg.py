"""Unités (qcore 4.5) et utilitaires linéaires (qcore 5.4)."""

import numpy as np
import pytest

from app.domain.qcore import linalg, units


@pytest.mark.parametrize(
    "value, src, dst, expected",
    [
        (1.0, "m³/h", "L/h", 1000.0),
        (1.0, "m/s", "m/s", 1.0),
        (1500.0, "mm", "m", 1.5),
        (1.0, "kg/L", "g/L", 1000.0),
        (1.0, "kW", "kJ", None),  # dimensions différentes : voir test suivant
        (8760.0, "h", "an", 1.0),
        (52.0, "/an", "/h", 52.0 / 8760.0),
        (100.0, "mL/L", "1", 0.1),
        (1.0, "kJ", "kJ", 1.0),
        (3600.0, "kJ", "kW", None),
    ],
)
def test_convert(value, src, dst, expected):
    if expected is None:
        with pytest.raises(units.UnitError):
            units.convert(value, src, dst)
    else:
        assert units.convert(value, src, dst) == pytest.approx(expected)


def test_power_times_time_is_energy():
    # 1 kW pendant 1 h = 3600 kJ : cohérence des facteurs de base.
    kw = units.get("kW")
    h = units.get("h")
    kj = units.get("kJ")
    assert kw.factor * h.factor / kj.factor == pytest.approx(3600.0)


def test_unknown_unit():
    with pytest.raises(units.UnitError):
        units.get("furlong")
    assert not units.is_known("furlong")
    assert units.compatible("L/h", "m³/h") and not units.compatible("L/h", "L")


def test_assemble_adds_duplicates():
    a = linalg.assemble(2, [(0, 0, 1.0), (0, 0, 2.0), (1, 0, -1.0)])
    assert a.tolist() == [[3.0, 0.0], [-1.0, 0.0]]


def test_solve_ok_singular_ill_conditioned():
    ok = linalg.solve(np.array([[2.0, 0.0], [0.0, 4.0]]), np.array([2.0, 8.0]))
    assert ok.status == "ok" and ok.x.tolist() == [1.0, 2.0] and ok.residual == 0.0
    sing = linalg.solve(np.array([[1.0, -1.0, 0.0], [-1.0, 1.0, 0.0], [0.0, 0.0, 1.0]]), np.zeros(3))
    assert sing.status == "singular" and sing.null_support == (0, 1)
    ill = linalg.solve(np.array([[1.0, 1.0], [1.0, 1.0 + 1e-14]]), np.ones(2))
    assert ill.status in ("ill_conditioned", "singular")
    empty = linalg.solve(np.zeros((0, 0)), np.zeros(0))
    assert empty.status == "ok"
