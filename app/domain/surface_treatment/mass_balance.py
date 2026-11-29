"""Bilan matière par espèce → brique `transport` (§9.4)."""

from __future__ import annotations

from app.domain.qcore.graph import ProjectModel
from app.domain.qcore.results import Diagnostic, Ref
from app.domain.qcore.transport import TFlow, TransportSolution, solve_transport

from .chemistry import Species
from .compile import Network
from .hydraulics import MAX_COND, REL_TOL, _names


def _reword(model: ProjectModel, sp: Species, d: Diagnostic) -> Diagnostic:
    data = d.data
    msg = d.message
    if d.code == "ACCUMULATION":
        msg = (f"L'espèce {sp.key} s'accumule dans {_names(model, data['nodes'])} : aucune sortie liquide "
               "ne l'évacue (rejet zéro sans purge).")
    elif d.code == "ILL_CONDITIONED":
        msg = f"Le calcul de {sp.key} est numériquement instable."
    elif d.code == "UNDETERMINED_VALUE":
        msg = (f"La concentration en {sp.key} de {_names(model, [data['node']])} est indéterminée : "
               "le bac n'échange aucun liquide porteur.")
    elif d.code == "MISSING_BOUNDARY_VALUE":
        msg = f"{_names(model, [data['node']])} alimente la ligne sans teneur connue en {sp.key}."
    return d.model_copy(update={"message": msg, "data": {**data, "species": sp.key}})


def solve_species(model: ProjectModel, net: Network, rates: dict[str, float], sp: Species,
                  fixed: dict[str, float]) -> TransportSolution:
    refs = {str(n.id): Ref(kind="node", id=n.id) for n in model.nodes}
    flows = [TFlow(id=f.id, src=f.src, dst=f.dst, rate=rates[f.id], carries=f.carries, ref=f.ref)
             for f in net.flows]
    sol = solve_transport(net.tanks, fixed, flows, rel_tol=REL_TOL, max_cond=MAX_COND, node_refs=refs)
    checks = [c.model_copy(update={"name": f"{sp.key}:{c.name}"}) for c in sol.checks]
    return sol.model_copy(update={"diagnostics": [_reword(model, sp, d) for d in sol.diagnostics],
                                  "checks": checks})
