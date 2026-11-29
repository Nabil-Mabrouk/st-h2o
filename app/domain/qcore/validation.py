"""Validation des propriétés contre le manifeste (qcore 4.4).

Fonctions pures : les vérifications qui demandent la base (élément de
bibliothèque visible, nœud de la même étude) passent par un `RefChecker`
fourni par le service.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Iterable

from .manifest import (
    BooleanField,
    CollectionField,
    ComputedField,
    FieldGroup,
    LibraryRefField,
    NodeRefField,
    NumberField,
    QuantityField,
    SelectField,
    StringField,
    fields_by_id,
)

Loc = tuple[str | int, ...]


@dataclass
class FieldError:
    loc: Loc
    msg: str

    def as_dict(self) -> dict[str, Any]:
        return {"loc": list(self.loc), "msg": self.msg, "type": "value_error"}


class PropertiesError(ValueError):
    def __init__(self, errors: list[FieldError]):
        super().__init__("; ".join(f"{'.'.join(map(str, e.loc))}: {e.msg}" for e in errors))
        self.errors = errors


@dataclass(frozen=True)
class RefChecker:
    """Accès à la base nécessaire à la validation, fourni par le service."""

    library_item: Callable[[int, str], bool] = lambda item_id, library_id: False
    node: Callable[[int, list[str]], bool] = lambda node_id, node_types: False


def merge(current: dict[str, Any], patch: dict[str, Any] | None) -> dict[str, Any]:
    """Applique un PATCH de propriétés : `None` supprime la clé (absent ≠ zéro)."""
    out = dict(current or {})
    for k, v in (patch or {}).items():
        if v is None:
            out.pop(k, None)
        elif isinstance(v, list):
            # Dans une collection aussi, une valeur nulle est une valeur absente.
            out[k] = [{ik: iv for ik, iv in item.items() if iv is not None} if isinstance(item, dict) else item
                      for item in v]
        else:
            out[k] = v
    return out


def _is_number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _bounds(v: float, lo: float | None, hi: float | None) -> str | None:
    if lo is not None and v < lo:
        return f"doit être ≥ {lo:g}"
    if hi is not None and v > hi:
        return f"doit être ≤ {hi:g}"
    return None


def _check_value(f: Any, v: Any, loc: Loc, refs: RefChecker, errors: list[FieldError]) -> None:
    if isinstance(f, (QuantityField, NumberField)):
        if not _is_number(v):
            errors.append(FieldError(loc, "nombre fini attendu"))
        elif (msg := _bounds(float(v), f.min, f.max)) is not None:
            errors.append(FieldError(loc, msg))
    elif isinstance(f, StringField):
        if not isinstance(v, str):
            errors.append(FieldError(loc, "texte attendu"))
        elif len(v) > f.max_length:
            errors.append(FieldError(loc, f"au plus {f.max_length} caractères"))
    elif isinstance(f, BooleanField):
        if not isinstance(v, bool):
            errors.append(FieldError(loc, "booléen attendu"))
    elif isinstance(f, SelectField):
        if v not in {o.value for o in f.options}:
            errors.append(FieldError(loc, f"option inconnue {v!r}"))
    elif isinstance(f, LibraryRefField):
        if not isinstance(v, int) or isinstance(v, bool) or not refs.library_item(v, f.library_id):
            errors.append(FieldError(loc, f"élément introuvable dans la bibliothèque {f.library_id}"))
    elif isinstance(f, NodeRefField):
        if not isinstance(v, int) or isinstance(v, bool) or not refs.node(v, f.node_types):
            errors.append(FieldError(loc, "nœud introuvable dans l'étude ou de type non permis"))
    elif isinstance(f, CollectionField):
        if not isinstance(v, list):
            errors.append(FieldError(loc, "liste attendue"))
            return
        if len(v) > f.max_items:
            errors.append(FieldError(loc, f"au plus {f.max_items} éléments"))
        sub = {c.id: c for c in f.fields}
        for i, item in enumerate(v):
            if not isinstance(item, dict):
                errors.append(FieldError((*loc, i), "objet attendu"))
                continue
            for k, iv in item.items():
                if k not in sub:
                    errors.append(FieldError((*loc, i, k), "champ inconnu"))
                elif iv is not None:
                    _check_value(sub[k], iv, (*loc, i, k), refs, errors)
    elif isinstance(f, ComputedField):
        _check_computed(f, v, loc, errors)


def _check_computed(f: ComputedField, v: Any, loc: Loc, errors: list[FieldError]) -> None:
    if not isinstance(v, dict):
        errors.append(FieldError(loc, "objet {mode, value} attendu"))
        return
    unknown = set(v) - {"mode", "value"}
    if unknown:
        errors.append(FieldError(loc, f"clés inconnues {sorted(unknown)}"))
    mode = v.get("mode", "computed")
    if mode == "computed":
        if "value" in v:
            errors.append(FieldError((*loc, "value"), "pas de valeur en mode calculé"))
    elif mode == "entered":
        if not f.overridable:
            errors.append(FieldError((*loc, "mode"), "la saisie n'est pas permise"))
        val = v.get("value")
        if not _is_number(val):
            errors.append(FieldError((*loc, "value"), "nombre fini attendu"))
        elif (msg := _bounds(float(val), f.min, None)) is not None:
            errors.append(FieldError((*loc, "value"), msg))
    elif mode == "ignored":
        if not f.allow_ignore:
            errors.append(FieldError((*loc, "mode"), "ce champ ne peut pas être ignoré"))
        if "value" in v:
            errors.append(FieldError((*loc, "value"), "pas de valeur en mode ignoré"))
    else:
        errors.append(FieldError((*loc, "mode"), f"mode inconnu {mode!r}"))


def validate_properties(groups: Iterable[FieldGroup], props: dict[str, Any], *, loc: Loc = ("properties",),
                        refs: RefChecker = RefChecker()) -> None:
    """Lève PropertiesError si une propriété est inconnue ou invalide.

    `required` n'est pas vérifié ici : une étude incomplète s'enregistre
    (qcore 4.4) ; les champs requis sont contrôlés au lancement d'un run.
    """
    if not isinstance(props, dict):
        raise PropertiesError([FieldError(loc, "objet attendu")])
    fields = fields_by_id(groups)
    errors: list[FieldError] = []
    for k, v in props.items():
        if k not in fields:
            errors.append(FieldError((*loc, k), "champ inconnu"))
        elif v is not None:
            _check_value(fields[k], v, (*loc, k), refs, errors)
    if errors:
        raise PropertiesError(errors)


def library_refs(groups: Iterable[FieldGroup], props: dict[str, Any]) -> set[int]:
    """Identifiants d'éléments de bibliothèque cités par des propriétés."""
    out: set[int] = set()
    for f in fields_by_id(groups).values():
        v = props.get(f.id)
        if v is None:
            continue
        if isinstance(f, LibraryRefField) and isinstance(v, int):
            out.add(v)
        elif isinstance(f, CollectionField) and isinstance(v, list):
            for item in v:
                if not isinstance(item, dict):
                    continue
                for c in f.fields:
                    iv = item.get(c.id)
                    if isinstance(c, LibraryRefField) and isinstance(iv, int):
                        out.add(iv)
    return out
