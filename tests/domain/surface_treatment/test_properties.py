"""Propriétés vérifiées sur des lignes générées (§11.3), sur les résultats du domaine.

Conservation de l'eau et de chaque espèce sur toute la ligne, principe du
maximum sans évaporation, invariance par permutation. Graine fixe.
"""

import random

import pytest

from .conftest import Study

SPECIES = ["Na+", "Cl-", "SO4--", "Ni++"]


def random_line(rng: random.Random, *, evaporation: bool = True) -> Study:
    s = Study()
    w, n = s.water(), s.network()
    count = rng.randint(1, 8)
    tanks, overflow_tanks = [], []
    for i in range(count):
        evap = rng.uniform(0, 3) if evaporation and rng.random() < 0.5 else 0.0
        if i == 0 or rng.random() < 0.4:
            comps = [s.ion_line(sp, rng.uniform(1, 100)) for sp in rng.sample(SPECIES, rng.randint(1, 3))]
            t = s.bath(f"B{i}", comps, level="MAKEUP_AUTO", evaporation=evap)
            s.makeup(w, t)
        else:
            t = s.rinse(f"R{i}", level="OVERFLOW", evaporation=evap)
            s.makeup(w, t, rng.uniform(100, 300))
            # Surverse vers un rinçage déjà créé (pas de boucle) ou vers le réseau.
            dst = rng.choice(overflow_tanks) if overflow_tanks and rng.random() < 0.5 else n
            s.overflow(t, dst)
            overflow_tanks.append(t)
        tanks.append(t)
    order = tanks[:]
    rng.shuffle(order)
    s.sequence(order, rate=rng.uniform(10, 50), drag=rng.uniform(0.05, 0.3))
    if count > 1 and rng.random() < 0.5:
        s.sequence(rng.sample(tanks, rng.randint(1, count)), rate=rng.uniform(5, 20), drag=0.1)
    return s


def _run_ok(s: Study):
    res = s.run()
    assert res.status in ("ok", "warning"), res.diagnostics
    return res


@pytest.mark.parametrize("seed", range(40))
def test_water_and_species_are_conserved_over_the_line(seed):
    res = _run_ok(random_line(random.Random(seed)))
    r = res.results
    t = r["totals"]
    assert t["makeup"] == pytest.approx(t["evaporation"] + t["to_networks"] + t["pieces_out"], rel=1e-9, abs=1e-9)
    for sp in r["species"]:
        k = sp["key"]
        supplied = sum(b["chemical_demand"].get(k, 0.0) for b in r["baths"])
        leaving = sum(nw["mass_flux"][k] for nw in r["networks"]) + r["pieces_out"]["mass_flux"][k]
        assert supplied == pytest.approx(leaving, rel=1e-8, abs=1e-8)
    assert all(c.passed for c in res.checks)


@pytest.mark.parametrize("seed", range(30))
def test_maximum_principle_without_evaporation(seed):
    res = _run_ok(random_line(random.Random(100 + seed), evaporation=False))
    for sp in res.results["species"]:
        k = sp["key"]
        fixed = [t["concentrations"][k]["value"] for t in res.results["tanks"]
                 if t["concentrations"][k]["origin"] == "fixed"]
        hi = max(fixed)
        for t in res.results["tanks"]:
            v = t["concentrations"][k]["value"]
            if v is not None:
                assert -1e-9 <= v <= hi + 1e-9


@pytest.mark.parametrize("seed", range(20))
def test_permutation_invariance(seed):
    s = random_line(random.Random(200 + seed))
    res1 = _run_ok(s)
    rng = random.Random(seed)
    rng.shuffle(s.nodes)
    rng.shuffle(s.edges)
    res2 = _run_ok(s)
    c1 = {t["node_id"]: t["concentrations"] for t in res1.results["tanks"]}
    c2 = {t["node_id"]: t["concentrations"] for t in res2.results["tanks"]}
    for nid, conc in c1.items():
        for k, v in conc.items():
            if v["value"] is None:
                assert c2[nid][k]["value"] is None
            else:
                assert c2[nid][k]["value"] == pytest.approx(v["value"], rel=1e-10, abs=1e-12)
