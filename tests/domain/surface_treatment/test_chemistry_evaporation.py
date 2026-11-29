"""Chimie des bains (§9.1) et modèle d'évaporation (§9.8)."""

from types import MappingProxyType

import pytest

from app.domain.qcore.computed import ComputedContext
from app.domain.qcore.graph import NodeData
from app.domain.surface_treatment.chemistry import bath_chemistry
from app.domain.surface_treatment.evaporation import evaporation, latent_heat, p_sat

from .conftest import Study


# --- Chimie -------------------------------------------------------------------
def _chem(s: Study, components):
    p = s.bath("P", components)
    model = s.build()
    return bath_chemistry(model, model.node(p)), s


def test_ion_basis_is_taken_as_is():
    s = Study()
    out, s = _chem(s, [s.ion_line("Cl-", 40), s.ion_line("Cl-", 2)])
    assert out.setpoints == {s.ion("Cl-"): 42}
    assert not out.diagnostics


def test_product_basis_divides_by_product_molar_mass():
    s = Study()
    nickel = s.product("NiSO4", {"Ni++": 1, "SO4--": 1}, purity=1.0, molar_mass=154.76)
    out, s = _chem(s, [{"product": nickel, "value": 100, "basis": "G_PER_L_PRODUCT"}])
    assert out.setpoints[s.ion("Ni++")] == pytest.approx(100 / 154.76 * 58.69)
    assert out.setpoints[s.ion("SO4--")] == pytest.approx(100 / 154.76 * 96.06)
    assert not out.assumptions  # masse molaire fournie


def test_stoichiometric_coefficient_is_applied():
    s = Study()
    na2so4 = s.product("Na2SO4", {"Na+": 2, "SO4--": 1}, purity=1.0)
    out, s = _chem(s, [{"product": na2so4, "value": 10, "basis": "G_PER_L_PRODUCT"}])
    m_p = 2 * 22.99 + 96.06
    assert out.setpoints[s.ion("Na+")] == pytest.approx(10 / m_p * 2 * 22.99)
    assert [a.code for a in out.assumptions] == ["PRODUCT_MOLAR_MASS_FROM_IONS"]


@pytest.mark.parametrize("line, why", [
    ({"value": 5, "basis": "G_PER_L_ION"}, "exige une espèce"),
    ({"value": 5, "basis": "G_PER_L_PRODUCT"}, "exige un produit"),
    ({"basis": "G_PER_L_ION"}, "consigne"),
    ({"value": 5}, "base"),
])
def test_invalid_component_lines(line, why):
    s = Study()
    out, _ = _chem(s, [line])
    assert [d.code for d in out.diagnostics] == ["INVALID_COMPONENT"]
    assert why in out.diagnostics[0].message and out.diagnostics[0].blocks == "incomplete"


def test_non_conservative_ion_line_is_skipped_once():
    s = Study()
    out, _ = _chem(s, [s.ion_line("H+", 1), s.ion_line("H+", 2)])
    assert out.setpoints == {}
    assert [d.code for d in out.diagnostics] == ["NON_CONSERVATIVE_SPECIES_SKIPPED"]


# --- Évaporation ----------------------------------------------------------------
PROJECT = {"ambient_temperature": 20.0, "ambient_relative_humidity": 0.5}


def _ctx(props, project=PROJECT):
    s = Study(**project)
    model = s.build()
    node = NodeData(id=1, type="PROCESS_BATH", name="B", properties=props)
    return ComputedContext(node=node, project=MappingProxyType(dict(project)), model=model)


def test_vapour_pressure_and_latent_heat():
    assert p_sat(60) == pytest.approx(19.8701, rel=1e-5)
    assert p_sat(20) == pytest.approx(2.32957, rel=1e-5)
    assert latent_heat(60) == pytest.approx(2359.34)


def test_t13_bath_reference_value_and_inputs():
    out = evaporation(_ctx({"length": 2000, "width": 1000, "temperature": 60, "ventilation": "LATERAL_EXHAUST"}))
    assert out.value == pytest.approx(7.31234, rel=1e-6)
    assert out.inputs["delta_p_kpa"] == pytest.approx(18.7053, rel=1e-5)
    assert out.inputs["air_velocity_m_s"] == 0.5 and out.inputs["area_m2"] == 2.0
    assert set(out.assumptions) == {"ASSUMED_WATER_ACTIVITY", "EVAPORATION_UNCALIBRATED"}


def test_t13_agitation_and_cover_factors():
    out = evaporation(_ctx({"length": 2000, "width": 1000, "temperature": 60, "ventilation": "LATERAL_EXHAUST",
                            "agitation": "AIR", "cover": True}))
    assert out.value == pytest.approx(7.31234 * 1.5 * 0.1, rel=1e-6)
    assert out.value == pytest.approx(1.09685, rel=1e-5)


def test_t13_condensation_is_ignored():
    out = evaporation(_ctx({"length": 1000, "width": 1000, "temperature": 15},
                           {"ambient_temperature": 20.0, "ambient_relative_humidity": 0.9}))
    assert out.value == 0.0
    assert [d.code for d in out.diagnostics] == ["CONDENSATION_IGNORED"]


def test_default_ventilation_and_calibration():
    props = {"length": 1000, "width": 1000, "temperature": 40}
    base = evaporation(_ctx(props))
    assert "ASSUMED_DEFAULT_VENTILATION" in base.assumptions and base.inputs["ventilation"] == "NONE"
    proj = {**PROJECT, "default_ventilation": "PUSH_PULL", "evaporation_calibration": 0.8}
    tuned = evaporation(_ctx(props, proj))
    assert tuned.inputs["ventilation"] == "PUSH_PULL" and "ASSUMED_DEFAULT_VENTILATION" not in tuned.assumptions
    assert tuned.value == pytest.approx(base.value * (0.089 + 0.0782) / (0.089 + 0.00782) * 0.8)


@pytest.mark.parametrize("t, per_m2", [(20, 0.17), (40, 0.90), (60, 2.76), (80, 6.95)])
def test_orders_of_magnitude_table(t, per_m2):
    out = evaporation(_ctx({"length": 1000, "width": 1000, "temperature": t, "ventilation": "NONE"}))
    assert out.value == pytest.approx(per_m2, abs=0.005)


def test_out_of_range_temperature_warns():
    out = evaporation(_ctx({"length": 1000, "width": 1000, "temperature": 101}))
    assert "EVAPORATION_OUT_OF_RANGE" in [d.code for d in out.diagnostics]
