"""Flux (§9.2) et traduction vers balance et transport (§9.3, §9.4)."""

import pytest

from app.domain.qcore.computed import resolve_all
from app.domain.surface_treatment import DOMAIN
from app.domain.surface_treatment.compile import ATMOSPHERE, PIECES_OUT, compile_network

from .cases import t2
from .conftest import Study, codes


def _net(s: Study):
    model = resolve_all(s.build(), DOMAIN.manifest, DOMAIN.computed)
    return compile_network(model)


def test_drag_out_flows_per_step_with_override_and_dry_entry():
    s = Study()
    a = s.bath("A", [s.ion_line("Cl-", 40)])
    r1, r2 = s.rinse("R1"), s.rinse("R2")
    seq = s.sequence([a, r1, r2], rate=50, drag=0.3, overrides={1: 0.1})
    net = _net(s)
    drags = [f for f in net.flows if f.kind == "DRAG_OUT"]
    assert [(f.src, f.dst, f.rate) for f in drags] == [
        (str(a), str(r1), pytest.approx(15)), (str(r1), str(r2), pytest.approx(5)),
        (str(r2), PIECES_OUT, pytest.approx(15))]
    assert drags[1].origin == {"sequence_id": seq, "step_index": 1}
    assert not any(f.dst == str(a) for f in net.flows)  # pièces sèches à l'entrée


def test_consecutive_same_tank_creates_no_flow():
    s = Study()
    a = s.bath("A", [s.ion_line("Cl-", 40)])
    r = s.rinse("R")
    s.sequence([a, r, r], rate=10, drag=0.1)
    net = _net(s)
    assert [(f.src, f.dst) for f in net.flows if f.kind == "DRAG_OUT"] == [(str(a), str(r)), (str(r), PIECES_OUT)]
    assert "CONSECUTIVE_SAME_TANK" in [d.code for d in net.diagnostics]


def test_links_become_known_or_closure_flows():
    c = t2()
    net = _net(c.study)
    by_id = {f.id: f for f in net.flows}
    assert by_id[f"e{c.auto}"].rate is None and by_id[f"e{c.auto}"].closure_of == str(c.p)
    assert by_id[f"e{c.o21}"].closure_of == str(c.r2)
    assert by_id[f"e{c.tr}"].rate == 10 and by_id[f"e{c.tr}"].closure_of is None
    evap = by_id[f"v{c.p}"]
    assert evap.dst == ATMOSPHERE and evap.rate == 10 and evap.carries is False


@pytest.mark.parametrize("variant", ["auto_into_overflow_tank", "overflow_from_auto_tank"])
def test_level_control_mismatch(variant):
    s = Study()
    w, n = s.water(), s.network()
    p = s.bath("P", [s.ion_line("Cl-", 40)])
    r = s.rinse("R", level="OVERFLOW" if variant == "auto_into_overflow_tank" else "MAKEUP_AUTO")
    s.makeup(w, p)
    if variant == "auto_into_overflow_tank":
        s.makeup(w, r)
        s.overflow(r, n)
    else:
        s.makeup(w, r, 100)
        s.overflow(r, n)
    s.sequence([p, r], rate=10, drag=0.1)
    res = s.run()
    assert res.status == "inconsistent" and "LEVEL_CONTROL_MISMATCH" in codes(res)


def test_missing_closure_is_explained_in_domain_terms():
    s = Study()
    w = s.water()
    p = s.bath("P", [s.ion_line("Cl-", 40)])
    r = s.rinse("R")  # surverse déclarée, mais aucune liaison OVERFLOW
    s.makeup(w, p)
    s.makeup(w, r, 100)
    s.sequence([p, r], rate=10, drag=0.1)
    res = s.run()
    d = next(d for d in res.diagnostics if d.code == "CLOSURE_MISSING")
    assert res.status == "inconsistent" and "n'a aucune surverse" in d.message


def test_excess_is_reported():
    s = Study()
    w, n = s.water(), s.network()
    p = s.bath("P", [s.ion_line("Cl-", 40)])
    r = s.rinse("R", level="MAKEUP_AUTO")
    s.makeup(w, p)
    s.makeup(w, r)
    s.transfer(p, r, 50)  # R reçoit 50 + 15 et ne perd que 15
    s.sequence([p, r], rate=50, drag=0.3)
    res = s.run()
    d = next(d for d in res.diagnostics if d.code == "NEGATIVE_CLOSURE")
    assert d.data["sense"] == "excess" and "déborderait" in d.message


def test_water_quality_is_a_boundary_value():
    s = Study()
    w = s.water(quality=[{"ion": s.ion("Cl-"), "concentration": 0.05}])
    n = s.network()
    p = s.bath("P", [s.ion_line("Cl-", 40)])
    r = s.rinse("R")
    s.makeup(w, p)
    s.makeup(w, r, 100)
    s.overflow(r, n)
    s.sequence([p, r], rate=10, drag=0.1)
    res = s.run()
    tank = next(t for t in res.results["tanks"] if t["node_id"] == r)
    assert tank["concentrations"]["Cl-"]["value"] == pytest.approx((1 * 40 + 100 * 0.05) / 101)
    assert "ASSUMED_CLEAN_WATER" not in [a.code for a in res.assumptions]


def test_bath_enrichment_warning():
    s = Study()
    w, n = s.water(), s.network()
    p = s.bath("P", [s.ion_line("Cl-", 1)], level="OVERFLOW")
    r = s.rinse("R")
    s.makeup(w, r, 100)
    s.overflow(r, n)
    s.overflow(p, n)
    # Le bain reçoit par pompage le rinçage d'un autre bain plus chargé.
    q = s.bath("Q", [s.ion_line("Cl-", 200)])
    s.makeup(w, q)
    r2 = s.rinse("R2")
    s.makeup(w, r2, 20)
    s.overflow(r2, p)
    s.sequence([q, r2], rate=50, drag=0.3)
    s.sequence([p, r], rate=10, drag=0.1)
    res = s.run()
    assert res.status == "warning" and "BATH_ENRICHMENT" in codes(res)
