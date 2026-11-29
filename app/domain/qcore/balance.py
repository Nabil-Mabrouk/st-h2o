"""Brique `balance` : bilan conservatif avec flux de fermeture (qcore 5.1).

Chaque nœud interne s'équilibre (Σ entrants − Σ sortants = 0) grâce à un seul
flux inconnu, son flux de fermeture. Un nœud cité par un flux mais absent de
`nodes` est une frontière, sans équation.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np
from pydantic import BaseModel, Field

from . import linalg, results
from .results import Check, Diagnostic, Ref


@dataclass(frozen=True)
class BFlow:
    id: str
    src: str
    dst: str
    rate: float | None  # None = inconnu
    closure_of: str | None = None
    ref: Ref | None = None


class BalanceSolution(BaseModel):
    rates: dict[str, float] = Field(default_factory=dict)
    checks: list[Check] = Field(default_factory=list)
    diagnostics: list[Diagnostic] = Field(default_factory=list)
    ok: bool = False


def _refs(names: Sequence[str], node_refs: Mapping[str, Ref] | None) -> list[Ref]:
    if not node_refs:
        return []
    return [node_refs[n] for n in names if n in node_refs]


def solve_balance(
    nodes: Sequence[str],
    flows: Sequence[BFlow],
    *,
    rel_tol: float = 1e-9,
    max_cond: float = 1e12,
    node_refs: Mapping[str, Ref] | None = None,
) -> BalanceSolution:
    internal = list(dict.fromkeys(nodes))
    index = {n: i for i, n in enumerate(internal)}

    # --- Contrôle des entrées (erreurs de programmation du domaine) -----------
    ids = [f.id for f in flows]
    if len(set(ids)) != len(ids):
        raise ValueError("identifiants de flux en double")
    for f in flows:
        if f.src == f.dst:
            raise ValueError(f"flux {f.id} : source et destination identiques")
        if f.rate is None and f.closure_of is None:
            raise ValueError(f"flux {f.id} : débit inconnu sans nœud à fermer")
        if f.rate is not None and f.closure_of is not None:
            raise ValueError(f"flux {f.id} : un flux de fermeture doit avoir un débit inconnu")
        if f.closure_of is not None:
            if f.closure_of not in index:
                raise ValueError(f"flux {f.id} : ferme un nœud non interne {f.closure_of!r}")
            if f.closure_of not in (f.src, f.dst):
                raise ValueError(f"flux {f.id} : ne touche pas le nœud qu'il ferme")
        if f.rate is not None and (not np.isfinite(f.rate) or f.rate < 0):
            raise ValueError(f"flux {f.id} : débit connu négatif ou non fini")

    # --- Un flux de fermeture par nœud interne ---------------------------------
    closures: dict[str, list[BFlow]] = {n: [] for n in internal}
    for f in flows:
        if f.closure_of is not None:
            closures[f.closure_of].append(f)
    diagnostics: list[Diagnostic] = []
    for n, cl in closures.items():
        if not cl:
            diagnostics.append(results.error(
                "CLOSURE_MISSING", "inconsistent",
                f"Le nœud {n} n'a aucun flux pour fermer son bilan.",
                _refs([n], node_refs), node=n,
            ))
        elif len(cl) > 1:
            diagnostics.append(results.error(
                "CLOSURE_DUPLICATE", "inconsistent",
                f"Le nœud {n} a {len(cl)} flux de fermeture ; un seul est permis.",
                _refs([n], node_refs) + [f.ref for f in cl if f.ref], node=n, flows=[f.id for f in cl],
            ))
    known_rates = {f.id: float(f.rate) for f in flows if f.rate is not None}
    if diagnostics:
        return BalanceSolution(rates=known_rates, diagnostics=diagnostics, ok=False)

    unknown_of = {n: closures[n][0] for n in internal}
    col = {unknown_of[n].id: index[n] for n in internal}
    tol = rel_tol * max(1.0, sum(abs(r) for r in known_rates.values()))

    # --- Assemblage : ligne i = Σ entrants − Σ sortants du nœud i ---------------
    triplets: list[tuple[int, int, float]] = []
    b = np.zeros(len(internal))
    for f in flows:
        for node, sign in ((f.dst, 1.0), (f.src, -1.0)):
            if node not in index:
                continue
            i = index[node]
            if f.rate is None:
                triplets.append((i, col[f.id], sign))
            else:
                b[i] -= sign * f.rate
    a = linalg.assemble(len(internal), triplets)
    sol = linalg.solve(a, b, max_cond=max_cond)

    if sol.status == "singular":
        cited = [internal[k] for k in sol.null_support] or internal
        diagnostics.append(results.error(
            "SINGULAR_BALANCE", "no_solution",
            f"Le bilan ne peut pas être résolu : les nœuds {', '.join(cited)} forment un ensemble sans issue.",
            _refs(cited, node_refs), nodes=cited,
        ))
        return BalanceSolution(rates=known_rates, diagnostics=diagnostics, ok=False)
    if sol.status == "ill_conditioned":
        diagnostics.append(results.error(
            "ILL_CONDITIONED", "no_solution",
            "Le bilan est numériquement instable.", _refs(internal, node_refs), cond=sol.cond,
        ))
        return BalanceSolution(rates=known_rates, diagnostics=diagnostics, ok=False)

    assert sol.x is not None
    rates = dict(known_rates)
    for n in internal:
        f = unknown_of[n]
        v = float(sol.x[index[n]])
        if abs(v) <= tol:
            v = 0.0
        elif v < 0:
            sense = "deficit" if f.src == n else "excess"
            word = "manque" if sense == "deficit" else "excède"
            diagnostics.append(results.error(
                "NEGATIVE_CLOSURE", "inconsistent",
                f"Le nœud {n} ne peut pas être équilibré : il {word} {abs(v):.6g}.",
                _refs([n], node_refs) + ([f.ref] if f.ref else []),
                node=n, value=v, sense=sense, flow=f.id,
            ))
        rates[f.id] = v

    # --- Contrôles de résidus ------------------------------------------------
    checks: list[Check] = []
    residual = {n: 0.0 for n in internal}
    boundary_in = boundary_out = 0.0
    for f in flows:
        r = rates[f.id]
        if f.dst in residual:
            residual[f.dst] += r
        if f.src in residual:
            residual[f.src] -= r
        if f.src not in index and f.dst in index:
            boundary_in += r
        elif f.dst not in index and f.src in index:
            boundary_out += r
    for n in internal:
        checks.append(Check(name=f"balance:node:{n}", value=abs(residual[n]), tolerance=tol,
                            passed=abs(residual[n]) <= tol, refs=_refs([n], node_refs)))
    g = abs(boundary_in - boundary_out)
    checks.append(Check(name="balance:global", value=g, tolerance=tol, passed=g <= tol))
    failed = [c for c in checks if not c.passed]
    if failed:
        diagnostics.append(results.error(
            "RESIDUAL_OUT_OF_TOLERANCE", "no_solution",
            "Le bilan résolu ne respecte pas la conservation dans la tolérance.",
            checks=[c.name for c in failed],
        ))
    ok = not any(d.severity == "error" for d in diagnostics)
    return BalanceSolution(rates=rates, checks=checks, diagnostics=diagnostics, ok=ok)
