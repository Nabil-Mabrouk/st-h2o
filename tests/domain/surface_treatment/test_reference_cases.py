"""Cas de référence T1 à T13 (§11.2). Écart relatif 1e-6 sauf mention contraire."""

from __future__ import annotations

import math

import pytest

from .cases import counter_current, t1, t2
from .conftest import Study, assumption_codes, bath_result, codes, conc, entered, flow, network

REL = 1e-6


def approx(x: float):
    return pytest.approx(x, rel=REL)


def _finite(obj) -> bool:
    if isinstance(obj, float):
        return math.isfinite(obj)
    if isinstance(obj, dict):
        return all(_finite(v) for v in obj.values())
    if isinstance(obj, list):
        return all(_finite(v) for v in obj)
    return True


def test_t1_simple_rinse():
    c = t1()
    res = c.study.run()
    assert res.status == "ok", res.diagnostics
    assert conc(res, c.r, "Na+") == approx(50 / 101)
    assert conc(res, c.r, "Na+") == pytest.approx(0.495050, abs=1e-6)
    assert flow(res, c.ov) == approx(100)
    assert network(res, c.n)["mass_flux"]["Na+"] == approx(100 * 50 / 101)
    assert res.results["pieces_out"]["mass_flux"]["Na+"] == approx(50 / 101)
    assert "ASSUMED_DRY_PARTS_IN" in assumption_codes(res)
    assert "ASSUMED_CLEAN_WATER" in assumption_codes(res)


def test_t2_double_cascade_with_recovery():
    c = t2()
    res = c.study.run()
    assert res.status == "ok", res.diagnostics
    c1, c2 = conc(res, c.r1, "Cl-"), conc(res, c.r2, "Cl-")
    assert c1 == approx(2.984384) and c2 == approx(0.2082128)
    assert c1 == approx(600 / (215 - 200 * 15 / 215))
    assert flow(res, c.o1n) == approx(190)
    assert network(res, c.n)["mass_flux"]["Cl-"] == approx(567.033)
    recovered = next(f for f in res.results["flows"] if f["id"] == f"e{c.tr}")["mass_flux"]["Cl-"]
    assert recovered == approx(29.84384)
    pieces = res.results["pieces_out"]["mass_flux"]["Cl-"]
    assert pieces == approx(3.12319)
    assert network(res, c.n)["mass_flux"]["Cl-"] + recovered + pieces == approx(600.0)
    assert flow(res, c.auto) == approx(15)
    assert bath_result(res, c.p)["chemical_demand"]["Cl-"] == approx(570.156)
    assert network(res, c.n)["mean_concentration"]["Cl-"] == approx(2.984384)
    # Équivalents : 567,033 / 35,45 × 1 (§9.9)
    assert network(res, c.n)["equivalents"]["anions"] == approx(567.033 / 35.45)
    assert res.results["totals"]["makeup"] == approx(215)
    assert all(ch.passed for ch in res.checks)
    assert _finite(res.results)


def test_t3_same_line_without_recovery():
    c = t2(with_transfer=False)
    res = c.study.run()
    assert res.status == "ok", res.diagnostics
    assert conc(res, c.r1, "Cl-") == approx(2.984384)
    assert flow(res, c.auto) == approx(25)
    assert flow(res, c.o1n) == approx(200)
    assert network(res, c.n)["mass_flux"]["Cl-"] == approx(596.877)
    assert bath_result(res, c.p)["chemical_demand"]["Cl-"] == approx(600.0)


def _cascade_formula(c0: float, r: float, n: int, k: int) -> float:
    return c0 * sum(r ** j for j in range(n - k + 1)) / sum(r ** j for j in range(n + 1))


def test_t4_triple_counter_current():
    c = counter_current(3, 200 / 15)
    res = c.study.run()
    assert res.status == "ok", res.diagnostics
    expected = [2.998829, 0.2237415, 0.01560987]
    for node, value in zip(c.rinses, expected):
        assert conc(res, node, "Cl-") == approx(value)


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("r", [0.5, 1.0, 3.0, 13.3333, 50.0])
def test_t4_matches_analytic_formula(n, r):
    c = counter_current(n, r)
    res = c.study.run()
    assert res.status == "ok", res.diagnostics
    for k, node in enumerate(c.rinses, start=1):
        assert conc(res, node, "Cl-") == pytest.approx(_cascade_formula(40.0, r, n, k), rel=1e-9)


def test_t5_impossible_water_balance():
    s = Study()
    w, n = s.water(), s.network()
    p = s.bath("P", [s.ion_line("Cl-", 40)])
    r = s.rinse("R", evaporation=5)
    s.makeup(w, p)
    s.overflow(r, n)
    s.sequence([p, r], rate=50, drag=0.3)
    res = s.run()
    assert res.status == "inconsistent"
    d = next(d for d in res.diagnostics if d.code == "NEGATIVE_CLOSURE")
    assert d.data["sense"] == "deficit" and d.data["value"] == pytest.approx(-5)
    assert "5 L/h" in d.message and any(ref.id == r for ref in d.refs)
    assert res.results is None


def test_t6_tank_repeated_in_a_sequence():
    s = Study()
    w, n = s.water(), s.network()
    p1 = s.bath("P1", [s.ion_line("Cl-", 40)])
    p2 = s.bath("P2", [s.ion_line("SO4--", 20)])
    r = s.rinse("R")
    s.makeup(w, p1)
    a2 = s.makeup(w, p2)
    s.makeup(w, r, 200)
    o = s.overflow(r, n)
    s.sequence([p1, r, p2, r], rate=50, drag=0.3)
    res = s.run()
    assert res.status == "ok", res.diagnostics
    assert flow(res, o) == approx(200) and flow(res, a2) == pytest.approx(0, abs=1e-9)
    assert conc(res, r, "Cl-") == approx(600 / 215)
    assert conc(res, p2, "Cl-") == approx(2.790698)
    tank = next(t for t in res.results["tanks"] if t["node_id"] == p2)
    assert tank["concentrations"]["Cl-"]["origin"] == "computed"
    assert tank["concentrations"]["SO4--"]["origin"] == "fixed"


def test_t7_two_sequences_same_tanks():
    s = Study()
    w, n = s.water(), s.network()
    a = s.bath("A", [s.ion_line("Cl-", 40)])
    r = s.rinse("R")
    s.makeup(w, a)
    s.makeup(w, r, 200)
    o = s.overflow(r, n)
    s.sequence([a, r], rate=50, drag=0.3)
    s.sequence([a, r], rate=20, drag=0.5)
    res = s.run()
    assert res.status == "ok", res.diagnostics
    drags = [f for f in res.results["flows"] if f["kind"] == "DRAG_OUT" and f["target"] == {"kind": "node", "id": r}]
    assert sorted(f["flow"] for f in drags) == [approx(10), approx(15)]
    assert flow(res, o) == approx(200)
    assert conc(res, r, "Cl-") == approx(4.444444)


def _bath_with(s: Study, components) -> tuple[int, int]:
    w, n = s.water(), s.network()
    p = s.bath("P", components)
    r = s.rinse("R")
    s.makeup(w, p)
    s.makeup(w, r, 100)
    s.overflow(r, n)
    s.sequence([p, r], rate=10, drag=0.1)
    return p, r


def _setpoint(res, node, species):
    tank = next(t for t in res.results["tanks"] if t["node_id"] == node)
    assert tank["concentrations"][species]["origin"] == "fixed"
    return tank["concentrations"][species]["value"]


def test_t8a_pure_product_with_computed_molar_mass():
    s = Study()
    naoh = s.product("NaOH", {"Na+": 1, "OH-": 1}, purity=1.0)
    p, _ = _bath_with(s, [{"product": naoh, "value": 50, "basis": "G_PER_L_PRODUCT"}])
    res = s.run()
    assert _setpoint(res, p, "Na+") == pytest.approx(28.73966, rel=1e-6)
    assert "PRODUCT_MOLAR_MASS_FROM_IONS" in assumption_codes(res)


def test_t8b_volume_basis():
    s = Study()
    soda = s.product("Soude30", {"Na+": 1, "OH-": 1}, purity=0.30, density=1.33)
    p, _ = _bath_with(s, [{"product": soda, "value": 100, "basis": "ML_PER_L_PRODUCT"}])
    res = s.run()
    assert _setpoint(res, p, "Na+") == pytest.approx(22.93425, rel=1e-6)


def test_t8c_contributions_add_up():
    s = Study()
    naoh = s.product("NaOH", {"Na+": 1, "OH-": 1}, purity=1.0)
    nacl = s.product("NaCl", {"Na+": 1, "Cl-": 1}, purity=1.0, molar_mass=58.44)
    p, _ = _bath_with(s, [{"product": naoh, "value": 50, "basis": "G_PER_L_PRODUCT"},
                          {"product": nacl, "value": 10, "basis": "G_PER_L_PRODUCT"}])
    res = s.run()
    assert _setpoint(res, p, "Na+") == pytest.approx(50 / 39.997 * 22.99 + 10 / 58.44 * 22.99, rel=1e-9)
    assert _setpoint(res, p, "Cl-") == pytest.approx(10 / 58.44 * 35.45, rel=1e-9)
    # Na+ vient de deux produits : pas de consommation de produit commercial unique.
    demand = bath_result(res, p)["product_demand"]
    assert "Na+" not in demand and demand["Cl-"]["product_key"] == "NaCl"


def test_t8d_volume_basis_without_density_is_incomplete():
    s = Study()
    soda = s.product("Soude30", {"Na+": 1, "OH-": 1}, purity=0.30)
    _bath_with(s, [{"product": soda, "value": 100, "basis": "ML_PER_L_PRODUCT"}])
    res = s.run()
    assert res.status == "incomplete" and res.results is None
    d = next(d for d in res.diagnostics if d.code == "MISSING_REQUIRED_FIELD")
    assert any(ref.kind == "library_item" and ref.field == "density" for ref in d.refs)


def test_t9_non_conservative_species():
    s = Study()
    naoh = s.product("NaOH", {"Na+": 1, "OH-": 1}, purity=1.0)
    p, r = _bath_with(s, [{"product": naoh, "value": 50, "basis": "G_PER_L_PRODUCT"}])
    res = s.run()
    assert res.status == "warning"
    assert "NON_CONSERVATIVE_SPECIES_SKIPPED" in codes(res)
    assert [sp["key"] for sp in res.results["species"]] == ["Na+"]
    assert conc(res, r, "Na+") == approx(28.73966 / 101)
    # Consommation de produit : W × M_p / (ν M_s) / pureté
    w = bath_result(res, p)["chemical_demand"]["Na+"]
    assert bath_result(res, p)["product_demand"]["Na+"]["value"] == approx(w * 39.997 / 22.99)


def test_t10_incomplete_inputs_reported_together():
    s = Study(ambient_temperature=20, ambient_relative_humidity=0.5)
    w, n = s.water(), s.network()
    p = s.bath("P", [s.ion_line("Cl-", 40)], evaporation=None, width=1000, temperature=60)  # longueur absente
    r = s.rinse("R")
    s.makeup(w, p)
    s.makeup(w, r, 100)
    s.overflow(r, n)
    seq = s.sequence([p, r], rate=None, drag=0.3)
    res = s.run()
    assert res.status == "incomplete" and res.results is None
    missing_input = next(d for d in res.diagnostics if d.code == "MISSING_INPUT")
    assert missing_input.refs[0].id == p and missing_input.refs[0].field == "evaporation"
    assert missing_input.data["missing"] == ["length"]
    required = next(d for d in res.diagnostics if d.code == "MISSING_REQUIRED_FIELD")
    assert required.refs[0].kind == "sequence" and required.refs[0].id == seq
    assert required.refs[0].field == "production_rate"


def test_t10_no_nan_in_ok_results():
    res = t2().study.run()
    assert res.status == "ok" and _finite(res.results)


def test_t11a_overflow_loop_without_exit():
    s = Study()
    w, n = s.water(), s.network()
    p = s.bath("P", [s.ion_line("Cl-", 40)])
    a, b = s.rinse("A"), s.rinse("B")
    s.makeup(w, p)
    s.overflow(a, b)
    s.overflow(b, a)
    s.sequence([p, a], rate=50, drag=0.3)
    res = s.run()
    assert res.status == "no_solution"
    d = next(d for d in res.diagnostics if d.code == "SINGULAR_BALANCE")
    assert {ref.id for ref in d.refs} == {a, b}
    assert "boucle de surverses" in d.message


def test_t11b_accumulation_without_liquid_exit():
    s = Study()
    w = s.water()
    p = s.bath("P", [s.ion_line("Cl-", 40)])
    r = s.rinse("R", level="MAKEUP_AUTO", evaporation=10)
    s.makeup(w, p)
    s.makeup(w, r)
    s.transfer(p, r, 5)
    s.sequence([p], rate=50, drag=0.3)
    res = s.run()
    assert res.status == "no_solution"
    d = next(d for d in res.diagnostics if d.code == "ACCUMULATION")
    assert [ref.id for ref in d.refs] == [r]
    assert d.data["species"] == "Cl-"
    assert "TANK_NOT_IN_ANY_SEQUENCE" in codes(res)


def test_t12_periodic_dump():
    c = t1()
    base = c.study.run()
    s = c.study
    s.project_props["operating_hours_per_year"] = 4000
    # Volume du rinçage : 500 L
    s.nodes = [n.model_copy(update={"properties": {**n.properties, "volume": 500}}) if n.id == c.r else n
               for n in s.nodes]
    d = s.dump(c.r, c.n, frequency=52, fraction=1.0)
    res = s.run()
    assert res.status == "ok", res.diagnostics
    dump = next(x for x in res.results["dumps"] if x["edge_id"] == d)
    assert dump["annual_volume"] == approx(26000)
    assert dump["annual_mass"]["Na+"] == approx(26000 * 50 / 101)
    assert dump["annual_mass"]["Na+"] == pytest.approx(12871.3, rel=1e-5)
    assert dump["mean_flow"] == approx(6.5)
    assert conc(res, c.r, "Na+") == conc(base, c.r, "Na+")
    assert flow(res, c.ov) == flow(base, c.ov)
    assert "DUMP_AT_STEADY_STATE" in assumption_codes(res)


def test_t12_dump_requires_volume_and_hours():
    c = t1()
    c.study.dump(c.r, c.n, frequency=52, fraction=1.0)
    res = c.study.run()
    assert res.status == "incomplete"
    fields = {ref.field for d in res.diagnostics if d.code == "MISSING_REQUIRED_FIELD" for ref in d.refs}
    assert {"volume", "operating_hours_per_year"} <= fields


# --- T13 : évaporation calculée ------------------------------------------------
def _t13_study(**bath_props):
    s = Study(ambient_temperature=20, ambient_relative_humidity=0.5)
    w, n = s.water(), s.network()
    props = {"length": 2000, "width": 1000, "temperature": 60, "ventilation": "LATERAL_EXHAUST", **bath_props}
    p = s.bath("P", [s.ion_line("Cl-", 40)], evaporation=props.pop("evaporation", None), **props)
    r = s.rinse("R", evaporation=None, length=1000, width=800, ventilation="NONE")
    s.makeup(w, p)
    s.makeup(w, r, 100)
    s.overflow(r, n)
    s.sequence([p, r], rate=10, drag=0.1)
    return s, p, r


def _evap(res, node):
    return next(t for t in res.results["tanks"] if t["node_id"] == node)["evaporation"]


def test_t13_computed_evaporation_used_by_the_run():
    s, p, r = _t13_study()
    res = s.run()
    assert res.status == "ok", res.diagnostics
    assert _evap(res, p) == {"value": approx(7.31234), "origin": "computed"}
    assert _evap(res, r)["value"] == pytest.approx(0.132363, abs=5e-7)  # 6 chiffres dans le §11.2
    evap_flow = next(f for f in res.results["flows"] if f["id"] == f"v{p}")["flow"]
    assert evap_flow == _evap(res, p)["value"]
    a = assumption_codes(res)
    assert "EVAPORATION_UNCALIBRATED" in a and "ASSUMED_AMBIENT_TEMPERATURE" in a
    uncal = next(d for d in res.assumptions if d.code == "EVAPORATION_UNCALIBRATED")
    assert {ref.id for ref in uncal.refs} == {p, r}  # regroupée en une seule hypothèse


def test_t13_entered_and_ignored_modes():
    s, p, _ = _t13_study(evaporation=entered(5), length=None)
    res = s.run()
    assert _evap(res, p) == {"value": 5.0, "origin": "entered"}
    s, p, _ = _t13_study(evaporation={"mode": "ignored"})
    res = s.run()
    assert res.status == "warning"
    assert _evap(res, p) == {"value": 0.0, "origin": "ignored"}
    assert "FIELD_IGNORED" in codes(res) and "FIELD_IGNORED" in assumption_codes(res)


def test_t13_custom_ventilation_requires_air_velocity():
    s, p, _ = _t13_study(ventilation="CUSTOM")
    res = s.run()
    assert res.status == "incomplete"
    d = next(d for d in res.diagnostics if d.code == "MISSING_INPUT")
    assert d.refs[0].id == p and d.data["missing"] == ["air_velocity"]
