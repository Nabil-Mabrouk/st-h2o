"""Lancement sans base (qcore 6.2) : champs requis, champs calculés incalculables,
exigences conditionnelles et diagnostics des fonctions de calcul (qcore 4.6)."""

import pytest

from app.domain.qcore import results
from app.domain.qcore.computed import (
    ComputedFieldError,
    ComputedResult,
    resolve_all,
    resolve_field,
    resolved_notes,
    unresolved_inputs,
)
from app.domain.qcore.execution import check_required, execute
from app.domain.qcore.graph import EdgeData, NodeData, ProjectData, ProjectModel
from app.domain.qcore.manifest import ComputedField, FieldGroup, NodeType, NumberField

from .demo_domain import DOMAIN, MANIFEST


def _model(**station) -> ProjectModel:
    return ProjectModel(
        project=ProjectData(id=1, domain_id="demo", name="d"),
        nodes=[NodeData(id=1, type="INLET", name="E", properties={"value": 3.0}),
               NodeData(id=2, type="STATION", name="P", properties={"a": 2, "b": 3, **station}),
               NodeData(id=3, type="OUTLET", name="S")],
        edges=[EdgeData(id=10, type="LINK", source_id=1, target_id=2, properties={"mode": "FIXED", "rate": 1.0}),
               EdgeData(id=11, type="LINK", source_id=2, target_id=3, properties={"mode": "CLOSE"})],
    )


def test_execute_runs_the_solver_on_resolved_values():
    res = execute(DOMAIN, _model())
    assert res.status == "ok" and res.meta["engine_version"] == DOMAIN.engine_version


def test_execute_reports_all_input_gaps_together_without_calling_solver():
    manifest = MANIFEST.model_copy(update={"node_types": [
        nt.model_copy(update={"groups": [FieldGroup(id="g", label="g", fields=[
            NumberField(id="a", label="a"), NumberField(id="b", label="b"),
            NumberField(id="setpoint", label="c", required=True),
            ComputedField(id="area", label="x", unit="m²", function="area", depends_on=["a", "b"])])]})
        if nt.id == "STATION" else nt for nt in MANIFEST.node_types]})
    called = []
    defn = type(DOMAIN)(manifest=manifest, solver=lambda m: called.append(m), engine_version="1",
                        computed=DOMAIN.computed)
    res = execute(defn, _model(b=None))
    assert res.status == "incomplete" and res.results is None and not called
    assert sorted(d.code for d in res.diagnostics) == ["MISSING_INPUT", "MISSING_REQUIRED_FIELD"]
    req = next(d for d in res.diagnostics if d.code == "MISSING_REQUIRED_FIELD")
    assert req.refs[0].model_dump() == {"kind": "node", "id": 2, "field": "setpoint"}
    assert "Champ requis non renseigné : c (" in req.message  # libellé du champ, pas son identifiant


def test_required_collection_must_not_be_empty():
    from app.domain.qcore.manifest import CollectionField
    manifest = MANIFEST.model_copy(update={"project_groups": [FieldGroup(id="g", label="g", fields=[
        CollectionField(id="items", label="i", required=True, fields=[NumberField(id="x", label="x")])])]})
    m = _model()
    assert [d.code for d in check_required(m, manifest)] == ["MISSING_REQUIRED_FIELD"]
    m2 = m.model_copy(update={"project": m.project.model_copy(update={"properties": {"items": [{"x": 1}]}})})
    assert check_required(m2, manifest) == []


DECL = ComputedField(id="area", label="Aire", unit="m²", function="area", depends_on=["a"])


def test_function_can_report_a_conditional_missing_input():
    m = _model()
    rv = resolve_field(m, m.node(2), DECL, lambda ctx: ComputedResult(value=1.0, missing=["c"]))
    assert rv.value is None and rv.missing == ["c"]
    resolved = m.with_resolved({"2": {"area": rv}})
    [d] = unresolved_inputs(resolved)
    assert d.code == "MISSING_INPUT" and d.data["missing"] == ["c"]


def test_function_diagnostics_get_the_field_reference_and_assumptions_are_grouped():
    def fn(ctx):
        return ComputedResult(value=1.0, assumptions=["X_ASSUMED"],
                              diagnostics=[results.warning("X_RANGE", "hors plage")])

    nodes = [NodeData(id=i, type="STATION", name=f"P{i}", properties={"a": 1, "b": 1}) for i in (1, 2)]
    m = ProjectModel(project=ProjectData(id=1, domain_id="demo", name="d"), nodes=nodes)
    resolved = resolve_all(m, MANIFEST, {"area": fn})
    diags, assumptions = resolved_notes(resolved)
    assert [d.code for d in diags] == ["X_RANGE", "X_RANGE"]
    assert diags[0].refs[0].model_dump() == {"kind": "node", "id": 1, "field": "area"}
    assert len(assumptions) == 1 and [r.id for r in assumptions[0].refs] == [1, 2]


def test_function_must_not_return_an_error():
    m = _model()
    with pytest.raises(ComputedFieldError):
        resolve_field(m, m.node(2), DECL, lambda ctx: ComputedResult(
            value=1.0, diagnostics=[results.error("E", "error", "non")]))


def test_unused_node_type_fields_are_ignored():
    # Un nœud dont le type n'a pas de champ requis ne produit rien.
    manifest = MANIFEST.model_copy(update={"node_types": [NodeType(id="OUTLET", label="s", in_system=False)]})
    assert check_required(_model(), manifest) == []
