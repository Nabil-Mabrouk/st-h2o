"""Études des cas de référence T1 à T12 (§11.2), réutilisées par plusieurs tests."""

from __future__ import annotations

from types import SimpleNamespace

from .conftest import Study


def t1() -> SimpleNamespace:
    s = Study()
    w, n = s.water(), s.network()
    p = s.bath("P", [s.ion_line("Na+", 50)])
    r = s.rinse("R")
    s.makeup(w, p)
    mk = s.makeup(w, r, 100)
    ov = s.overflow(r, n)
    s.sequence([p, r], rate=10, drag=0.1)
    return SimpleNamespace(study=s, w=w, n=n, p=p, r=r, mk=mk, ov=ov)


def t2(*, with_transfer: bool = True) -> SimpleNamespace:
    s = Study()
    w, n = s.water(), s.network()
    p = s.bath("P", [s.ion_line("Cl-", 40)], evaporation=10)
    r1, r2 = s.rinse("R1"), s.rinse("R2")
    auto = s.makeup(w, p)
    s.makeup(w, r2, 200)
    o21 = s.overflow(r2, r1)
    o1n = s.overflow(r1, n)
    tr = s.transfer(r1, p, 10) if with_transfer else None
    s.sequence([p, r1, r2], rate=50, drag=0.3)
    return SimpleNamespace(study=s, w=w, n=n, p=p, r1=r1, r2=r2, auto=auto, o21=o21, o1n=o1n, tr=tr)


def counter_current(n_rinses: int, ratio: float, c0: float = 40.0, qd: float = 15.0) -> SimpleNamespace:
    """Bain P puis n rinçages ; eau dans le dernier, cascade vers le premier (T4)."""
    s = Study()
    w, net = s.water(), s.network()
    p = s.bath("P", [s.ion_line("Cl-", c0)])
    rinses = [s.rinse(f"R{k + 1}") for k in range(n_rinses)]
    s.makeup(w, p)
    s.makeup(w, rinses[-1], ratio * qd)
    for k in range(n_rinses - 1, 0, -1):
        s.overflow(rinses[k], rinses[k - 1])
    s.overflow(rinses[0], net)
    s.sequence([p, *rinses], rate=qd, drag=1.0)
    return SimpleNamespace(study=s, p=p, rinses=rinses, n=net)
