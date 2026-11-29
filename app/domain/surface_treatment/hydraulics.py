"""Bilan hydraulique des bacs → brique `balance` (§9.3)."""

from __future__ import annotations

from app.domain.qcore.balance import BalanceSolution, BFlow, solve_balance
from app.domain.qcore.graph import ProjectModel
from app.domain.qcore.results import Diagnostic, Ref

from .compile import Network

REL_TOL = 1e-9  # D-08
MAX_COND = 1e12


def _names(model: ProjectModel, keys) -> str:
    out = []
    for k in keys:
        try:
            out.append(model.node(int(k)).name)
        except (KeyError, ValueError):
            out.append(str(k))
    return ", ".join(out)


def _reword(model: ProjectModel, d: Diagnostic) -> Diagnostic:
    """Messages de la brique dans le vocabulaire du domaine ; code et data conservés."""
    data = d.data
    msg = d.message
    if d.code == "NEGATIVE_CLOSURE":
        name, v = _names(model, [data["node"]]), abs(data["value"])
        if data["sense"] == "deficit":
            msg = (f"Le bac {name} perd {v:.6g} L/h de plus qu'il ne reçoit : augmentez l'appoint "
                   "ou passez-le en appoint régulé.")
        else:
            msg = f"Le bac {name} reçoit {v:.6g} L/h de plus qu'il ne perd : il déborderait."
    elif d.code == "SINGULAR_BALANCE":
        msg = f"Les bacs {_names(model, data['nodes'])} forment une boucle de surverses sans sortie."
    elif d.code == "CLOSURE_MISSING":
        node = model.node(int(data["node"]))
        if node.properties.get("level_control") == "OVERFLOW":
            msg = f"Le bac {node.name} est régulé par surverse mais n'a aucune surverse."
        else:
            msg = f"Le bac {node.name} est en appoint régulé mais aucune arrivée AUTO ne l'alimente."
    elif d.code == "CLOSURE_DUPLICATE":
        msg = (f"Le bac {_names(model, [data['node']])} a plusieurs arrivées régulées (AUTO) ; "
               "une seule est permise.")
    elif d.code == "ILL_CONDITIONED":
        msg = "Le bilan hydraulique est numériquement instable."
    return d.model_copy(update={"message": msg})


def solve_hydraulics(model: ProjectModel, net: Network) -> BalanceSolution:
    refs = {n: Ref(kind="node", id=int(n)) for n in net.tanks}
    flows = [BFlow(id=f.id, src=f.src, dst=f.dst, rate=f.rate, closure_of=f.closure_of, ref=f.ref)
             for f in net.flows]
    sol = solve_balance(net.tanks, flows, rel_tol=REL_TOL, max_cond=MAX_COND, node_refs=refs)
    return sol.model_copy(update={"diagnostics": [_reword(model, d) for d in sol.diagnostics]})
