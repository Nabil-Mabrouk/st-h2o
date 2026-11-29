"""Lancement d'un calcul sans base de données (qcore 6.2, étapes 1 à 4).

`execute` enchaîne ce que fera le service au lancement d'un run : résolution
des champs calculés, contrôle des champs requis et des champs calculés
incalculables, puis appel du solveur. Les tests d'un domaine l'utilisent pour
exercer exactement ce chemin.
"""

from __future__ import annotations

from typing import Any, Iterable

from . import results
from .computed import resolve_all, unresolved_inputs
from .graph import ProjectModel
from .manifest import CollectionField, ComputedField, DomainManifest, FieldGroup, iter_fields
from .registry import DomainDefinition
from .results import Diagnostic, Ref, RefKind, RunResult


def _is_missing(field: Any, value: Any) -> bool:
    if value is None:
        return True
    if isinstance(field, CollectionField):
        return not isinstance(value, list) or len(value) == 0
    if isinstance(value, str):
        return value.strip() == ""
    return False


def _label(field: Any) -> str:
    """Libellé français du champ (le message du moteur est en français)."""
    label = field.label
    return label if isinstance(label, str) else label.get("fr") or label.get("en") or field.id


def _missing_in(groups: Iterable[FieldGroup], props: dict[str, Any], kind: RefKind, oid: int,
                where: str) -> list[Diagnostic]:
    out = []
    for f in iter_fields(groups):
        if not f.required or isinstance(f, ComputedField):
            continue
        if _is_missing(f, props.get(f.id)):
            out.append(results.error(
                "MISSING_REQUIRED_FIELD", "incomplete",
                f"Champ requis non renseigné : {_label(f)} ({where}).",
                [Ref(kind=kind, id=oid, field=f.id)], field=f.id,
            ))
    return out


def check_required(model: ProjectModel, manifest: DomainManifest) -> list[Diagnostic]:
    """MISSING_REQUIRED_FIELD pour chaque champ `required` absent (qcore 4.4).

    Une collection requise doit contenir au moins un élément.
    """
    out = _missing_in(manifest.project_groups, model.project.properties, "project", model.project.id, "étude")
    systems = {t.id: t for t in manifest.system_types}
    for s in model.systems:
        if s.type in systems:
            out += _missing_in(systems[s.type].groups, s.properties, "system", s.id, s.name)
    nodes = {t.id: t for t in manifest.node_types}
    for n in model.nodes:
        if n.type in nodes:
            out += _missing_in(nodes[n.type].groups, n.properties, "node", n.id, n.name)
    edges = {t.id: t for t in manifest.edge_types}
    for e in model.edges:
        if e.type in edges:
            out += _missing_in(edges[e.type].groups, e.properties, "edge", e.id, e.type)
    if manifest.sequence is not None:
        for q in model.sequences:
            out += _missing_in(manifest.sequence.groups, q.properties, "sequence", q.id, q.name)
            for st in q.steps:
                out += _missing_in(manifest.sequence.step_groups, st.properties, "step", st.id,
                                   f"{q.name} #{st.position}")
    libraries = {lib.id: lib for lib in manifest.libraries}
    for item in model.library:
        if item.library_id in libraries:
            out += _missing_in(libraries[item.library_id].groups, item.properties, "library_item", item.id,
                               item.key)
    return out


def execute(defn: DomainDefinition, model: ProjectModel) -> RunResult:
    """Résout, contrôle les entrées, puis appelle le solveur du domaine.

    Toutes les lacunes de saisie (champs requis, champs calculés
    incalculables) sont signalées ensemble ; le solveur n'est appelé que si
    aucune n'est trouvée.
    """
    resolved = resolve_all(model, defn.manifest, defn.computed)
    gaps = check_required(resolved, defn.manifest) + unresolved_inputs(resolved)
    if gaps:
        return results.build_result(gaps, meta={"engine_version": defn.engine_version})
    out = defn.solver(resolved)
    return out.model_copy(update={"meta": {**out.meta, "engine_version": defn.engine_version}})
