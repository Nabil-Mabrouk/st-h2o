"""Champs calculés surchargeables : résolution des modes calculé / saisi / ignoré (qcore 4.6)."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Mapping

from . import results, units
from .graph import NodeData, ProjectModel, ResolvedValue
from .manifest import ComputedField, DomainManifest, iter_fields
from .results import Diagnostic, Ref


@dataclass(frozen=True)
class ComputedContext:
    """Lecture seule : ce qu'une fonction de champ calculé peut consulter."""

    node: NodeData
    project: Mapping[str, Any]
    model: ProjectModel
    units: Any = units

    def get(self, field_id: str, default: Any = None) -> Any:
        """Propriété du nœud (`champ`) ou de l'étude (`project.champ`)."""
        if field_id.startswith("project."):
            return self.project.get(field_id.removeprefix("project."), default)
        return self.node.properties.get(field_id, default)


@dataclass
class ComputedResult:
    value: float | None
    # Données manquantes constatées par la fonction elle-même (exigence
    # conditionnelle) ; la valeur résolue est alors None.
    missing: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    # Avertissements et informations (jamais d'erreur), sans refs : qcore
    # ajoute la référence du champ.
    diagnostics: list[Diagnostic] = field(default_factory=list)
    inputs: dict[str, Any] = field(default_factory=dict)


ComputedFunction = Callable[[ComputedContext], ComputedResult]


class ComputedFieldError(ValueError):
    """Stockage d'un champ calculé incompatible avec sa déclaration."""


def _present(value: Any) -> bool:
    return value is not None


def resolve_field(
    model: ProjectModel, node: NodeData, decl: ComputedField, fn: ComputedFunction
) -> ResolvedValue:
    stored = node.properties.get(decl.id)
    if stored is None:
        stored = {}
    if not isinstance(stored, dict):
        raise ComputedFieldError(f"{decl.id} : stockage invalide {stored!r}")
    mode = stored.get("mode", "computed")

    if mode == "entered":
        if not decl.overridable:
            raise ComputedFieldError(f"{decl.id} : la saisie n'est pas permise")
        value = stored.get("value")
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ComputedFieldError(f"{decl.id} : valeur saisie manquante ou non numérique")
        return ResolvedValue(value=float(value), unit=decl.unit, origin="entered")

    if mode == "ignored":
        if not decl.allow_ignore:
            raise ComputedFieldError(f"{decl.id} : ce champ ne peut pas être ignoré")
        return ResolvedValue(value=0.0, unit=decl.unit, origin="ignored", assumptions=["FIELD_IGNORED"])

    if mode != "computed":
        raise ComputedFieldError(f"{decl.id} : mode inconnu {mode!r}")

    ctx = ComputedContext(node=node, project=MappingProxyType(dict(model.project.properties)), model=model)
    missing = [dep for dep in decl.depends_on if not _present(ctx.get(dep))]
    if missing:
        return ResolvedValue(value=None, unit=decl.unit, origin="computed", missing=missing)
    out = fn(ctx)
    if any(d.severity == "error" for d in out.diagnostics):
        raise ComputedFieldError(f"{decl.id} : une fonction de calcul ne renvoie pas d'erreur")
    return ResolvedValue(
        value=None if out.value is None or out.missing else float(out.value),
        unit=decl.unit,
        origin="computed",
        missing=list(out.missing),
        assumptions=list(out.assumptions),
        diagnostics=list(out.diagnostics),
        inputs=dict(out.inputs),
    )


def computed_fields(manifest: DomainManifest, node_type: str) -> list[ComputedField]:
    try:
        nt = manifest.node_type(node_type)
    except KeyError:
        return []
    return [f for f in iter_fields(nt.groups) if isinstance(f, ComputedField)]


def resolve_all(
    model: ProjectModel, manifest: DomainManifest, functions: Mapping[str, ComputedFunction]
) -> ProjectModel:
    """Copie du modèle avec tous les champs calculés résolus."""
    resolved: dict[str, dict[str, ResolvedValue]] = {}
    for node in model.nodes:
        for decl in computed_fields(manifest, node.type):
            resolved.setdefault(str(node.id), {})[decl.id] = resolve_field(
                model, node, decl, functions[decl.function]
            )
    return model.with_resolved(resolved)


def require(model: ProjectModel, node_id: int, field_id: str) -> float | Diagnostic:
    """Valeur résolue utilisable, ou diagnostic MISSING_INPUT (qcore 5.5)."""
    rv = model.resolved_value(node_id, field_id)
    if rv is not None and rv.value is not None:
        return rv.value
    missing = rv.missing if rv is not None else []
    detail = f" : à renseigner {', '.join(missing)}" if missing else ""
    return results.error(
        "MISSING_INPUT",
        "incomplete",
        f"La valeur de « {field_id} » ne peut pas être calculée{detail}.",
        [Ref(kind="node", id=node_id, field=field_id)],
        field=field_id,
        missing=missing,
    )


def unresolved_inputs(model: ProjectModel) -> list[Diagnostic]:
    """MISSING_INPUT pour chaque champ calculé, en mode calculé, resté sans valeur."""
    out: list[Diagnostic] = []
    for node_id, fields in sorted(model.resolved.items(), key=lambda kv: int(kv[0])):
        for field_id, rv in sorted(fields.items()):
            if rv.origin == "computed" and rv.value is None:
                d = require(model, int(node_id), field_id)
                assert isinstance(d, Diagnostic)
                out.append(d)
    return out


def resolved_notes(model: ProjectModel) -> tuple[list[Diagnostic], list[Diagnostic]]:
    """(diagnostics, hypothèses) issus des champs calculés résolus.

    Les hypothèses de même code sont regroupées en un seul diagnostic `info`
    qui cite tous les champs concernés. Les diagnostics des fonctions
    reçoivent la référence de leur champ.
    """
    diagnostics: list[Diagnostic] = []
    grouped: dict[str, list[Ref]] = {}
    for node_id, fields in sorted(model.resolved.items(), key=lambda kv: int(kv[0])):
        for field_id, rv in sorted(fields.items()):
            ref = Ref(kind="node", id=int(node_id), field=field_id)
            for code in rv.assumptions:
                grouped.setdefault(code, []).append(ref)
            for d in rv.diagnostics:
                diagnostics.append(d.model_copy(update={"refs": [*d.refs, ref]}))
    assumptions = [results.info(code, f"Hypothèse appliquée : {code}.", refs) for code, refs in grouped.items()]
    return diagnostics, assumptions
