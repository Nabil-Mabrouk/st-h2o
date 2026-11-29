"""Validation des propriétés contre le manifeste (qcore 4.4)."""

import math

import pytest

from app.domain.qcore.manifest import (
    BooleanField,
    CollectionField,
    ComputedField,
    FieldGroup,
    LibraryRefField,
    NodeRefField,
    NumberField,
    Option,
    QuantityField,
    SelectField,
    StringField,
)
from app.domain.qcore.validation import PropertiesError, RefChecker, library_refs, merge, validate_properties

GROUPS = [FieldGroup(id="g", label="g", fields=[
    QuantityField(id="q", label="q", unit="L"),
    NumberField(id="n", label="n", min=0, max=1),
    StringField(id="s", label="s", max_length=5),
    BooleanField(id="b", label="b"),
    SelectField(id="sel", label="sel", options=[Option(value="A", label="a")]),
    LibraryRefField(id="lib", label="lib", library_id="things"),
    NodeRefField(id="node", label="node", node_types=["T"]),
    CollectionField(id="rows", label="rows", max_items=2, fields=[
        LibraryRefField(id="item", label="i", library_id="things"), NumberField(id="v", label="v")]),
    ComputedField(id="c", label="c", unit="L/h", function="f", allow_ignore=False),
])]
REFS = RefChecker(library_item=lambda i, lib: i == 7 and lib == "things", node=lambda i, types: i == 3 and "T" in types)


def errors_of(props):
    with pytest.raises(PropertiesError) as e:
        validate_properties(GROUPS, props, refs=REFS)
    return {".".join(map(str, err.loc)): err.msg for err in e.value.errors}


def test_valid_properties_pass():
    validate_properties(GROUPS, {"q": 2.5, "n": 0.5, "s": "abc", "b": True, "sel": "A", "lib": 7, "node": 3,
                                 "rows": [{"item": 7, "v": 1}], "c": {"mode": "entered", "value": 4}}, refs=REFS)
    validate_properties(GROUPS, {"c": {"mode": "computed"}}, refs=REFS)
    validate_properties(GROUPS, {"c": {}}, refs=REFS)


@pytest.mark.parametrize("props, loc, fragment", [
    ({"zz": 1}, "properties.zz", "champ inconnu"),
    ({"q": -1}, "properties.q", "≥ 0"),
    ({"q": math.inf}, "properties.q", "nombre fini"),
    ({"q": True}, "properties.q", "nombre fini"),
    ({"q": "3"}, "properties.q", "nombre fini"),
    ({"n": 2}, "properties.n", "≤ 1"),
    ({"s": "abcdef"}, "properties.s", "au plus 5"),
    ({"b": 1}, "properties.b", "booléen"),
    ({"sel": "B"}, "properties.sel", "option inconnue"),
    ({"lib": 8}, "properties.lib", "introuvable"),
    ({"node": 4}, "properties.node", "nœud introuvable"),
    ({"rows": [{"item": 7}, {"item": 7}, {"item": 7}]}, "properties.rows", "au plus 2"),
    ({"rows": [{"item": 9}]}, "properties.rows.0.item", "introuvable"),
    ({"rows": [{"x": 1}]}, "properties.rows.0.x", "champ inconnu"),
    ({"c": {"mode": "entered"}}, "properties.c.value", "nombre fini"),
    ({"c": {"mode": "entered", "value": -1}}, "properties.c.value", "≥ 0"),
    ({"c": {"mode": "ignored"}}, "properties.c.mode", "ne peut pas être ignoré"),
    ({"c": {"mode": "guess"}}, "properties.c.mode", "mode inconnu"),
    ({"c": {"mode": "computed", "value": 3}}, "properties.c.value", "pas de valeur"),
    ({"c": 5}, "properties.c", "objet"),
])
def test_invalid_properties_are_rejected_with_location(props, loc, fragment):
    errs = errors_of(props)
    assert loc in errs and fragment in errs[loc], errs


def test_all_errors_are_collected():
    assert len(errors_of({"zz": 1, "q": -1, "sel": "B"})) == 3


def test_merge_null_removes_key_and_absent_is_not_zero():
    assert merge({"a": 1, "b": 2}, {"a": None, "c": 0}) == {"b": 2, "c": 0}
    assert merge({}, {"rows": [{"item": 7, "v": None}]}) == {"rows": [{"item": 7}]}
    assert merge({"a": 1}, None) == {"a": 1}


def test_library_refs_found_in_fields_and_collections():
    assert library_refs(GROUPS, {"lib": 7, "rows": [{"item": 8}, {"v": 1}], "q": 3}) == {7, 8}
