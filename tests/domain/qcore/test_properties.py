"""Propriétés de `balance` + `transport` sur des réseaux générés (qcore 8.2).

Conservation par nœud et globale, principe du maximum, invariance par
permutation. Graine fixe : les réseaux sont reproductibles.
"""

import random

import pytest

from app.domain.qcore.balance import BFlow, solve_balance
from app.domain.qcore.transport import TFlow, solve_transport


def random_network(rng: random.Random):
    n = rng.randint(1, 8)
    nodes = [f"N{i}" for i in range(n)]
    flows: list[BFlow] = []
    fixed = {}
    k = 0
    for i, node in enumerate(nodes):
        src = f"S{i}"
        fixed[src] = rng.uniform(0.0, 100.0)
        flows.append(BFlow(f"f{k}", src, node, rng.uniform(50.0, 100.0)))
        k += 1
    # Liaisons connues entre nœuds (cycles permis), de faible débit.
    for _ in range(rng.randint(0, 2 * n)):
        a, b = rng.sample(nodes, 2) if n > 1 else (None, None)
        if a is None:
            break
        flows.append(BFlow(f"f{k}", a, b, rng.uniform(0.1, 5.0)))
        k += 1
    # Sorties sans grandeur (évaporation abstraite) sur quelques nœuds.
    non_carrying = set()
    for node in nodes:
        if rng.random() < 0.3:
            flows.append(BFlow(f"f{k}", node, "VAP", rng.uniform(0.1, 3.0)))
            non_carrying.add(f"f{k}")
            k += 1
    # Fermeture : une sortie par nœud, vers un autre nœud (cascade) ou l'extérieur.
    for i, node in enumerate(nodes):
        dst = nodes[i + 1] if i + 1 < n and rng.random() < 0.4 else f"X{i}"
        flows.append(BFlow(f"f{k}", node, dst, None, closure_of=node))
        k += 1
    return nodes, flows, fixed, non_carrying


def solve(nodes, flows, fixed, non_carrying):
    bal = solve_balance(nodes, flows)
    assert bal.ok, bal.diagnostics
    tflows = [TFlow(f.id, f.src, f.dst, bal.rates[f.id], carries=f.id not in non_carrying) for f in flows]
    tr = solve_transport(nodes, fixed, tflows)
    assert tr.ok, tr.diagnostics
    return bal, tr


@pytest.mark.parametrize("seed", range(60))
def test_conservation_and_maximum_principle(seed):
    rng = random.Random(seed)
    nodes, flows, fixed, non_carrying = random_network(rng)
    bal, tr = solve(nodes, flows, fixed, non_carrying)
    assert all(c.passed for c in bal.checks + tr.checks)
    lo, hi = min(fixed.values()), max(fixed.values())
    for n in nodes:
        assert tr.values[n] >= lo - 1e-9
        # Une sortie non porteuse (évaporation abstraite) concentre : le
        # maximum ne vaut qu'en son absence.
        if not non_carrying:
            assert tr.values[n] <= hi + 1e-9


@pytest.mark.parametrize("seed", range(40))
def test_maximum_principle_without_non_carrying_outflows(seed):
    rng = random.Random(500 + seed)
    nodes, flows, fixed, non_carrying = random_network(rng)
    flows = [f for f in flows if f.id not in non_carrying]
    _, tr = solve(nodes, flows, fixed, set())
    lo, hi = min(fixed.values()), max(fixed.values())
    for n in nodes:
        assert lo - 1e-9 <= tr.values[n] <= hi + 1e-9


@pytest.mark.parametrize("seed", range(20))
def test_permutation_invariance(seed):
    rng = random.Random(seed)
    nodes, flows, fixed, non_carrying = random_network(rng)
    _, tr1 = solve(nodes, flows, fixed, non_carrying)
    rng2 = random.Random(1000 + seed)
    nodes2, flows2 = nodes[:], flows[:]
    rng2.shuffle(nodes2)
    rng2.shuffle(flows2)
    _, tr2 = solve(nodes2, flows2, fixed, non_carrying)
    for n in nodes:
        assert tr2.values[n] == pytest.approx(tr1.values[n], rel=1e-10, abs=1e-12)
