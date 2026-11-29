"""Construction des flux d'une étude (§9.2).

Le réseau est une liste de flux : plusieurs flux peuvent relier les deux
mêmes bacs. Les bacs sont les nœuds internes ; sources d'eau, réseaux, sortie
des pièces et atmosphère sont des frontières.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from app.domain.qcore import results
from app.domain.qcore.graph import ProjectModel
from app.domain.qcore.results import Diagnostic, Ref

from .manifest import TANK_TYPES

PIECES_OUT = "PIECES_OUT"
ATMOSPHERE = "ATMOSPHERE"

FlowKind = Literal["DRAG_OUT", "MAKEUP", "TRANSFER", "OVERFLOW", "EVAPORATION"]


@dataclass(frozen=True)
class Flow:
    id: str
    kind: FlowKind
    src: str
    dst: str
    rate: float | None  # None : flux de fermeture
    closure_of: str | None = None
    carries: bool = True
    ref: Ref | None = None
    origin: dict[str, Any] | None = None


@dataclass
class Network:
    tanks: list[str] = field(default_factory=list)  # clés des bacs (id en chaîne)
    flows: list[Flow] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)


def key(node_id: int) -> str:
    return str(node_id)


def _name(model: ProjectModel, node_id: int) -> str:
    try:
        return model.node(node_id).name
    except KeyError:
        return f"#{node_id}"


def compile_network(model: ProjectModel) -> Network:
    net = Network()
    tanks = {n.id: n for n in model.nodes_of_type(*TANK_TYPES)}
    net.tanks = [key(i) for i in tanks]
    level = {i: n.properties.get("level_control") for i, n in tanks.items()}
    in_sequence: set[int] = set()

    # 1. Entraînement par les pièces, étape par étape.
    for seq in sorted(model.sequences, key=lambda s: (s.position, s.id)):
        steps = sorted(seq.steps, key=lambda s: s.position)
        rate = seq.properties.get("production_rate")
        default_drag = seq.properties.get("drag_out")
        for k, step in enumerate(steps):
            in_sequence.add(step.node_id)
            drag = step.properties.get("drag_out_override")
            drag = default_drag if drag is None else drag
            q = float(rate) * float(drag)
            origin = {"sequence_id": seq.id, "step_index": k}
            ref = Ref(kind="step", id=step.id)
            if k + 1 < len(steps):
                nxt = steps[k + 1]
                if nxt.node_id == step.node_id:
                    net.diagnostics.append(results.info(
                        "CONSECUTIVE_SAME_TANK",
                        f"Gamme {seq.name} : deux étapes consécutives dans {_name(model, step.node_id)} ; "
                        "aucun entraînement entre elles.",
                        [ref, Ref(kind="step", id=nxt.id)],
                    ))
                    continue
                dst = key(nxt.node_id)
            else:
                dst = PIECES_OUT
            net.flows.append(Flow(id=f"d{seq.id}.{k}", kind="DRAG_OUT", src=key(step.node_id), dst=dst,
                                  rate=q, ref=ref, origin=origin))

    # 2. Liaisons.
    for e in sorted(model.edges, key=lambda e: e.id):
        ref = Ref(kind="edge", id=e.id)
        src, dst = key(e.source_id), key(e.target_id)
        if e.type in ("MAKEUP", "TRANSFER"):
            if e.properties.get("mode") == "AUTO":
                if e.target_id in level and level[e.target_id] != "MAKEUP_AUTO":
                    net.diagnostics.append(results.error(
                        "LEVEL_CONTROL_MISMATCH", "inconsistent",
                        f"Une arrivée régulée (AUTO) alimente {_name(model, e.target_id)}, "
                        "dont le niveau est tenu par surverse.",
                        [ref, Ref(kind="node", id=e.target_id, field="level_control")],
                    ))
                    continue
                net.flows.append(Flow(id=f"e{e.id}", kind=e.type, src=src, dst=dst, rate=None,
                                      closure_of=dst, ref=ref))
            else:
                net.flows.append(Flow(id=f"e{e.id}", kind=e.type, src=src, dst=dst,
                                      rate=float(e.properties["flow"]), ref=ref))
        elif e.type == "OVERFLOW":
            if e.source_id in level and level[e.source_id] != "OVERFLOW":
                net.diagnostics.append(results.error(
                    "LEVEL_CONTROL_MISMATCH", "inconsistent",
                    f"{_name(model, e.source_id)} a une surverse alors que son niveau est tenu par un "
                    "appoint régulé.",
                    [ref, Ref(kind="node", id=e.source_id, field="level_control")],
                ))
                continue
            net.flows.append(Flow(id=f"e{e.id}", kind="OVERFLOW", src=src, dst=dst, rate=None,
                                  closure_of=src, ref=ref))
        # DUMP : hors régime continu (§9.6).

    # 3. Évaporation : sort sans emporter les espèces.
    for i in tanks:
        rv = model.resolved_value(i, "evaporation")
        if rv is not None and rv.value:
            net.flows.append(Flow(id=f"v{i}", kind="EVAPORATION", src=key(i), dst=ATMOSPHERE, rate=rv.value,
                                  carries=False, ref=Ref(kind="node", id=i, field="evaporation")))

    # 4. Signalements.
    for i, n in tanks.items():
        if i not in in_sequence:
            net.diagnostics.append(results.info(
                "TANK_NOT_IN_ANY_SEQUENCE", f"{n.name} n'est utilisé par aucune gamme.", [Ref(kind="node", id=i)],
            ))
    linked = {e.source_id for e in model.edges} | {e.target_id for e in model.edges}
    for n in model.nodes_of_type("WATER_SOURCE", "NETWORK"):
        if n.id not in linked:
            net.diagnostics.append(results.info(
                "UNUSED_NODE", f"{n.name} n'est relié à aucun bac.", [Ref(kind="node", id=n.id)],
            ))
    return net
