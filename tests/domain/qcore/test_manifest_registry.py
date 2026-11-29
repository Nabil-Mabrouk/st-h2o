"""Cohérence du manifeste (qcore 4.3), registre (qcore 6.1), domaine de démonstration."""

import pytest

from app.domain.qcore import results
from app.domain.qcore.graph import EdgeData, NodeData, ProjectData, ProjectModel, canonical_json, input_hash
from app.domain.qcore.computed import resolve_all
from app.domain.qcore.manifest import (
    ComputedField,
    FieldGroup,
    ManifestError,
    NodeType,
    NumberField,
    QuantityField,
    SelectField,
    TableView,
    check_manifest,
)
from app.domain.qcore.registry import DomainDefinition, Registry

from .demo_domain import DOMAIN, MANIFEST


def test_demo_manifest_is_consistent_and_registers():
    assert check_manifest(MANIFEST, DOMAIN.computed.keys()) == []
    reg = Registry()
    reg.register(DOMAIN)
    assert reg.get("demo") is DOMAIN
    assert [m.id for m in reg.list()] == ["demo"]
    reg.register(DOMAIN)  # ré-enregistrer la même définition est sans effet


def _broken(**update):
    return MANIFEST.model_copy(update=update)


@pytest.mark.parametrize(
    "manifest, fragment",
    [
        (_broken(node_types=[*MANIFEST.node_types, MANIFEST.node_types[0]]), "type de nœud en double"),
        (_broken(node_types=[NodeType(id="N", label="n", groups=[FieldGroup(id="g", label="g", fields=[
            QuantityField(id="q", label="q", unit="furlong")])])], edge_types=[],
            ui=MANIFEST.ui.model_copy(update={"tables": [], "enabled_views": ["SYNOPTIC"]})), "unité inconnue"),
        (_broken(node_types=[NodeType(id="N", label="n", groups=[FieldGroup(id="g", label="g", fields=[
            SelectField(id="s", label="s", options=[])])])], edge_types=[],
            ui=MANIFEST.ui.model_copy(update={"tables": [], "enabled_views": ["SYNOPTIC"]})), "select sans option"),
        (_broken(node_types=[NodeType(id="N", label="n", groups=[FieldGroup(id="g", label="g", fields=[
            ComputedField(id="c", label="c", unit="m²", function="nope", depends_on=["x"])])])], edge_types=[],
            ui=MANIFEST.ui.model_copy(update={"tables": [], "enabled_views": ["SYNOPTIC"]})), "fonction de calcul inconnue"),
        (_broken(project_groups=[FieldGroup(id="g", label="g", fields=[
            ComputedField(id="c", label="c", unit="m²", function="area")])]), "permis seulement sur un type de nœud"),
        (_broken(ui=MANIFEST.ui.model_copy(update={"default_view": "GRAPH"})), "vue par défaut"),
        (_broken(ui=MANIFEST.ui.model_copy(update={"tables": [
            TableView(id="t", label="t", node_types=["STATION"], columns=["absent"])]})), "colonne 'absent'"),
        (_broken(ui=MANIFEST.ui.model_copy(update={"enabled_views": ["SYNOPTIC", "SEQUENCES", "TABLES"]})),
         "SEQUENCES activée sans schéma"),
    ],
)
def test_inconsistent_manifests_are_rejected(manifest, fragment):
    errors = check_manifest(manifest, DOMAIN.computed.keys())
    assert any(fragment in e for e in errors), errors
    with pytest.raises(ManifestError):
        Registry().register(DomainDefinition(manifest=manifest, solver=DOMAIN.solver,
                                             engine_version="1", computed=DOMAIN.computed))


def test_computed_dependency_must_exist():
    bad = _broken(node_types=[NodeType(id="STATION", label="p", groups=[FieldGroup(id="g", label="g", fields=[
        NumberField(id="a", label="a"),
        ComputedField(id="area", label="x", unit="m²", function="area", depends_on=["a", "zz", "project.nope"])])])],
        edge_types=[], ui=MANIFEST.ui.model_copy(update={"tables": []}))
    errors = check_manifest(bad, ["area"])
    assert any("'zz'" in e for e in errors) and any("'project.nope'" in e for e in errors)


def _demo_model(**station_props) -> ProjectModel:
    props = {"a": 2, "b": 3, **station_props}
    return ProjectModel(
        project=ProjectData(id=1, domain_id="demo", name="démo"),
        nodes=[
            NodeData(id=1, type="INLET", name="E1", properties={"value": 10.0}),
            NodeData(id=2, type="STATION", name="P1", system_id=1, properties=props),
            NodeData(id=3, type="OUTLET", name="S1"),
        ],
        edges=[
            EdgeData(id=10, type="LINK", source_id=1, target_id=2, properties={"mode": "FIXED", "rate": 4.0}),
            EdgeData(id=11, type="LINK", source_id=2, target_id=3, properties={"mode": "CLOSE"}),
        ],
    )


def test_demo_solver_end_to_end():
    model = resolve_all(_demo_model(), MANIFEST, DOMAIN.computed)
    res = DOMAIN.solver(model)
    assert res.status == "ok", res.diagnostics
    assert res.results["rates"]["11"] == pytest.approx(4.0)
    assert res.results["values"]["2"] == pytest.approx(10.0)


def test_demo_solver_incomplete_without_numbers():
    model = resolve_all(_demo_model(b=None), MANIFEST, DOMAIN.computed)
    res = DOMAIN.solver(model)
    assert res.status == "incomplete" and res.results is None
    assert [d.code for d in res.diagnostics] == ["MISSING_INPUT"]


def test_input_hash_is_deterministic_and_order_independent():
    m = _demo_model()
    shuffled = m.model_copy(update={"nodes": list(reversed(m.nodes)), "edges": list(reversed(m.edges))})
    assert canonical_json(m) == canonical_json(shuffled)
    assert input_hash(m, "1") == input_hash(shuffled, "1")
    assert input_hash(m, "1") != input_hash(m, "2")
    changed = _demo_model(a=3)
    assert input_hash(changed, "1") != input_hash(m, "1")


def test_aggregate_status_priority():
    e = lambda b: results.error("X", b, "m")  # noqa: E731
    w = results.warning("W", "m")
    assert results.aggregate_status([]) == "ok"
    assert results.aggregate_status([w]) == "warning"
    assert results.aggregate_status([w, e("no_solution"), e("inconsistent")]) == "inconsistent"
    assert results.aggregate_status([e("no_solution"), e("incomplete")]) == "incomplete"
    built = results.build_result([e("no_solution")], results={"x": 1})
    assert built.results is None and built.status == "no_solution"
