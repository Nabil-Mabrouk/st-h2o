"""API REST de qcore, sous /api/qcore (qcore 6.5).

Toutes les routes exigent un utilisateur connecté. Toute écriture sur une
étude accepte le paramètre de requête `expected_revision` (409 s'il est
périmé) et renvoie la nouvelle `revision`.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth.dependencies import get_current_user
from app.core.database import get_db
from app.core.models import User

from . import schemas as s
from . import service
from .models import QcProject

qcore_router = APIRouter(prefix="/api/qcore", tags=["qcore"])

Rev = Query(default=None, description="Révision attendue de l'étude ; 409 si elle a changé.")


def _http(e: service.ServiceError) -> HTTPException:
    return HTTPException(status_code=e.status, detail=e.detail)


async def _call(coro):
    try:
        return await coro
    except service.ServiceError as e:
        raise _http(e) from None


async def _revision(db: AsyncSession, pid: int) -> int:
    p = await db.get(QcProject, pid)
    return p.revision if p else 0


def _out(obj: Any, fields: tuple[str, ...], revision: int, **extra: Any) -> dict[str, Any]:
    return {**{f: getattr(obj, f) for f in fields}, **extra, "revision": revision}


SYSTEM = ("id", "type", "name", "position", "properties")
EDGE = ("id", "type", "properties")
SEQUENCE = ("id", "system_id", "name", "position", "properties")


# --- Domaines ----------------------------------------------------------------------
@qcore_router.get("/domains")
async def get_domains(_: User = Depends(get_current_user)):
    return service.list_domains()


@qcore_router.get("/domains/{domain_id}/manifest")
async def get_manifest(domain_id: str, _: User = Depends(get_current_user)):
    try:
        return service.manifest_of(domain_id)
    except service.ServiceError as e:
        raise _http(e) from None


# --- Études ------------------------------------------------------------------------
@qcore_router.get("/projects")
async def get_projects(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await service.list_projects(db, user)


@qcore_router.post("/projects", status_code=201)
async def post_project(body: s.ProjectCreate, db: AsyncSession = Depends(get_db),
                       user: User = Depends(get_current_user)):
    p = await _call(service.create_project(db, user, domain_id=body.domain_id, name=body.name,
                                           description=body.description, properties=body.properties))
    return await service.project_detail(db, user, p.id)


@qcore_router.get("/projects/{pid}")
async def get_project(pid: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await _call(service.project_detail(db, user, pid))


@qcore_router.patch("/projects/{pid}")
async def patch_project(pid: int, body: s.ProjectUpdate, expected_revision: int | None = Rev,
                        db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await _call(service.update_project(db, user, pid, expected_revision=expected_revision, name=body.name,
                                       description=body.description, properties=body.properties,
                                       fields_set=body.model_fields_set))
    return await service.project_detail(db, user, pid)


@qcore_router.delete("/projects/{pid}", status_code=204)
async def delete_project(pid: int, expected_revision: int | None = Rev, db: AsyncSession = Depends(get_db),
                         user: User = Depends(get_current_user)):
    await _call(service.delete_project(db, user, pid, expected_revision))
    return Response(status_code=204)


# --- Systèmes ------------------------------------------------------------------------
@qcore_router.post("/projects/{pid}/systems", status_code=201)
async def post_system(pid: int, body: s.SystemCreate, expected_revision: int | None = Rev,
                      db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    x = await _call(service.create_system(db, user, pid, expected_revision=expected_revision, type_=body.type,
                                          name=body.name, position=body.position, properties=body.properties))
    return _out(x, SYSTEM, await _revision(db, pid))


@qcore_router.patch("/projects/{pid}/systems/{sid}")
async def patch_system(pid: int, sid: int, body: s.SystemUpdate, expected_revision: int | None = Rev,
                       db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    x = await _call(service.update_system(db, user, pid, sid, expected_revision=expected_revision, name=body.name,
                                          position=body.position, properties=body.properties))
    return _out(x, SYSTEM, await _revision(db, pid))


@qcore_router.delete("/projects/{pid}/systems/{sid}", status_code=204)
async def delete_system(pid: int, sid: int, expected_revision: int | None = Rev,
                        db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await _call(service.delete_system(db, user, pid, sid, expected_revision))
    return Response(status_code=204)


@qcore_router.put("/projects/{pid}/systems/{sid}/order")
async def put_order(pid: int, sid: int, body: s.OrderUpdate, expected_revision: int | None = Rev,
                    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    nodes = await _call(service.reorder_system(db, user, pid, sid, expected_revision=expected_revision,
                                               node_ids=body.node_ids))
    return {"node_ids": [n.id for n in nodes], "revision": await _revision(db, pid)}


# --- Nœuds -------------------------------------------------------------------------------
async def _nodes_out(db, user, pid, nodes) -> list[dict[str, Any]]:
    p = await service.owned_project(db, user, pid)
    resolved = await service.resolved_model(db, p)
    return [{**service.node_out(n, resolved), "revision": p.revision} for n in nodes]


@qcore_router.post("/projects/{pid}/nodes", status_code=201)
async def post_node(pid: int, body: s.NodeCreate, expected_revision: int | None = Rev,
                    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    n = await _call(service.create_node(db, user, pid, expected_revision=expected_revision, type_=body.type,
                                        name=body.name, system_id=body.system_id, properties=body.properties))
    return (await _nodes_out(db, user, pid, [n]))[0]


@qcore_router.patch("/projects/{pid}/nodes")
async def patch_nodes(pid: int, body: list[s.NodeBulkItem], expected_revision: int | None = Rev,
                      db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    nodes = await _call(service.bulk_update_nodes(db, user, pid, expected_revision=expected_revision,
                                                  items=[(i.id, i.properties) for i in body]))
    return await _nodes_out(db, user, pid, nodes)


@qcore_router.patch("/projects/{pid}/nodes/{nid}")
async def patch_node(pid: int, nid: int, body: s.NodeUpdate, expected_revision: int | None = Rev,
                     db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    n = await _call(service.update_node(db, user, pid, nid, expected_revision=expected_revision, name=body.name,
                                        system_id=body.system_id, properties=body.properties,
                                        fields_set=body.model_fields_set))
    return (await _nodes_out(db, user, pid, [n]))[0]


@qcore_router.delete("/projects/{pid}/nodes/{nid}", status_code=204)
async def delete_node(pid: int, nid: int, expected_revision: int | None = Rev,
                      db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await _call(service.delete_node(db, user, pid, nid, expected_revision))
    return Response(status_code=204)


# --- Liaisons -------------------------------------------------------------------------------
def _edge_out(e, revision: int) -> dict[str, Any]:
    return _out(e, EDGE, revision, source_id=e.source_node_id, target_id=e.target_node_id)


@qcore_router.post("/projects/{pid}/edges", status_code=201)
async def post_edge(pid: int, body: s.EdgeCreate, expected_revision: int | None = Rev,
                    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    e = await _call(service.create_edge(db, user, pid, expected_revision=expected_revision, type_=body.type,
                                        source_id=body.source_id, target_id=body.target_id,
                                        properties=body.properties))
    return _edge_out(e, await _revision(db, pid))


@qcore_router.patch("/projects/{pid}/edges/{eid}")
async def patch_edge(pid: int, eid: int, body: s.EdgeUpdate, expected_revision: int | None = Rev,
                     db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    e = await _call(service.update_edge(db, user, pid, eid, expected_revision=expected_revision,
                                        properties=body.properties))
    return _edge_out(e, await _revision(db, pid))


@qcore_router.delete("/projects/{pid}/edges/{eid}", status_code=204)
async def delete_edge(pid: int, eid: int, expected_revision: int | None = Rev,
                      db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await _call(service.delete_edge(db, user, pid, eid, expected_revision))
    return Response(status_code=204)


# --- Séquences --------------------------------------------------------------------------------
@qcore_router.post("/projects/{pid}/sequences", status_code=201)
async def post_sequence(pid: int, body: s.SequenceCreate, expected_revision: int | None = Rev,
                        db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    q = await _call(service.create_sequence(db, user, pid, expected_revision=expected_revision,
                                            system_id=body.system_id, name=body.name, properties=body.properties))
    return _out(q, SEQUENCE, await _revision(db, pid), steps=[])


@qcore_router.patch("/projects/{pid}/sequences/{qid}")
async def patch_sequence(pid: int, qid: int, body: s.SequenceUpdate, expected_revision: int | None = Rev,
                         db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    q = await _call(service.update_sequence(db, user, pid, qid, expected_revision=expected_revision,
                                            name=body.name, position=body.position, properties=body.properties))
    return _out(q, SEQUENCE, await _revision(db, pid))


@qcore_router.delete("/projects/{pid}/sequences/{qid}", status_code=204)
async def delete_sequence(pid: int, qid: int, expected_revision: int | None = Rev,
                          db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await _call(service.delete_sequence(db, user, pid, qid, expected_revision))
    return Response(status_code=204)


@qcore_router.put("/projects/{pid}/sequences/{qid}/steps")
async def put_steps(pid: int, qid: int, body: s.StepsReplace, expected_revision: int | None = Rev,
                    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    rows = await _call(service.replace_steps(db, user, pid, qid, expected_revision=expected_revision,
                                             steps=[(st.node_id, st.properties or {}) for st in body.steps]))
    return {"steps": [{"id": r.id, "position": r.position, "node_id": r.node_id, "properties": r.properties}
                      for r in rows], "revision": await _revision(db, pid)}


# --- Runs -----------------------------------------------------------------------------------------
@qcore_router.post("/projects/{pid}/runs", status_code=201)
async def post_run(pid: int, expected_revision: int | None = Rev, db: AsyncSession = Depends(get_db),
                   user: User = Depends(get_current_user)):
    return await _call(service.run_project(db, user, pid, expected_revision))


@qcore_router.get("/projects/{pid}/runs")
async def get_runs(pid: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await _call(service.list_runs(db, user, pid))


@qcore_router.get("/projects/{pid}/runs/{rid}")
async def get_run(pid: int, rid: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await _call(service.get_run(db, user, pid, rid))


# --- Bibliothèque ---------------------------------------------------------------------------------
@qcore_router.get("/domains/{domain_id}/libraries/{library_id}/items")
async def get_items(domain_id: str, library_id: str, db: AsyncSession = Depends(get_db),
                    user: User = Depends(get_current_user)):
    return await _call(service.list_items(db, user, domain_id, library_id))


def _components(body) -> list[dict[str, Any]] | None:
    return None if body.components is None else [c.model_dump() for c in body.components]


@qcore_router.post("/domains/{domain_id}/libraries/{library_id}/items", status_code=201)
async def post_item(domain_id: str, library_id: str, body: s.LibraryItemCreate, db: AsyncSession = Depends(get_db),
                    user: User = Depends(get_current_user)):
    return await _call(service.create_item(db, user, domain_id, library_id, key=body.key, name=body.name,
                                           properties=body.properties, components=_components(body),
                                           source=body.source, shared=body.shared))


@qcore_router.patch("/library-items/{iid}")
async def patch_item(iid: int, body: s.LibraryItemUpdate, db: AsyncSession = Depends(get_db),
                     user: User = Depends(get_current_user)):
    return await _call(service.update_item(db, user, iid, key=body.key, name=body.name, properties=body.properties,
                                           components=_components(body), source=body.source))


@qcore_router.delete("/library-items/{iid}", status_code=204)
async def delete_item(iid: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await _call(service.delete_item(db, user, iid))
    return Response(status_code=204)
