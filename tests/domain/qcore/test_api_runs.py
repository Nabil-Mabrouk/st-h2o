"""API des runs et de la bibliothèque (qcore 6.4 à 6.6)."""

import pytest

from app.domain.qcore.registry import DomainDefinition, registry

from .demo_domain import DOMAIN
from .test_api_projects import Q, make_demo


@pytest.fixture(autouse=True)
def _demo_registered():
    registry.register(DOMAIN)


def test_run_is_recorded_with_hash_and_becomes_stale(api):
    u = api.user()
    d = make_demo(u)
    pid = d["pid"]
    run = u.post(f"{Q}/projects/{pid}/runs")
    assert run.status_code == 201, run.text
    r = run.json()
    assert r["status"] == "ok" and r["is_current"] is True
    assert r["result"]["results"]["values"][str(d["st"])] == pytest.approx(10.0)
    meta = r["result"]["meta"]
    assert meta["engine_version"] == DOMAIN.engine_version and meta["input_hash"] == r["input_hash"]
    assert meta["revision"] == r["revision"] and "duration_ms" in meta
    assert r["inputs"]["resolved"][str(d["st"])]["area"]["value"] == 6  # entrées figées, champs résolus
    assert u.get(f"{Q}/projects/{pid}").json()["last_run"]["is_current"] is True

    u.patch(f"{Q}/projects/{pid}/nodes/{d['inlet']}", json={"properties": {"value": 20}})
    assert u.get(f"{Q}/projects/{pid}").json()["last_run"]["is_current"] is False
    runs = u.get(f"{Q}/projects/{pid}/runs").json()
    assert len(runs) == 1 and runs[0]["is_current"] is False
    full = u.get(f"{Q}/projects/{pid}/runs/{r['id']}").json()
    assert full["result"] == r["result"]  # un run n'est jamais modifié


def test_incomplete_run_has_no_numbers(api):
    u = api.user()
    d = make_demo(u)
    u.patch(f"{Q}/projects/{d['pid']}/nodes/{d['st']}", json={"properties": {"b": None}})
    r = u.post(f"{Q}/projects/{d['pid']}/runs").json()
    assert r["status"] == "incomplete" and r["result"]["results"] is None
    assert r["result"]["diagnostics"][0]["code"] == "MISSING_INPUT"


def test_engine_failure_is_an_error_run_not_a_500(api, monkeypatch):
    def boom(model):
        raise RuntimeError("bug")

    broken = DomainDefinition(manifest=DOMAIN.manifest, solver=boom, engine_version="x", computed=DOMAIN.computed)
    monkeypatch.setitem(registry._domains, "demo", broken)
    u = api.user()
    d = make_demo(u)
    r = u.post(f"{Q}/projects/{d['pid']}/runs")
    assert r.status_code == 201 and r.json()["status"] == "error"
    assert r.json()["result"]["diagnostics"][0]["code"] == "ENGINE_ERROR"
    assert "bug" not in r.text


def test_stale_revision_blocks_run(api):
    u = api.user()
    d = make_demo(u)
    assert u.post(f"{Q}/projects/{d['pid']}/runs", params={"expected_revision": 1}).status_code == 409


def test_domains_and_manifest(api):
    u = api.user()
    ids = [x["id"] for x in u.get(f"{Q}/domains").json()]
    assert "surface_treatment" in ids and "demo" in ids
    m = u.get(f"{Q}/domains/surface_treatment/manifest").json()
    assert m["id"] == "surface_treatment" and {t["id"] for t in m["node_types"]} >= {"PROCESS_BATH", "RINSE"}
    assert u.get(f"{Q}/domains/nope/manifest").status_code == 404


# --- Bibliothèque ---------------------------------------------------------------------
LIB = f"{Q}/domains/surface_treatment/libraries"


def test_library_rights_and_visibility(api):
    admin, alice, bob = api.user("admin"), api.user(), api.user()
    ion = {"key": "Xx+", "name": "X", "properties": {"charge": 1, "molar_mass": 10}}
    assert alice.post(f"{LIB}/ions/items", json={**ion, "shared": True}).status_code == 403
    shared = admin.post(f"{LIB}/ions/items", json={**ion, "key": f"S{admin.id}", "shared": True})
    assert shared.status_code == 201 and shared.json()["shared"] is True
    mine = alice.post(f"{LIB}/ions/items", json={**ion, "key": f"A{alice.id}"})
    assert mine.status_code == 201 and mine.json()["shared"] is False
    assert alice.post(f"{LIB}/ions/items", json={**ion, "key": f"A{alice.id}"}).status_code == 409
    keys_alice = {i["key"] for i in alice.get(f"{LIB}/ions/items").json()}
    keys_bob = {i["key"] for i in bob.get(f"{LIB}/ions/items").json()}
    assert {f"S{admin.id}", f"A{alice.id}"} <= keys_alice
    assert f"S{admin.id}" in keys_bob and f"A{alice.id}" not in keys_bob
    assert bob.patch(f"/api/qcore/library-items/{mine.json()['id']}", json={"name": "y"}).status_code == 404
    assert alice.patch(f"/api/qcore/library-items/{shared.json()['id']}", json={"name": "y"}).status_code == 403
    bad = alice.post(f"{LIB}/ions/items", json={"key": "Bad", "name": "b", "properties": {"charge": "x"}})
    assert bad.status_code == 422
    assert alice.get(f"{Q}/domains/surface_treatment/libraries/nope/items").status_code == 404


def test_compound_items_and_referenced_deletion(api):
    u = api.user()
    na = u.post(f"{LIB}/ions/items", json={"key": f"Na{u.id}", "name": "Na",
                                           "properties": {"charge": 1, "molar_mass": 22.99}}).json()
    prod = u.post(f"{LIB}/products/items", json={
        "key": f"P{u.id}", "name": "P", "properties": {"purity": 1},
        "components": [{"child_id": na["id"], "coefficient": 1}]})
    assert prod.status_code == 201 and prod.json()["components"][0]["child_id"] == na["id"]
    bad = u.post(f"{LIB}/products/items", json={"key": "Q", "name": "Q", "properties": {"purity": 1},
                                                "components": [{"child_id": prod.json()["id"], "coefficient": 1}]})
    assert bad.status_code == 422  # un produit n'est pas un composant
    simple = u.post(f"{LIB}/ions/items", json={"key": "Z", "name": "Z", "properties": {"charge": 0, "molar_mass": 1},
                                               "components": []})
    assert simple.status_code == 422
    r = u.delete(f"/api/qcore/library-items/{na['id']}")
    assert r.status_code == 409 and r.json()["detail"]["references"][0]["kind"] == "composition"
    assert u.delete(f"/api/qcore/library-items/{prod.json()['id']}").status_code == 204
    assert u.delete(f"/api/qcore/library-items/{na['id']}").status_code == 204
