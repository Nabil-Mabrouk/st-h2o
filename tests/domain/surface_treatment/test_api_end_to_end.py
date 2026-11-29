"""Bout en bout par l'API (§11.4) : T2 saisi par l'API donne les valeurs de T2.

Garantit qu'aucune donnée ne se perd entre la base et le moteur (défaut n° 3,
§9.12). Vérifie aussi que modifier un élément de bibliothèque utilisé rend le
run périmé, et que la bibliothèque initiale se charge et sert un calcul.
"""

import json
from pathlib import Path

import pytest

from app.domain.qcore.seed import seed_library

Q = "/api/qcore"
LIB = f"{Q}/domains/surface_treatment/libraries"
DATA = Path(__file__).resolve().parents[3] / "app" / "domain" / "surface_treatment" / "data" / "chemical_library.json"


class Line:
    def __init__(self, u, **props):
        self.u = u
        r = u.post(f"{Q}/projects", json={"domain_id": "surface_treatment", "name": "T2", "properties": props})
        assert r.status_code == 201, r.text
        self.pid = r.json()["id"]
        self.sid = self._post("systems", type="LINE", name="Ligne 1")

    def _post(self, what, **body):
        r = self.u.post(f"{Q}/projects/{self.pid}/{what}", json=body)
        assert r.status_code == 201, r.text
        return r.json()["id"]

    def node(self, type_, name, in_line=True, **props):
        return self._post("nodes", type=type_, name=name, system_id=self.sid if in_line else None,
                          properties=props)

    def edge(self, type_, a, b, **props):
        return self._post("edges", type=type_, source_id=a, target_id=b, properties=props)

    def sequence(self, tanks, **props):
        qid = self._post("sequences", system_id=self.sid, name="Gamme", properties=props)
        r = self.u.put(f"{Q}/projects/{self.pid}/sequences/{qid}/steps",
                       json={"steps": [{"node_id": t} for t in tanks]})
        assert r.status_code == 200, r.text
        return qid

    def run(self):
        r = self.u.post(f"{Q}/projects/{self.pid}/runs")
        assert r.status_code == 201, r.text
        return r.json()


def _tank(result, node_id):
    return next(t for t in result["results"]["tanks"] if t["node_id"] == node_id)


def test_t2_through_the_api_and_staleness(api):
    u = api.user()
    cl = u.post(f"{LIB}/ions/items", json={"key": "Cl-", "name": "Chlorure",
                                           "properties": {"charge": -1, "molar_mass": 35.45,
                                                          "conservative": True}}).json()
    line = Line(u)
    w = line.node("WATER_SOURCE", "Eau", in_line=False)
    n = line.node("NETWORK", "Réseau", in_line=False, category="PHYSICO_CHEMICAL")
    p = line.node("PROCESS_BATH", "P", level_control="MAKEUP_AUTO",
                  evaporation={"mode": "entered", "value": 10},
                  components=[{"ion": cl["id"], "value": 40, "basis": "G_PER_L_ION"}])
    r1 = line.node("RINSE", "R1", level_control="OVERFLOW", evaporation={"mode": "entered", "value": 0})
    r2 = line.node("RINSE", "R2", level_control="OVERFLOW", evaporation={"mode": "entered", "value": 0})
    auto = line.edge("MAKEUP", w, p, mode="AUTO")
    line.edge("MAKEUP", w, r2, mode="FIXED", flow=200)
    line.edge("OVERFLOW", r2, r1)
    o1n = line.edge("OVERFLOW", r1, n)
    line.edge("TRANSFER", r1, p, mode="FIXED", flow=10)
    line.sequence([p, r1, r2], production_rate=50, drag_out=0.3)

    run = line.run()
    res = run["result"]
    assert run["status"] == "ok", res["diagnostics"]
    assert _tank(res, r1)["concentrations"]["Cl-"]["value"] == pytest.approx(2.984384, rel=1e-6)
    assert _tank(res, r2)["concentrations"]["Cl-"]["value"] == pytest.approx(0.2082128, rel=1e-6)
    flows = {f["id"]: f for f in res["results"]["flows"]}
    assert flows[f"e{o1n}"]["flow"] == pytest.approx(190) and flows[f"e{auto}"]["flow"] == pytest.approx(15)
    net = next(x for x in res["results"]["networks"] if x["node_id"] == n)
    assert net["mass_flux"]["Cl-"] == pytest.approx(567.033, rel=1e-6)
    bath = next(b for b in res["results"]["baths"] if b["node_id"] == p)
    assert bath["chemical_demand"]["Cl-"] == pytest.approx(570.156, rel=1e-6)
    assert run["is_current"] is True

    # La valeur affichée de l'évaporation est celle utilisée par le run (T13, §11.2).
    detail = u.get(f"{Q}/projects/{line.pid}").json()
    shown = next(x for x in detail["nodes"] if x["id"] == p)["computed"]["evaporation"]
    assert shown["value"] == flows[f"v{p}"]["flow"] == 10

    # Modifier un élément de bibliothèque utilisé rend le run périmé.
    assert u.patch(f"{Q}/library-items/{cl['id']}", json={"properties": {"molar_mass": 35.453}}).status_code == 200
    assert u.get(f"{Q}/projects/{line.pid}").json()["last_run"]["is_current"] is False
    # Un élément utilisé par une étude ne se supprime pas.
    r = u.delete(f"{Q}/library-items/{cl['id']}")
    assert r.status_code == 409 and r.json()["detail"]["references"] == [{"kind": "project", "id": line.pid}]


def test_computed_evaporation_through_the_api(api):
    u = api.user()
    cl = u.post(f"{LIB}/ions/items", json={"key": "Cl-", "name": "Chlorure",
                                           "properties": {"charge": -1, "molar_mass": 35.45}}).json()
    line = Line(u, ambient_temperature=20, ambient_relative_humidity=0.5)
    p = line.node("PROCESS_BATH", "P", level_control="MAKEUP_AUTO", length=2000, width=1000, temperature=60,
                  ventilation="LATERAL_EXHAUST", components=[{"ion": cl["id"], "value": 40, "basis": "G_PER_L_ION"}])
    detail = u.get(f"{Q}/projects/{line.pid}").json()
    evap = next(x for x in detail["nodes"] if x["id"] == p)["computed"]["evaporation"]
    assert evap["origin"] == "computed" and evap["value"] == pytest.approx(7.31234, rel=1e-6)
    assert evap["inputs"]["air_velocity_m_s"] == 0.5
    bad = u.patch(f"{Q}/projects/{line.pid}/nodes/{p}", json={"properties": {"evaporation": {"mode": "x"}}})
    assert bad.status_code == 422 and bad.json()["detail"][0]["loc"] == ["properties", "evaporation", "mode"]


def test_initial_library_loads_and_serves_a_run(api):
    data = json.loads(DATA.read_text(encoding="utf-8"))
    first = api.run_sync(lambda db: seed_library(db, data))
    again = api.run_sync(lambda db: seed_library(db, data))
    assert again["created"] == 0 and again["updated"] == first["created"] + first["updated"]

    u = api.user()
    ions = {i["key"]: i for i in u.get(f"{LIB}/ions/items").json() if i["shared"]}
    products = {i["key"]: i for i in u.get(f"{LIB}/products/items").json() if i["shared"]}
    assert ions["H+"]["properties"]["conservative"] is False and ions["B"]["properties"]["molar_mass"] == 10.81
    assert set(products) >= {"HCL_33", "H2SO4_96", "NAOH_30", "HNO3_68", "H3BO3"}
    assert not any("Nickel" in p["name"] for p in products.values())  # exclu : à valider

    line = Line(u)
    w = line.node("WATER_SOURCE", "Eau", in_line=False)
    n = line.node("NETWORK", "Réseau", in_line=False, category="OTHER")
    p = line.node("PROCESS_BATH", "Dégraissage", level_control="MAKEUP_AUTO",
                  evaporation={"mode": "entered", "value": 0},
                  components=[{"product": products["NAOH_30"]["id"], "value": 100, "basis": "ML_PER_L_PRODUCT"}])
    r = line.node("RINSE", "R", level_control="OVERFLOW", evaporation={"mode": "entered", "value": 0})
    line.edge("MAKEUP", w, p, mode="AUTO")
    line.edge("MAKEUP", w, r, mode="FIXED", flow=100)
    line.edge("OVERFLOW", r, n)
    line.sequence([p, r], production_rate=10, drag_out=0.1)
    run = line.run()
    assert run["status"] == "warning"  # OH- non conservatif, signalé
    na = _tank(run["result"], p)["concentrations"]["Na+"]["value"]
    assert na == pytest.approx(100 * 1.33 * 0.30 / 40.00 * 22.99)
    codes = [d["code"] for d in run["result"]["diagnostics"]]
    assert "NON_CONSERVATIVE_SPECIES_SKIPPED" in codes
