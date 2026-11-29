"""API des études (qcore 3.3, 6.5) : CRUD, isolation, révision, suppressions, PATCH groupé.

Exercée avec le domaine de démonstration, et avec le traitement de surface
pour les contraintes de liaisons et de séquences.
"""

import pytest

from app.domain.qcore.registry import registry

from .demo_domain import DOMAIN

Q = "/api/qcore"


@pytest.fixture(autouse=True)
def _demo_registered():
    registry.register(DOMAIN)


def make_demo(u):
    p = u.post(f"{Q}/projects", json={"domain_id": "demo", "name": "Démo"}).json()
    pid = p["id"]
    sid = u.post(f"{Q}/projects/{pid}/systems", json={"type": "CHAIN", "name": "C"}).json()["id"]
    inlet = u.post(f"{Q}/projects/{pid}/nodes", json={"type": "INLET", "name": "E",
                                                       "properties": {"value": 10}}).json()["id"]
    st = u.post(f"{Q}/projects/{pid}/nodes", json={"type": "STATION", "name": "P", "system_id": sid,
                                                    "properties": {"a": 2, "b": 3}}).json()["id"]
    out = u.post(f"{Q}/projects/{pid}/nodes", json={"type": "OUTLET", "name": "S"}).json()["id"]
    e1 = u.post(f"{Q}/projects/{pid}/edges", json={"type": "LINK", "source_id": inlet, "target_id": st,
                                                    "properties": {"mode": "FIXED", "rate": 4}}).json()["id"]
    e2 = u.post(f"{Q}/projects/{pid}/edges", json={"type": "LINK", "source_id": st, "target_id": out,
                                                    "properties": {"mode": "CLOSE"}}).json()["id"]
    return dict(pid=pid, sid=sid, inlet=inlet, st=st, out=out, e1=e1, e2=e2)


def test_requires_authentication(api):
    assert api.client.get(f"{Q}/projects").status_code == 401


def test_create_read_with_computed_values(api):
    u = api.user()
    d = make_demo(u)
    p = u.get(f"{Q}/projects/{d['pid']}").json()
    station = next(n for n in p["nodes"] if n["id"] == d["st"])
    assert station["computed"]["area"]["value"] == 6 and station["computed"]["area"]["origin"] == "computed"
    assert p["revision"] == 7 and len(p["edges"]) == 2 and p["last_run"] is None
    assert [x["id"] for x in u.get(f"{Q}/projects").json()] == [d["pid"]]


def test_unknown_domain_and_validation_errors(api):
    u = api.user()
    assert u.post(f"{Q}/projects", json={"domain_id": "nope", "name": "x"}).status_code == 404
    pid = u.post(f"{Q}/projects", json={"domain_id": "demo", "name": "x"}).json()["id"]
    r = u.patch(f"{Q}/projects/{pid}", json={"properties": {"zz": 1}})
    assert r.status_code == 422 and r.json()["detail"][0]["loc"] == ["properties", "zz"]
    r = u.post(f"{Q}/projects/{pid}/nodes", json={"type": "STATION", "name": "P"})
    assert r.status_code == 422 and r.json()["detail"][0]["loc"] == ["body", "system_id"]
    r = u.post(f"{Q}/projects/{pid}/nodes", json={"type": "GHOST", "name": "P"})
    assert r.status_code == 422


def test_isolation_between_users(api):
    alice, bob = api.user(), api.user()
    d = make_demo(alice)
    pid = d["pid"]
    assert bob.get(f"{Q}/projects/{pid}").status_code == 404
    assert bob.patch(f"{Q}/projects/{pid}", json={"name": "pirate"}).status_code == 404
    assert bob.delete(f"{Q}/projects/{pid}").status_code == 404
    assert bob.post(f"{Q}/projects/{pid}/runs").status_code == 404
    assert bob.get(f"{Q}/projects").json() == []


def test_revision_and_stale_write(api):
    u = api.user()
    d = make_demo(u)
    pid = d["pid"]
    rev = u.get(f"{Q}/projects/{pid}").json()["revision"]
    r = u.patch(f"{Q}/projects/{pid}/nodes/{d['st']}", params={"expected_revision": rev},
                json={"properties": {"a": 5}})
    assert r.status_code == 200 and r.json()["revision"] == rev + 1
    assert r.json()["computed"]["area"]["value"] == 15
    stale = u.patch(f"{Q}/projects/{pid}/nodes/{d['st']}", params={"expected_revision": rev},
                    json={"properties": {"a": 9}})
    assert stale.status_code == 409 and stale.json()["detail"]["current"] == rev + 1
    station = next(n for n in u.get(f"{Q}/projects/{pid}").json()["nodes"] if n["id"] == d["st"])
    assert station["properties"]["a"] == 5  # rien n'a été écrit


def test_null_removes_property(api):
    u = api.user()
    d = make_demo(u)
    r = u.patch(f"{Q}/projects/{d['pid']}/nodes/{d['st']}", json={"properties": {"b": None}})
    assert r.json()["properties"] == {"a": 2}
    assert r.json()["computed"]["area"] == {**r.json()["computed"]["area"], "value": None, "missing": ["b"]}


def test_bulk_patch_is_one_transaction_and_one_revision(api):
    u = api.user()
    d = make_demo(u)
    pid = d["pid"]
    rev = u.get(f"{Q}/projects/{pid}").json()["revision"]
    bad = u.patch(f"{Q}/projects/{pid}/nodes", json=[{"id": d["st"], "properties": {"a": 7}},
                                                     {"id": d["inlet"], "properties": {"zz": 1}}])
    assert bad.status_code == 422 and bad.json()["detail"][0]["loc"][:2] == ["body", 1]
    p = u.get(f"{Q}/projects/{pid}").json()
    assert p["revision"] == rev and next(n for n in p["nodes"] if n["id"] == d["st"])["properties"]["a"] == 2
    ok = u.patch(f"{Q}/projects/{pid}/nodes", json=[{"id": d["st"], "properties": {"a": 7}},
                                                    {"id": d["inlet"], "properties": {"value": 1}}])
    assert ok.status_code == 200 and [n["revision"] for n in ok.json()] == [rev + 1, rev + 1]


def test_referenced_node_cannot_be_deleted(api):
    u = api.user()
    d = make_demo(u)
    pid = d["pid"]
    r = u.delete(f"{Q}/projects/{pid}/nodes/{d['st']}")
    assert r.status_code == 409
    assert {x["id"] for x in r.json()["detail"]["references"]} == {d["e1"], d["e2"]}
    r = u.delete(f"{Q}/projects/{pid}/systems/{d['sid']}")
    assert r.status_code == 409
    assert u.delete(f"{Q}/projects/{pid}/edges/{d['e1']}").status_code == 204
    assert u.delete(f"{Q}/projects/{pid}/edges/{d['e2']}").status_code == 204
    assert u.delete(f"{Q}/projects/{pid}/nodes/{d['st']}").status_code == 204
    assert u.delete(f"{Q}/projects/{pid}/systems/{d['sid']}").status_code == 204


def test_delete_project_cascades(api):
    u = api.user()
    d = make_demo(u)
    assert u.post(f"{Q}/projects/{d['pid']}/runs").status_code == 201
    assert u.delete(f"{Q}/projects/{d['pid']}").status_code == 204
    assert u.get(f"{Q}/projects/{d['pid']}").status_code == 404


# --- Contraintes de liaisons et de séquences (domaine réel) ---------------------------
def make_ts(u):
    pid = u.post(f"{Q}/projects", json={"domain_id": "surface_treatment", "name": "Ligne"}).json()["id"]
    sid = u.post(f"{Q}/projects/{pid}/systems", json={"type": "LINE", "name": "L1"}).json()["id"]

    def node(t, name, **kw):
        body = {"type": t, "name": name, **kw}
        r = u.post(f"{Q}/projects/{pid}/nodes", json=body)
        assert r.status_code == 201, r.text
        return r.json()["id"]

    r1 = node("RINSE", "R1", system_id=sid, properties={"level_control": "OVERFLOW"})
    r2 = node("RINSE", "R2", system_id=sid, properties={"level_control": "OVERFLOW"})
    w = node("WATER_SOURCE", "Eau")
    n = node("NETWORK", "Réseau", properties={"category": "OTHER"})
    return pid, sid, r1, r2, w, n


def test_edge_constraints(api):
    u = api.user()
    pid, _, r1, r2, w, n = make_ts(u)
    edge = lambda t, a, b, **p: u.post(f"{Q}/projects/{pid}/edges",  # noqa: E731
                                       json={"type": t, "source_id": a, "target_id": b, "properties": p})
    assert edge("OVERFLOW", r1, n).status_code == 201
    r = edge("OVERFLOW", r1, r2)
    assert r.status_code == 422 and "au plus 1" in r.json()["detail"][0]["msg"]
    assert edge("MAKEUP", n, r1, mode="AUTO").status_code == 422  # source non permise
    assert edge("OVERFLOW", r2, r2).status_code == 422  # boucle sur soi
    assert edge("MAKEUP", w, r1, mode="FIXED", flow=-3).status_code == 422
    # Plusieurs liaisons entre deux mêmes nœuds sont permises.
    assert edge("TRANSFER", r1, r2, mode="FIXED", flow=1).status_code == 201
    assert edge("TRANSFER", r1, r2, mode="FIXED", flow=2).status_code == 201


def test_node_order_and_steps_are_independent(api):
    u = api.user()
    pid, sid, r1, r2, w, _ = make_ts(u)
    q = u.post(f"{Q}/projects/{pid}/sequences", json={"system_id": sid, "name": "G",
                                                       "properties": {"production_rate": 10, "drag_out": 0.1}})
    qid = q.json()["id"]
    r = u.put(f"{Q}/projects/{pid}/sequences/{qid}/steps",
              json={"steps": [{"node_id": r1}, {"node_id": r2}, {"node_id": r1}]})
    assert r.status_code == 200 and [s["node_id"] for s in r.json()["steps"]] == [r1, r2, r1]
    bad = u.put(f"{Q}/projects/{pid}/sequences/{qid}/steps", json={"steps": [{"node_id": w}]})
    assert bad.status_code == 422
    assert u.put(f"{Q}/projects/{pid}/systems/{sid}/order", json={"node_ids": [r2, r1]}).status_code == 200
    assert u.put(f"{Q}/projects/{pid}/systems/{sid}/order", json={"node_ids": [r2]}).status_code == 422
    p = u.get(f"{Q}/projects/{pid}").json()
    pos = {n["id"]: n["position"] for n in p["nodes"]}
    assert pos[r2] < pos[r1]
    assert [s["node_id"] for s in p["sequences"][0]["steps"]] == [r1, r2, r1]
    used = u.delete(f"{Q}/projects/{pid}/nodes/{r2}")
    assert used.status_code == 409 and used.json()["detail"]["references"][0]["kind"] == "step"
