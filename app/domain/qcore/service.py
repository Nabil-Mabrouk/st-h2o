"""Service de qcore : études, bibliothèque, runs (qcore 3.3, 6.4, 6.6).

Toute lecture et toute écriture sont filtrées par propriétaire ; une
ressource d'une autre personne est introuvable (404). Toute écriture sur une
étude incrémente sa révision dans la même transaction et accepte
`expected_revision` (409 si elle ne correspond plus).
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Iterable

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models import User, UserRole

from . import results
from .computed import ComputedFieldError, resolve_all
from .execution import execute
from .graph import (
    ComponentData,
    EdgeData,
    LibraryItemData,
    NodeData,
    ProjectData,
    ProjectModel,
    SequenceData,
    StepData,
    SystemData,
    input_hash,
)
from .manifest import DomainManifest, FieldGroup
from .models import (
    QcComposition,
    QcEdge,
    QcLibraryItem,
    QcNode,
    QcProject,
    QcRun,
    QcSequence,
    QcSequenceStep,
    QcSystem,
)
from .registry import DomainDefinition, registry
from .results import RunResult
from .validation import PropertiesError, RefChecker, library_refs, merge, validate_properties

log = logging.getLogger(__name__)

MAX_NODES = 500


# --- Erreurs du service ---------------------------------------------------------
class ServiceError(Exception):
    status = 400

    def __init__(self, detail: Any):
        super().__init__(str(detail))
        self.detail = detail


class NotFound(ServiceError):
    status = 404


class Conflict(ServiceError):
    status = 409


class Invalid(ServiceError):
    status = 422


class Forbidden(ServiceError):
    status = 403


def _invalid(loc: list, msg: str) -> Invalid:
    return Invalid([{"loc": loc, "msg": msg, "type": "value_error"}])


def _validate(groups: Iterable[FieldGroup], props: dict[str, Any], loc: tuple, refs: RefChecker) -> None:
    try:
        validate_properties(groups, props, loc=loc, refs=refs)
    except PropertiesError as e:
        raise Invalid([err.as_dict() for err in e.errors]) from None


# --- Domaine et étude ----------------------------------------------------------
def domain_of(domain_id: str) -> DomainDefinition:
    try:
        return registry.get(domain_id)
    except KeyError:
        raise NotFound(f"domaine inconnu : {domain_id}") from None


async def owned_project(db: AsyncSession, user: User, pid: int) -> QcProject:
    p = await db.get(QcProject, pid)
    if p is None or p.owner_id != user.id:
        raise NotFound("étude introuvable")
    return p


def check_revision(project: QcProject, expected: int | None) -> None:
    if expected is not None and expected != project.revision:
        raise Conflict({"message": "révision périmée", "expected": expected, "current": project.revision})


def bump(project: QcProject) -> None:
    project.revision = (project.revision or 0) + 1


async def _children(db: AsyncSession, model, pid: int) -> list:
    return list((await db.execute(select(model).where(model.project_id == pid).order_by(model.id))).scalars())


async def _owned_child(db: AsyncSession, model, project: QcProject, oid: int):
    obj = await db.get(model, oid)
    if obj is None or obj.project_id != project.id:
        raise NotFound("objet introuvable")
    return obj


async def _steps(db: AsyncSession, sequence_ids: list[int]) -> list[QcSequenceStep]:
    if not sequence_ids:
        return []
    q = select(QcSequenceStep).where(QcSequenceStep.sequence_id.in_(sequence_ids)).order_by(
        QcSequenceStep.sequence_id, QcSequenceStep.position)
    return list((await db.execute(q)).scalars())


# --- Vérification des références ---------------------------------------------------
async def _visible_items(db: AsyncSession, user: User, domain_id: str) -> dict[int, QcLibraryItem]:
    q = select(QcLibraryItem).where(QcLibraryItem.domain_id == domain_id,
                                    or_(QcLibraryItem.owner_id.is_(None), QcLibraryItem.owner_id == user.id))
    return {i.id: i for i in (await db.execute(q)).scalars()}


async def ref_checker(db: AsyncSession, user: User, project: QcProject) -> RefChecker:
    items = await _visible_items(db, user, project.domain_id)
    nodes = {n.id: n.type for n in await _children(db, QcNode, project.id)}
    return RefChecker(
        library_item=lambda iid, lib: iid in items and items[iid].library_id == lib,
        node=lambda nid, types: nid in nodes and nodes[nid] in types,
    )


# --- Études ----------------------------------------------------------------------
async def list_projects(db: AsyncSession, user: User) -> list[dict[str, Any]]:
    q = select(QcProject).where(QcProject.owner_id == user.id).order_by(QcProject.updated_at.desc(), QcProject.id)
    out = []
    for p in (await db.execute(q)).scalars():
        last = await _last_run(db, p.id)
        out.append({**_project_summary(p), "last_run": _run_summary(last, None) if last else None})
    return out


def _project_summary(p: QcProject) -> dict[str, Any]:
    return {"id": p.id, "domain_id": p.domain_id, "name": p.name, "description": p.description,
            "revision": p.revision, "created_at": p.created_at, "updated_at": p.updated_at}


async def create_project(db: AsyncSession, user: User, *, domain_id: str, name: str,
                         description: str | None, properties: dict[str, Any] | None) -> QcProject:
    defn = domain_of(domain_id)
    p = QcProject(owner_id=user.id, domain_id=domain_id, name=name, description=description, properties={},
                  revision=1)
    props = merge({}, properties)
    _validate(defn.manifest.project_groups, props, ("properties",),
              RefChecker(library_item=_item_lookup(await _visible_items(db, user, domain_id))))
    p.properties = props
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return p


def _item_lookup(items: dict[int, QcLibraryItem]):
    return lambda iid, lib: iid in items and items[iid].library_id == lib


async def update_project(db: AsyncSession, user: User, pid: int, *, expected_revision: int | None,
                         name: str | None, description: str | None, properties: dict[str, Any] | None,
                         fields_set: set[str]) -> QcProject:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    defn = domain_of(p.domain_id)
    if "name" in fields_set and name is not None:
        p.name = name
    if "description" in fields_set:
        p.description = description
    if properties is not None:
        props = merge(p.properties, properties)
        _validate(defn.manifest.project_groups, props, ("properties",), await ref_checker(db, user, p))
        p.properties = props
    bump(p)
    await db.commit()
    await db.refresh(p)
    return p


async def delete_project(db: AsyncSession, user: User, pid: int, expected_revision: int | None) -> None:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    seq_ids = [s.id for s in await _children(db, QcSequence, pid)]
    if seq_ids:
        await db.execute(delete(QcSequenceStep).where(QcSequenceStep.sequence_id.in_(seq_ids)))
    for model in (QcSequence, QcEdge, QcRun):
        await db.execute(delete(model).where(model.project_id == pid))
    await db.execute(delete(QcNode).where(QcNode.project_id == pid))
    await db.execute(delete(QcSystem).where(QcSystem.project_id == pid))
    await db.delete(p)
    await db.commit()


# --- Systèmes -----------------------------------------------------------------------
def _system_type(m: DomainManifest, type_id: str):
    for t in m.system_types:
        if t.id == type_id:
            return t
    raise _invalid(["body", "type"], f"type de système inconnu {type_id!r}")


async def create_system(db, user, pid, *, expected_revision, type_, name, position, properties) -> QcSystem:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    st = _system_type(domain_of(p.domain_id).manifest, type_)
    props = merge({}, properties)
    _validate(st.groups, props, ("properties",), await ref_checker(db, user, p))
    if position is None:
        position = len(await _children(db, QcSystem, pid))
    s = QcSystem(project_id=pid, type=type_, name=name, position=position, properties=props)
    db.add(s)
    bump(p)
    await db.commit()
    await db.refresh(s)
    return s


async def update_system(db, user, pid, sid, *, expected_revision, name, position, properties) -> QcSystem:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    s = await _owned_child(db, QcSystem, p, sid)
    if name is not None:
        s.name = name
    if position is not None:
        s.position = position
    if properties is not None:
        props = merge(s.properties, properties)
        _validate(_system_type(domain_of(p.domain_id).manifest, s.type).groups, props, ("properties",),
                  await ref_checker(db, user, p))
        s.properties = props
    bump(p)
    await db.commit()
    await db.refresh(s)
    return s


async def delete_system(db, user, pid, sid, expected_revision) -> None:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    s = await _owned_child(db, QcSystem, p, sid)
    refs = [{"kind": "node", "id": n.id} for n in await _children(db, QcNode, pid) if n.system_id == sid]
    refs += [{"kind": "sequence", "id": q.id} for q in await _children(db, QcSequence, pid) if q.system_id == sid]
    if refs:
        raise Conflict({"message": "le système est encore utilisé", "references": refs})
    await db.delete(s)
    bump(p)
    await db.commit()


async def reorder_system(db, user, pid, sid, *, expected_revision, node_ids: list[int]) -> list[QcNode]:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    await _owned_child(db, QcSystem, p, sid)
    nodes = {n.id: n for n in await _children(db, QcNode, pid) if n.system_id == sid}
    if sorted(node_ids) != sorted(nodes) or len(set(node_ids)) != len(node_ids):
        raise _invalid(["body", "node_ids"], "la liste doit contenir exactement les nœuds du système")
    for i, nid in enumerate(node_ids):
        nodes[nid].position = i
    bump(p)
    await db.commit()
    return [nodes[n] for n in node_ids]


# --- Nœuds -----------------------------------------------------------------------------
def _node_type(m: DomainManifest, type_id: str):
    try:
        return m.node_type(type_id)
    except KeyError:
        raise _invalid(["body", "type"], f"type de nœud inconnu {type_id!r}") from None


async def _check_node_system(db, p: QcProject, nt, system_id: int | None) -> None:
    if nt.in_system and system_id is None:
        raise _invalid(["body", "system_id"], f"un nœud {nt.id} appartient à un système")
    if not nt.in_system and system_id is not None:
        raise _invalid(["body", "system_id"], f"un nœud {nt.id} est hors système")
    if system_id is not None:
        s = await db.get(QcSystem, system_id)
        if s is None or s.project_id != p.id:
            raise _invalid(["body", "system_id"], "système introuvable dans l'étude")


async def create_node(db, user, pid, *, expected_revision, type_, name, system_id, properties) -> QcNode:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    nt = _node_type(domain_of(p.domain_id).manifest, type_)
    existing = await _children(db, QcNode, pid)
    if len(existing) >= MAX_NODES:
        raise _invalid(["body"], f"au plus {MAX_NODES} nœuds par étude")
    await _check_node_system(db, p, nt, system_id)
    props = merge({}, properties)
    _validate(nt.groups, props, ("properties",), await ref_checker(db, user, p))
    position = len([n for n in existing if n.system_id == system_id])
    n = QcNode(project_id=pid, type=type_, name=name, system_id=system_id, position=position, properties=props)
    db.add(n)
    bump(p)
    await db.commit()
    await db.refresh(n)
    return n


async def _apply_node_patch(db, user, p, n: QcNode, *, name=None, system_id=None, properties=None,
                            fields_set: frozenset[str] | set[str] = frozenset(), checker=None, loc=("properties",)) -> None:
    nt = _node_type(domain_of(p.domain_id).manifest, n.type)
    if name is not None:
        n.name = name
    if "system_id" in fields_set and system_id != n.system_id:
        await _check_node_system(db, p, nt, system_id)
        n.system_id = system_id
    if properties is not None:
        props = merge(n.properties, properties)
        _validate(nt.groups, props, loc, checker or await ref_checker(db, user, p))
        n.properties = props


async def update_node(db, user, pid, nid, *, expected_revision, name, system_id, properties, fields_set) -> QcNode:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    n = await _owned_child(db, QcNode, p, nid)
    await _apply_node_patch(db, user, p, n, name=name, system_id=system_id, properties=properties,
                            fields_set=fields_set)
    bump(p)
    await db.commit()
    await db.refresh(n)
    return n


async def bulk_update_nodes(db, user, pid, *, expected_revision, items: list[tuple[int, dict[str, Any]]]
                            ) -> list[QcNode]:
    """Modification groupée (vue tableau) : une transaction, une révision."""
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    checker = await ref_checker(db, user, p)
    nodes = {n.id: n for n in await _children(db, QcNode, pid)}
    errors: list[dict[str, Any]] = []
    touched = []
    for i, (nid, props) in enumerate(items):
        if nid not in nodes:
            errors.append({"loc": ["body", i, "id"], "msg": "nœud introuvable", "type": "value_error"})
            continue
        try:
            await _apply_node_patch(db, user, p, nodes[nid], properties=props, checker=checker,
                                    loc=("body", i, "properties"))
            touched.append(nodes[nid])
        except Invalid as e:
            errors += e.detail
    if errors:
        await db.rollback()
        raise Invalid(errors)
    bump(p)
    await db.commit()
    for n in touched:
        await db.refresh(n)
    return touched


async def delete_node(db, user, pid, nid, expected_revision) -> None:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    n = await _owned_child(db, QcNode, p, nid)
    refs = [{"kind": "edge", "id": e.id} for e in await _children(db, QcEdge, pid)
            if nid in (e.source_node_id, e.target_node_id)]
    seq_ids = [q.id for q in await _children(db, QcSequence, pid)]
    refs += [{"kind": "step", "id": s.id, "sequence_id": s.sequence_id} for s in await _steps(db, seq_ids)
             if s.node_id == nid]
    if refs:
        raise Conflict({"message": "le nœud est encore utilisé", "references": refs})
    await db.delete(n)
    bump(p)
    await db.commit()


# --- Liaisons ---------------------------------------------------------------------------
async def create_edge(db, user, pid, *, expected_revision, type_, source_id, target_id, properties) -> QcEdge:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    m = domain_of(p.domain_id).manifest
    try:
        et = m.edge_type(type_)
    except KeyError:
        raise _invalid(["body", "type"], f"type de liaison inconnu {type_!r}") from None
    nodes = {n.id: n for n in await _children(db, QcNode, pid)}
    errors = []
    if source_id not in nodes:
        errors.append({"loc": ["body", "source_id"], "msg": "nœud introuvable dans l'étude", "type": "value_error"})
    if target_id not in nodes:
        errors.append({"loc": ["body", "target_id"], "msg": "nœud introuvable dans l'étude", "type": "value_error"})
    if errors:
        raise Invalid(errors)
    if source_id == target_id:
        raise _invalid(["body", "target_id"], "une liaison ne relie pas un nœud à lui-même")
    if nodes[source_id].type not in et.source_types:
        raise _invalid(["body", "source_id"], f"type de source non permis pour {et.id}")
    if nodes[target_id].type not in et.target_types:
        raise _invalid(["body", "target_id"], f"type de destination non permis pour {et.id}")
    if et.max_out_per_source is not None:
        count = sum(1 for e in await _children(db, QcEdge, pid) if e.type == type_ and e.source_node_id == source_id)
        if count >= et.max_out_per_source:
            raise _invalid(["body", "source_id"], f"au plus {et.max_out_per_source} liaison(s) {et.id} par source")
    props = merge({}, properties)
    _validate(et.groups, props, ("properties",), await ref_checker(db, user, p))
    e = QcEdge(project_id=pid, type=type_, source_node_id=source_id, target_node_id=target_id, properties=props)
    db.add(e)
    bump(p)
    await db.commit()
    await db.refresh(e)
    return e


async def update_edge(db, user, pid, eid, *, expected_revision, properties) -> QcEdge:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    e = await _owned_child(db, QcEdge, p, eid)
    if properties is not None:
        props = merge(e.properties, properties)
        _validate(domain_of(p.domain_id).manifest.edge_type(e.type).groups, props, ("properties",),
                  await ref_checker(db, user, p))
        e.properties = props
    bump(p)
    await db.commit()
    await db.refresh(e)
    return e


async def delete_edge(db, user, pid, eid, expected_revision) -> None:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    e = await _owned_child(db, QcEdge, p, eid)
    await db.delete(e)
    bump(p)
    await db.commit()


# --- Séquences ---------------------------------------------------------------------------
def _sequence_schema(m: DomainManifest):
    if m.sequence is None:
        raise _invalid(["body"], "ce domaine n'a pas de séquences")
    return m.sequence


async def create_sequence(db, user, pid, *, expected_revision, system_id, name, properties) -> QcSequence:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    schema = _sequence_schema(domain_of(p.domain_id).manifest)
    s = await db.get(QcSystem, system_id)
    if s is None or s.project_id != pid:
        raise _invalid(["body", "system_id"], "système introuvable dans l'étude")
    props = merge({}, properties)
    _validate(schema.groups, props, ("properties",), await ref_checker(db, user, p))
    position = len([q for q in await _children(db, QcSequence, pid) if q.system_id == system_id])
    q = QcSequence(project_id=pid, system_id=system_id, name=name, position=position, properties=props)
    db.add(q)
    bump(p)
    await db.commit()
    await db.refresh(q)
    return q


async def update_sequence(db, user, pid, qid, *, expected_revision, name, position, properties) -> QcSequence:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    q = await _owned_child(db, QcSequence, p, qid)
    if name is not None:
        q.name = name
    if position is not None:
        q.position = position
    if properties is not None:
        props = merge(q.properties, properties)
        _validate(_sequence_schema(domain_of(p.domain_id).manifest).groups, props, ("properties",),
                  await ref_checker(db, user, p))
        q.properties = props
    bump(p)
    await db.commit()
    await db.refresh(q)
    return q


async def delete_sequence(db, user, pid, qid, expected_revision) -> None:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    q = await _owned_child(db, QcSequence, p, qid)
    await db.execute(delete(QcSequenceStep).where(QcSequenceStep.sequence_id == qid))
    await db.delete(q)
    bump(p)
    await db.commit()


async def replace_steps(db, user, pid, qid, *, expected_revision, steps: list[tuple[int, dict[str, Any]]]
                        ) -> list[QcSequenceStep]:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    q = await _owned_child(db, QcSequence, p, qid)
    schema = _sequence_schema(domain_of(p.domain_id).manifest)
    nodes = {n.id: n for n in await _children(db, QcNode, pid)}
    checker = await ref_checker(db, user, p)
    errors: list[dict[str, Any]] = []
    rows = []
    for i, (nid, props) in enumerate(steps):
        n = nodes.get(nid)
        if n is None or n.system_id != q.system_id:
            errors.append({"loc": ["body", "steps", i, "node_id"], "msg": "nœud absent du système de la séquence",
                           "type": "value_error"})
            continue
        if n.type not in schema.step_node_types:
            errors.append({"loc": ["body", "steps", i, "node_id"], "msg": f"type {n.type} non permis pour une étape",
                           "type": "value_error"})
            continue
        clean = merge({}, props)
        try:
            validate_properties(schema.step_groups, clean, loc=("body", "steps", i, "properties"), refs=checker)
        except PropertiesError as e:
            errors += [err.as_dict() for err in e.errors]
            continue
        rows.append(QcSequenceStep(sequence_id=qid, position=i, node_id=nid, properties=clean))
    if errors:
        raise Invalid(errors)
    await db.execute(delete(QcSequenceStep).where(QcSequenceStep.sequence_id == qid))
    await db.flush()
    db.add_all(rows)
    bump(p)
    await db.commit()
    return rows


# --- Construction du ProjectModel ------------------------------------------------------------
@dataclass
class Loaded:
    project: QcProject
    systems: list[QcSystem]
    nodes: list[QcNode]
    edges: list[QcEdge]
    sequences: list[QcSequence]
    steps: list[QcSequenceStep]


async def _load(db: AsyncSession, project: QcProject) -> Loaded:
    pid = project.id
    sequences = await _children(db, QcSequence, pid)
    return Loaded(project, await _children(db, QcSystem, pid), await _children(db, QcNode, pid),
                  await _children(db, QcEdge, pid), sequences, await _steps(db, [q.id for q in sequences]))


def _referenced_ids(m: DomainManifest, data: Loaded) -> set[int]:
    ids = library_refs(m.project_groups, data.project.properties or {})
    systems = {t.id: t for t in m.system_types}
    for s in data.systems:
        if s.type in systems:
            ids |= library_refs(systems[s.type].groups, s.properties or {})
    nodes = {t.id: t for t in m.node_types}
    for n in data.nodes:
        if n.type in nodes:
            ids |= library_refs(nodes[n.type].groups, n.properties or {})
    edges = {t.id: t for t in m.edge_types}
    for e in data.edges:
        if e.type in edges:
            ids |= library_refs(edges[e.type].groups, e.properties or {})
    if m.sequence is not None:
        for q in data.sequences:
            ids |= library_refs(m.sequence.groups, q.properties or {})
        for st in data.steps:
            ids |= library_refs(m.sequence.step_groups, st.properties or {})
    return ids


async def _library_closure(db: AsyncSession, ids: set[int]) -> list[LibraryItemData]:
    """Éléments cités et, récursivement, leurs composants."""
    seen: dict[int, QcLibraryItem] = {}
    comps: dict[int, list[QcComposition]] = {}
    frontier = set(ids)
    while frontier:
        items = (await db.execute(select(QcLibraryItem).where(QcLibraryItem.id.in_(frontier)))).scalars().all()
        for it in items:
            seen[it.id] = it
        rows = (await db.execute(select(QcComposition).where(QcComposition.parent_id.in_(frontier))
                                 .order_by(QcComposition.id))).scalars().all()
        for c in rows:
            comps.setdefault(c.parent_id, []).append(c)
        frontier = {c.child_id for c in rows} - set(seen)
    return [LibraryItemData(id=i.id, library_id=i.library_id, key=i.key, name=i.name, properties=i.properties or {},
                            components=[ComponentData(child_id=c.child_id, coefficient=c.coefficient,
                                                      properties=c.properties or {}) for c in comps.get(i.id, [])])
            for i in sorted(seen.values(), key=lambda x: x.id)]


async def load_model(db: AsyncSession, project: QcProject) -> ProjectModel:
    """Copie en mémoire de l'étude, bibliothèque citée comprise (qcore 6.2), sans champs résolus."""
    m = domain_of(project.domain_id).manifest
    data = await _load(db, project)
    steps_of: dict[int, list[QcSequenceStep]] = {}
    for st in data.steps:
        steps_of.setdefault(st.sequence_id, []).append(st)
    return ProjectModel(
        project=ProjectData(id=project.id, domain_id=project.domain_id, name=project.name,
                            properties=project.properties or {}),
        systems=[SystemData(id=s.id, type=s.type, name=s.name, position=s.position, properties=s.properties or {})
                 for s in data.systems],
        nodes=[NodeData(id=n.id, type=n.type, name=n.name, system_id=n.system_id, position=n.position,
                        properties=n.properties or {}) for n in data.nodes],
        edges=[EdgeData(id=e.id, type=e.type, source_id=e.source_node_id, target_id=e.target_node_id,
                        properties=e.properties or {}) for e in data.edges],
        sequences=[SequenceData(id=q.id, system_id=q.system_id, name=q.name, position=q.position,
                                properties=q.properties or {},
                                steps=[StepData(id=s.id, position=s.position, node_id=s.node_id,
                                                properties=s.properties or {})
                                       for s in sorted(steps_of.get(q.id, []), key=lambda s: s.position)])
                   for q in data.sequences],
        library=await _library_closure(db, _referenced_ids(m, data)),
    )


def _resolved(defn: DomainDefinition, model: ProjectModel) -> ProjectModel:
    try:
        return resolve_all(model, defn.manifest, defn.computed)
    except ComputedFieldError:
        log.exception("champ calculé invalide dans l'étude %s", model.project.id)
        return model


# --- Lecture complète d'une étude --------------------------------------------------------------
def _ser(obj, *fields: str) -> dict[str, Any]:
    return {f: getattr(obj, f) for f in fields}


async def _last_run(db: AsyncSession, pid: int) -> QcRun | None:
    q = select(QcRun).where(QcRun.project_id == pid).order_by(QcRun.id.desc()).limit(1)
    return (await db.execute(q)).scalars().first()


def _run_summary(r: QcRun, current_hash: str | None) -> dict[str, Any]:
    return {"id": r.id, "created_at": r.created_at, "status": r.status, "revision": r.revision,
            "engine_version": r.engine_version, "input_hash": r.input_hash, "duration_ms": r.duration_ms,
            "is_current": None if current_hash is None else r.input_hash == current_hash}


async def current_hash(db: AsyncSession, project: QcProject) -> str:
    defn = domain_of(project.domain_id)
    return input_hash(await load_model(db, project), defn.engine_version)


async def project_detail(db: AsyncSession, user: User, pid: int) -> dict[str, Any]:
    p = await owned_project(db, user, pid)
    defn = domain_of(p.domain_id)
    data = await _load(db, p)
    model = await load_model(db, p)
    resolved = _resolved(defn, model)
    h = input_hash(model, defn.engine_version)
    steps_of: dict[int, list[QcSequenceStep]] = {}
    for st in data.steps:
        steps_of.setdefault(st.sequence_id, []).append(st)
    last = await _last_run(db, pid)
    return {
        **_project_summary(p),
        "properties": p.properties or {},
        "systems": [_ser(s, "id", "type", "name", "position", "properties") for s in data.systems],
        "nodes": [{**_ser(n, "id", "type", "name", "system_id", "position", "properties"),
                   "computed": {k: v.model_dump(mode="json") for k, v in resolved.resolved.get(str(n.id), {}).items()}}
                  for n in data.nodes],
        "edges": [{"id": e.id, "type": e.type, "source_id": e.source_node_id, "target_id": e.target_node_id,
                   "properties": e.properties or {}} for e in data.edges],
        "sequences": [{**_ser(q, "id", "system_id", "name", "position", "properties"),
                       "steps": [_ser(s, "id", "position", "node_id", "properties")
                                 for s in sorted(steps_of.get(q.id, []), key=lambda s: s.position)]}
                      for q in data.sequences],
        "input_hash": h,
        "last_run": _run_summary(last, h) if last else None,
    }


def node_out(n: QcNode, resolved: ProjectModel | None = None) -> dict[str, Any]:
    out = _ser(n, "id", "type", "name", "system_id", "position", "properties")
    if resolved is not None:
        out["computed"] = {k: v.model_dump(mode="json") for k, v in resolved.resolved.get(str(n.id), {}).items()}
    return out


async def resolved_model(db: AsyncSession, project: QcProject) -> ProjectModel:
    return _resolved(domain_of(project.domain_id), await load_model(db, project))


# --- Runs ------------------------------------------------------------------------------------
async def run_project(db: AsyncSession, user: User, pid: int, expected_revision: int | None) -> dict[str, Any]:
    p = await owned_project(db, user, pid)
    check_revision(p, expected_revision)
    defn = domain_of(p.domain_id)
    model = await load_model(db, p)
    if len(model.nodes) > MAX_NODES:
        raise _invalid(["body"], f"au plus {MAX_NODES} nœuds par étude")
    h = input_hash(model, defn.engine_version)
    t0 = time.perf_counter()
    try:
        res = execute(defn, model)
        inputs = resolve_all(model, defn.manifest, defn.computed)
    except Exception:  # noqa: BLE001 — un défaut du moteur devient un run `error`, jamais une 500
        log.exception("échec du moteur %s sur l'étude %s", defn.id, pid)
        res = RunResult(status="error", diagnostics=[results.error(
            "ENGINE_ERROR", "error", "Le calcul a échoué à cause d'une erreur interne du moteur.")])
        inputs = model
    duration = int((time.perf_counter() - t0) * 1000)
    res = res.model_copy(update={"meta": {**res.meta, "engine_version": defn.engine_version,
                                          "domain_version": defn.manifest.version, "input_hash": h,
                                          "revision": p.revision, "duration_ms": duration}})
    run = QcRun(project_id=pid, created_by=user.id, domain_id=p.domain_id, engine_version=defn.engine_version,
                revision=p.revision, input_hash=h, status=res.status, duration_ms=duration,
                inputs=inputs.model_dump(mode="json"), result=res.model_dump(mode="json"))
    db.add(run)
    await db.commit()
    await db.refresh(run)
    return run_out(run, h)


def run_out(r: QcRun, current: str | None) -> dict[str, Any]:
    return {**_run_summary(r, current), "domain_id": r.domain_id, "result": r.result, "inputs": r.inputs}


async def list_runs(db: AsyncSession, user: User, pid: int) -> list[dict[str, Any]]:
    p = await owned_project(db, user, pid)
    h = await current_hash(db, p)
    q = select(QcRun).where(QcRun.project_id == pid).order_by(QcRun.id.desc())
    return [_run_summary(r, h) for r in (await db.execute(q)).scalars()]


async def get_run(db: AsyncSession, user: User, pid: int, rid: int) -> dict[str, Any]:
    p = await owned_project(db, user, pid)
    r = await db.get(QcRun, rid)
    if r is None or r.project_id != pid:
        raise NotFound("run introuvable")
    return run_out(r, await current_hash(db, p))


# --- Bibliothèque --------------------------------------------------------------------------
def _library(m: DomainManifest, library_id: str):
    for lib in m.libraries:
        if lib.id == library_id:
            return lib
    raise NotFound(f"bibliothèque inconnue : {library_id}")


async def _components(db: AsyncSession, ids: list[int]) -> dict[int, list[QcComposition]]:
    out: dict[int, list[QcComposition]] = {}
    if ids:
        rows = (await db.execute(select(QcComposition).where(QcComposition.parent_id.in_(ids))
                                 .order_by(QcComposition.id))).scalars()
        for c in rows:
            out.setdefault(c.parent_id, []).append(c)
    return out


def item_out(i: QcLibraryItem, comps: list[QcComposition]) -> dict[str, Any]:
    return {"id": i.id, "domain_id": i.domain_id, "library_id": i.library_id, "key": i.key, "name": i.name,
            "shared": i.owner_id is None, "properties": i.properties or {}, "source": i.source,
            "components": [{"child_id": c.child_id, "coefficient": c.coefficient, "properties": c.properties or {}}
                           for c in comps]}


async def list_items(db: AsyncSession, user: User, domain_id: str, library_id: str) -> list[dict[str, Any]]:
    _library(domain_of(domain_id).manifest, library_id)
    items = [i for i in (await _visible_items(db, user, domain_id)).values() if i.library_id == library_id]
    items.sort(key=lambda i: (i.key, i.owner_id is not None, i.id))
    comps = await _components(db, [i.id for i in items])
    return [item_out(i, comps.get(i.id, [])) for i in items]


def _check_components(lib, items: dict[int, QcLibraryItem], components: list[dict[str, Any]] | None
                      ) -> list[QcComposition]:
    if components is None:
        return []
    if lib.kind != "compound":
        raise _invalid(["body", "components"], "une bibliothèque simple n'a pas de composition")
    errors: list[dict[str, Any]] = []
    rows = []
    for k, c in enumerate(components):
        child = items.get(c["child_id"])
        if child is None or child.library_id != lib.component_library:
            errors.append({"loc": ["body", "components", k, "child_id"],
                           "msg": f"élément introuvable dans la bibliothèque {lib.component_library}",
                           "type": "value_error"})
            continue
        coef = c["coefficient"]
        if not isinstance(coef, (int, float)) or isinstance(coef, bool) or not coef > 0:
            errors.append({"loc": ["body", "components", k, "coefficient"], "msg": "coefficient positif attendu",
                           "type": "value_error"})
            continue
        props = merge({}, c.get("properties"))
        try:
            validate_properties(lib.composition_groups, props, loc=("body", "components", k, "properties"))
        except PropertiesError as e:
            errors += [err.as_dict() for err in e.errors]
            continue
        rows.append(QcComposition(child_id=child.id, coefficient=float(coef), properties=props))
    if errors:
        raise Invalid(errors)
    return rows


async def _key_taken(db, domain_id, library_id, owner_id, key, exclude: int | None = None) -> bool:
    q = select(QcLibraryItem).where(QcLibraryItem.domain_id == domain_id, QcLibraryItem.library_id == library_id,
                                    QcLibraryItem.key == key,
                                    QcLibraryItem.owner_id.is_(None) if owner_id is None
                                    else QcLibraryItem.owner_id == owner_id)
    return any(i.id != exclude for i in (await db.execute(q)).scalars())


async def create_item(db, user, domain_id, library_id, *, key, name, properties, components, source, shared
                      ) -> dict[str, Any]:
    m = domain_of(domain_id).manifest
    lib = _library(m, library_id)
    if shared and user.role != UserRole.admin:
        raise Forbidden("la bibliothèque partagée est réservée aux administrateurs")
    owner = None if shared else user.id
    if await _key_taken(db, domain_id, library_id, owner, key):
        raise Conflict({"message": f"la clé {key!r} existe déjà"})
    props = merge({}, properties)
    _validate(lib.groups, props, ("body", "properties"), RefChecker())
    rows = _check_components(lib, await _visible_items(db, user, domain_id), components)
    item = QcLibraryItem(domain_id=domain_id, library_id=library_id, owner_id=owner, key=key, name=name,
                         properties=props, source=source)
    db.add(item)
    await db.flush()
    for r in rows:
        r.parent_id = item.id
    db.add_all(rows)
    await db.commit()
    await db.refresh(item)
    return item_out(item, rows)


async def _editable_item(db, user, iid) -> QcLibraryItem:
    item = await db.get(QcLibraryItem, iid)
    if item is None or (item.owner_id is not None and item.owner_id != user.id):
        raise NotFound("élément introuvable")
    if item.owner_id is None and user.role != UserRole.admin:
        raise Forbidden("la bibliothèque partagée est réservée aux administrateurs")
    return item


async def update_item(db, user, iid, *, name, properties, components, source, key) -> dict[str, Any]:
    item = await _editable_item(db, user, iid)
    m = domain_of(item.domain_id).manifest
    lib = _library(m, item.library_id)
    if key is not None and key != item.key:
        if await _key_taken(db, item.domain_id, item.library_id, item.owner_id, key, exclude=item.id):
            raise Conflict({"message": f"la clé {key!r} existe déjà"})
        item.key = key
    if name is not None:
        item.name = name
    if source is not None:
        item.source = source
    if properties is not None:
        props = merge(item.properties, properties)
        _validate(lib.groups, props, ("body", "properties"), RefChecker())
        item.properties = props
    if components is not None:
        rows = _check_components(lib, await _visible_items(db, user, item.domain_id), components)
        if any(r.child_id == item.id for r in rows):
            raise _invalid(["body", "components"], "un élément ne peut pas se contenir")
        await db.execute(delete(QcComposition).where(QcComposition.parent_id == item.id))
        for r in rows:
            r.parent_id = item.id
        db.add_all(rows)
    await db.commit()
    await db.refresh(item)
    return item_out(item, (await _components(db, [item.id])).get(item.id, []))


async def item_references(db: AsyncSession, item: QcLibraryItem) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = [{"kind": "composition", "parent_id": c.parent_id}
                                  for c in (await db.execute(select(QcComposition).where(
                                      QcComposition.child_id == item.id))).scalars()]
    m = domain_of(item.domain_id).manifest
    projects = (await db.execute(select(QcProject).where(QcProject.domain_id == item.domain_id))).scalars().all()
    for p in projects:
        if item.owner_id is not None and p.owner_id != item.owner_id:
            continue
        if item.id in _referenced_ids(m, await _load(db, p)):
            refs.append({"kind": "project", "id": p.id})
    return refs


async def delete_item(db, user, iid) -> None:
    item = await _editable_item(db, user, iid)
    refs = await item_references(db, item)
    if refs:
        raise Conflict({"message": "l'élément est encore utilisé", "references": refs})
    await db.execute(delete(QcComposition).where(QcComposition.parent_id == item.id))
    await db.delete(item)
    await db.commit()


# --- Domaines ---------------------------------------------------------------------------------
def list_domains() -> list[dict[str, Any]]:
    return [{"id": m.id, "version": m.version, "name": m.name} for m in registry.list()]


def manifest_of(domain_id: str) -> dict[str, Any]:
    return domain_of(domain_id).manifest.model_dump(mode="json")

