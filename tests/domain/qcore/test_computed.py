"""Champs calculés surchargeables : cas C1 à C4 (qcore 8.2)."""

import pytest

from app.domain.qcore.computed import ComputedFieldError, require, resolve_all, resolve_field
from app.domain.qcore.graph import NodeData, ProjectData, ProjectModel
from app.domain.qcore.manifest import ComputedField

from .demo_domain import MANIFEST, area

DECL = ComputedField(id="area", label="Aire", unit="m²", function="area", depends_on=["a", "b"])


def model_with(props: dict) -> tuple[ProjectModel, NodeData]:
    node = NodeData(id=1, type="STATION", name="P1", properties=props)
    return ProjectModel(project=ProjectData(id=1, domain_id="demo", name="t"), nodes=[node]), node


def test_c1_computed_by_default():
    m, n = model_with({"a": 2, "b": 3})
    rv = resolve_field(m, n, DECL, area)
    assert rv.value == 6 and rv.origin == "computed" and rv.unit == "m²"
    assert rv.inputs == {"a": 2, "b": 3}


def test_c2_missing_dependency_does_not_call_function():
    called = []

    def fn(ctx):
        called.append(True)
        return area(ctx)

    m, n = model_with({"a": 2})
    rv = resolve_field(m, n, DECL, fn)
    assert rv.value is None and rv.missing == ["b"] and not called
    resolved = resolve_all(m, MANIFEST, {"area": fn})
    diag = require(resolved, 1, "area")
    assert diag.code == "MISSING_INPUT" and diag.blocks == "incomplete"
    assert diag.refs[0].field == "area"


def test_c3_entered_value_wins():
    m, n = model_with({"area": {"mode": "entered", "value": 5}})
    rv = resolve_field(m, n, DECL, lambda ctx: pytest.fail("ne doit pas être appelée"))
    assert rv.value == 5.0 and rv.origin == "entered"


def test_c4_ignored_and_refused_when_not_allowed():
    m, n = model_with({"area": {"mode": "ignored"}})
    rv = resolve_field(m, n, DECL, area)
    assert rv.value == 0.0 and rv.origin == "ignored" and rv.assumptions == ["FIELD_IGNORED"]
    with pytest.raises(ComputedFieldError):
        resolve_field(m, n, DECL.model_copy(update={"allow_ignore": False}), area)


@pytest.mark.parametrize(
    "stored",
    [5, {"mode": "entered"}, {"mode": "entered", "value": "x"}, {"mode": "unknown"}],
)
def test_invalid_storage_raises(stored):
    m, n = model_with({"area": stored})
    with pytest.raises(ComputedFieldError):
        resolve_field(m, n, DECL, area)


def test_project_dependency_and_require():
    decl = ComputedField(id="area", label="x", unit="m²", function="f", depends_on=["project.scale"])
    m, n = model_with({})
    rv = resolve_field(m, n, decl, lambda ctx: None)
    assert rv.missing == ["project.scale"]
    m2 = m.model_copy(update={"project": ProjectData(id=1, domain_id="demo", name="t", properties={"scale": 2})})
    from app.domain.qcore.computed import ComputedResult

    rv2 = resolve_field(m2, n, decl, lambda ctx: ComputedResult(value=ctx.get("project.scale") * 10))
    assert rv2.value == 20.0
    resolved = m.with_resolved({"1": {"area": rv2}})
    assert require(resolved, 1, "area") == 20.0
