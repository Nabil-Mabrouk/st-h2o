"""Brique `transport` : grandeur portée par les flux (qcore 5.2).

Nœuds internes parfaitement mélangés ; leurs sorties portent leur valeur.
Valeurs imposées (`fixed`) en certains nœuds internes ou frontières.
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np
from pydantic import BaseModel, Field

from . import linalg, results
from .results import Check, Diagnostic, Ref


@dataclass(frozen=True)
class TFlow:
    id: str
    src: str
    dst: str
    rate: float
    carries: bool = True
    ref: Ref | None = None


class TransportSolution(BaseModel):
    values: dict[str, float | None] = Field(default_factory=dict)
    fluxes: dict[str, float] = Field(default_factory=dict)
    imbalance: dict[str, float] = Field(default_factory=dict)
    checks: list[Check] = Field(default_factory=list)
    diagnostics: list[Diagnostic] = Field(default_factory=list)
    ok: bool = False


def _refs(names, node_refs: Mapping[str, Ref] | None) -> list[Ref]:
    if not node_refs:
        return []
    return [node_refs[n] for n in names if n in node_refs]


def solve_transport(
    nodes: Sequence[str],
    fixed: Mapping[str, float],
    flows: Sequence[TFlow],
    *,
    rel_tol: float = 1e-9,
    max_cond: float = 1e12,
    node_refs: Mapping[str, Ref] | None = None,
) -> TransportSolution:
    internal = list(dict.fromkeys(nodes))
    internal_set = set(internal)
    ids = [f.id for f in flows]
    if len(set(ids)) != len(ids):
        raise ValueError("identifiants de flux en double")
    for f in flows:
        if f.src == f.dst:
            raise ValueError(f"flux {f.id} : source et destination identiques")
        if not np.isfinite(f.rate) or f.rate < 0:
            raise ValueError(f"flux {f.id} : débit négatif ou non fini")
    for k, v in fixed.items():
        if not np.isfinite(v):
            raise ValueError(f"valeur imposée non finie pour {k!r}")

    # Seuls les flux porteurs de débit non nul transportent la grandeur.
    active = [f for f in flows if f.carries and f.rate > 0]
    diagnostics: list[Diagnostic] = []

    # --- Frontières d'où part la grandeur : valeur obligatoire ---------------
    missing = sorted({f.src for f in active if f.src not in internal_set and f.src not in fixed})
    for src in missing:
        diagnostics.append(results.error(
            "MISSING_BOUNDARY_VALUE", "incomplete",
            f"La frontière {src} alimente le système sans valeur connue.",
            _refs([src], node_refs), node=src,
        ))
    if missing:
        return TransportSolution(diagnostics=diagnostics, ok=False)

    unknown = [n for n in internal if n not in fixed]
    unknown_set = set(unknown)

    # --- Nœuds inconnus sans issue : accumulation ou valeur indéterminée -----
    preds: dict[str, set[str]] = defaultdict(set)
    for f in active:
        preds[f.dst].add(f.src)
    exits = {f.src for f in active if f.dst not in internal_set or f.dst in fixed}
    can_exit: set[str] = set()
    queue = deque(n for n in exits if n in unknown_set)
    can_exit.update(queue)
    while queue:
        n = queue.popleft()
        for p in preds[n]:
            if p in unknown_set and p not in can_exit:
                can_exit.add(p)
                queue.append(p)
    trapped = [n for n in unknown if n not in can_exit]
    trapped_set = set(trapped)
    undetermined: list[str] = []
    if trapped:
        fed_from_outside = any(
            f.dst in trapped_set and f.src not in trapped_set
            and (f.src in unknown_set or fixed.get(f.src, 0.0) != 0.0)
            for f in active
        )
        if fed_from_outside:
            diagnostics.append(results.error(
                "ACCUMULATION", "no_solution",
                f"La grandeur s'accumule dans {', '.join(trapped)} : aucun flux porteur ne l'évacue.",
                _refs(trapped, node_refs), nodes=trapped,
            ))
            return TransportSolution(diagnostics=diagnostics, ok=False)
        undetermined = trapped
        for n in undetermined:
            diagnostics.append(results.info(
                "UNDETERMINED_VALUE", f"La valeur du nœud {n} est indéterminée.",
                _refs([n], node_refs), node=n,
            ))

    solved = [n for n in unknown if n not in trapped_set]
    index = {n: i for i, n in enumerate(solved)}
    values: dict[str, float | None] = {k: float(v) for k, v in fixed.items()}
    for n in undetermined:
        values[n] = None

    # --- Assemblage : L_i·v_i − Σ q·v_j (j inconnu) = Σ q·v_k (k connu) ------
    outflow: dict[str, float] = defaultdict(float)
    for f in active:
        outflow[f.src] += f.rate
    triplets: list[tuple[int, int, float]] = [(index[n], index[n], outflow[n]) for n in solved]
    b = np.zeros(len(solved))
    for f in active:
        if f.dst not in index:
            continue
        i = index[f.dst]
        if f.src in index:
            triplets.append((i, index[f.src], -f.rate))
        elif f.src in fixed:
            b[i] += f.rate * fixed[f.src]
    a = linalg.assemble(len(solved), triplets)
    sol = linalg.solve(a, b, max_cond=max_cond)
    if sol.status != "ok":
        code = "ILL_CONDITIONED" if sol.status == "ill_conditioned" else "ACCUMULATION"
        cited = [solved[k] for k in sol.null_support] or solved
        diagnostics.append(results.error(
            code, "no_solution", "Le transport ne peut pas être résolu de façon fiable.",
            _refs(cited, node_refs), nodes=cited, cond=sol.cond,
        ))
        return TransportSolution(diagnostics=diagnostics, ok=False)
    assert sol.x is not None
    for n in solved:
        values[n] = float(sol.x[index[n]])

    # --- Flux de grandeur, déséquilibre des nœuds imposés --------------------
    fluxes: dict[str, float] = {}
    for f in active:
        v = values.get(f.src)
        if v is not None:
            fluxes[f.id] = f.rate * v
    imbalance: dict[str, float] = {}
    for n in internal:
        if n in fixed:
            out = sum(fluxes.get(f.id, 0.0) for f in active if f.src == n)
            inn = sum(fluxes.get(f.id, 0.0) for f in active if f.dst == n)
            imbalance[n] = out - inn

    # --- Contrôles -----------------------------------------------------------
    scale = max([1.0, *(abs(x) for x in b), *(abs(x) for x in fluxes.values())])
    tol = rel_tol * scale
    checks: list[Check] = []
    for n in solved:
        inn = sum(fluxes.get(f.id, 0.0) for f in active if f.dst == n)
        out = sum(fluxes.get(f.id, 0.0) for f in active if f.src == n)
        r = abs(inn - out)
        checks.append(Check(name=f"transport:node:{n}", value=r, tolerance=tol, passed=r <= tol,
                            refs=_refs([n], node_refs)))
    solved_set = set(solved)
    g_in = sum(fluxes.get(f.id, 0.0) for f in active if f.dst in solved_set and f.src not in solved_set)
    g_out = sum(fluxes.get(f.id, 0.0) for f in active if f.src in solved_set and f.dst not in solved_set)
    g = abs(g_in - g_out)
    checks.append(Check(name="transport:global", value=g, tolerance=tol, passed=g <= tol))
    failed = [c for c in checks if not c.passed]
    if failed:
        diagnostics.append(results.error(
            "RESIDUAL_OUT_OF_TOLERANCE", "no_solution",
            "Le transport résolu ne respecte pas la conservation dans la tolérance.",
            checks=[c.name for c in failed],
        ))
    ok = not any(d.severity == "error" for d in diagnostics)
    return TransportSolution(values=values, fluxes=fluxes, imbalance=imbalance, checks=checks,
                             diagnostics=diagnostics, ok=ok)
