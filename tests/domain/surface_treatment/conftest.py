"""Fabriques de ProjectModel du domaine traitement de surface (§11.1)."""

from __future__ import annotations

import itertools
from typing import Any

import pytest

from app.domain.qcore.execution import execute
from app.domain.qcore.graph import (
    ComponentData,
    EdgeData,
    LibraryItemData,
    NodeData,
    ProjectData,
    ProjectModel,
    SequenceData,
    StepData,
    SystemData,
)
from app.domain.qcore.results import RunResult
from app.domain.surface_treatment import DOMAIN

# Bibliothèque de test : (clé, charge, masse molaire, conservative)
IONS = {
    "Na+": (1, 22.99, True),
    "Cl-": (-1, 35.45, True),
    "SO4--": (-2, 96.06, True),
    "OH-": (-1, 17.007, False),
    "H+": (1, 1.008, False),
    "Ni++": (2, 58.69, True),
}


def entered(value: float) -> dict[str, Any]:
    return {"mode": "entered", "value": value}


class Study:
    """Construit une étude pas à pas ; `build()` renvoie le ProjectModel."""

    def __init__(self, **project_props: Any) -> None:
        self._ids = itertools.count(1)
        self.project_props = dict(project_props)
        self.line = SystemData(id=next(self._ids), type="LINE", name="Ligne 1")
        self.nodes: list[NodeData] = []
        self.edges: list[EdgeData] = []
        self.sequences: list[SequenceData] = []
        self.library: dict[str, LibraryItemData] = {}

    # --- Bibliothèque ----------------------------------------------------
    def ion(self, k: str) -> int:
        if k not in self.library:
            charge, mm, cons = IONS[k]
            self.library[k] = LibraryItemData(id=next(self._ids), library_id="ions", key=k, name=k,
                                              properties={"charge": charge, "molar_mass": mm, "conservative": cons})
        return self.library[k].id

    def product(self, k: str, ions: dict[str, float], **props: Any) -> int:
        comps = [ComponentData(child_id=self.ion(i), coefficient=nu) for i, nu in ions.items()]
        self.library[k] = LibraryItemData(id=next(self._ids), library_id="products", key=k, name=k,
                                          properties=props, components=comps)
        return self.library[k].id

    # --- Nœuds -----------------------------------------------------------
    def _node(self, type_: str, name: str, in_line: bool, props: dict[str, Any]) -> int:
        nid = next(self._ids)
        self.nodes.append(NodeData(id=nid, type=type_, name=name, system_id=self.line.id if in_line else None,
                                   position=len(self.nodes), properties={k: v for k, v in props.items()
                                                                          if v is not None}))
        return nid

    def bath(self, name: str, components: list[dict[str, Any]], *, level: str = "MAKEUP_AUTO",
             evaporation: Any = 0.0, **props: Any) -> int:
        if isinstance(evaporation, (int, float)):
            evaporation = entered(evaporation)
        return self._node("PROCESS_BATH", name, True, {"level_control": level, "components": components,
                                                        "evaporation": evaporation, **props})

    def rinse(self, name: str, *, level: str = "OVERFLOW", evaporation: Any = 0.0, **props: Any) -> int:
        if isinstance(evaporation, (int, float)):
            evaporation = entered(evaporation)
        return self._node("RINSE", name, True, {"level_control": level, "evaporation": evaporation, **props})

    def water(self, name: str = "Eau", quality: list[dict[str, Any]] | None = None) -> int:
        return self._node("WATER_SOURCE", name, False, {"quality": quality})

    def network(self, name: str = "Réseau", category: str = "PHYSICO_CHEMICAL") -> int:
        return self._node("NETWORK", name, False, {"category": category})

    def ion_line(self, k: str, value: float) -> dict[str, Any]:
        return {"ion": self.ion(k), "value": value, "basis": "G_PER_L_ION"}

    # --- Liaisons --------------------------------------------------------
    def _edge(self, type_: str, src: int, dst: int, props: dict[str, Any]) -> int:
        eid = next(self._ids)
        self.edges.append(EdgeData(id=eid, type=type_, source_id=src, target_id=dst, properties=props))
        return eid

    def makeup(self, src: int, dst: int, flow: float | None = None) -> int:
        props = {"mode": "AUTO"} if flow is None else {"mode": "FIXED", "flow": flow}
        return self._edge("MAKEUP", src, dst, props)

    def transfer(self, src: int, dst: int, flow: float | None = None) -> int:
        props = {"mode": "AUTO"} if flow is None else {"mode": "FIXED", "flow": flow}
        return self._edge("TRANSFER", src, dst, props)

    def overflow(self, src: int, dst: int) -> int:
        return self._edge("OVERFLOW", src, dst, {})

    def dump(self, src: int, dst: int, frequency: float, fraction: float) -> int:
        return self._edge("DUMP", src, dst, {"frequency": frequency, "volume_fraction": fraction})

    def sequence(self, tanks: list[int], *, rate: float | None, drag: float | None,
                 overrides: dict[int, float] | None = None, name: str = "") -> int:
        sid = next(self._ids)
        steps = []
        for i, t in enumerate(tanks):
            props = {}
            if overrides and i in overrides:
                props["drag_out_override"] = overrides[i]
            steps.append(StepData(id=next(self._ids), position=i, node_id=t, properties=props))
        props = {k: v for k, v in {"production_rate": rate, "drag_out": drag}.items() if v is not None}
        self.sequences.append(SequenceData(id=sid, system_id=self.line.id, name=name or f"Gamme {sid}",
                                           position=len(self.sequences), properties=props, steps=steps))
        return sid

    def build(self) -> ProjectModel:
        return ProjectModel(
            project=ProjectData(id=1000, domain_id="surface_treatment", name="test", properties=self.project_props),
            systems=[self.line], nodes=self.nodes, edges=self.edges, sequences=self.sequences,
            library=list(self.library.values()),
        )

    def run(self) -> RunResult:
        return execute(DOMAIN, self.build())


# --- Lecture des résultats ----------------------------------------------------
def conc(res: RunResult, node_id: int, species: str) -> float | None:
    for t in res.results["tanks"]:
        if t["node_id"] == node_id:
            return t["concentrations"][species]["value"]
    raise KeyError(node_id)


def flow(res: RunResult, edge_id: int) -> float:
    for f in res.results["flows"]:
        if f["id"] == f"e{edge_id}":
            return f["flow"]
    raise KeyError(edge_id)


def network(res: RunResult, node_id: int) -> dict[str, Any]:
    return next(n for n in res.results["networks"] if n["node_id"] == node_id)


def bath_result(res: RunResult, node_id: int) -> dict[str, Any]:
    return next(b for b in res.results["baths"] if b["node_id"] == node_id)


def codes(res: RunResult) -> list[str]:
    return [d.code for d in res.diagnostics]


def assumption_codes(res: RunResult) -> list[str]:
    return [d.code for d in res.assumptions]


@pytest.fixture
def study() -> Study:
    return Study()
