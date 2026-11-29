"""Systèmes linéaires denses : assemblage, rang, conditionnement, résolution (qcore 5.4).

Ne lève jamais d'exception numérique vers l'appelant : le résultat porte un
statut que la brique appelante traduit en diagnostic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Literal

import numpy as np

LinearStatus = Literal["ok", "singular", "ill_conditioned"]


@dataclass(frozen=True)
class LinearSolution:
    status: LinearStatus
    x: np.ndarray | None
    rank: int
    cond: float
    residual: float  # max |A·x − b| (inf si pas de solution)
    null_support: tuple[int, ...] = ()  # inconnues impliquées dans la singularité


def assemble(n: int, triplets: Iterable[tuple[int, int, float]]) -> np.ndarray:
    """Matrice n×n ; les coefficients d'un même (ligne, colonne) s'additionnent."""
    a = np.zeros((n, n), dtype=float)
    for i, j, v in triplets:
        a[i, j] += v
    return a


def null_support(a: np.ndarray, tol: float | None = None) -> tuple[int, ...]:
    """Indices des inconnues qui portent le noyau de `a` (vecteurs singuliers ~ 0)."""
    if a.size == 0:
        return ()
    _, s, vt = np.linalg.svd(a)
    if tol is None:
        tol = max(a.shape) * np.finfo(float).eps * (s[0] if s.size else 1.0)
    idx: set[int] = set()
    for k, sv in enumerate(s):
        if sv <= tol:
            idx.update(int(i) for i in np.nonzero(np.abs(vt[k]) > 1e-8)[0])
    return tuple(sorted(idx))


def solve(a: np.ndarray, b: np.ndarray, *, max_cond: float = 1e12) -> LinearSolution:
    n = a.shape[0]
    if n == 0:
        return LinearSolution("ok", np.zeros(0), 0, 1.0, 0.0)
    rank = int(np.linalg.matrix_rank(a))
    if rank < n:
        return LinearSolution("singular", None, rank, float("inf"), float("inf"), null_support(a))
    cond = float(np.linalg.cond(a))
    if not np.isfinite(cond) or cond > max_cond:
        return LinearSolution("ill_conditioned", None, rank, cond, float("inf"))
    x = np.linalg.solve(a, b)
    residual = float(np.max(np.abs(a @ x - b))) if n else 0.0
    return LinearSolution("ok", x, rank, cond, residual)
