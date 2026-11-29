"""ProjectModel : copie en mémoire, immuable et sérialisable d'une étude (qcore 6.2).

C'est la seule entrée d'un solveur et d'une fonction de champ calculé.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .results import Diagnostic

Origin = Literal["computed", "entered", "ignored"]


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class ProjectData(_Frozen):
    id: int
    domain_id: str
    name: str
    properties: dict[str, Any] = Field(default_factory=dict)


class SystemData(_Frozen):
    id: int
    type: str
    name: str
    position: int = 0
    properties: dict[str, Any] = Field(default_factory=dict)


class NodeData(_Frozen):
    id: int
    type: str
    name: str
    system_id: int | None = None
    position: int = 0
    properties: dict[str, Any] = Field(default_factory=dict)


class EdgeData(_Frozen):
    id: int
    type: str
    source_id: int
    target_id: int
    properties: dict[str, Any] = Field(default_factory=dict)


class StepData(_Frozen):
    id: int
    position: int
    node_id: int
    properties: dict[str, Any] = Field(default_factory=dict)


class SequenceData(_Frozen):
    id: int
    system_id: int
    name: str
    position: int = 0
    properties: dict[str, Any] = Field(default_factory=dict)
    steps: list[StepData] = Field(default_factory=list)


class ComponentData(_Frozen):
    child_id: int
    coefficient: float
    properties: dict[str, Any] = Field(default_factory=dict)


class LibraryItemData(_Frozen):
    id: int
    library_id: str
    key: str
    name: str
    properties: dict[str, Any] = Field(default_factory=dict)
    components: list[ComponentData] = Field(default_factory=list)


class ResolvedValue(_Frozen):
    """Valeur résolue d'un champ calculé surchargeable (qcore 4.6)."""

    value: float | None
    unit: str
    origin: Origin
    missing: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    diagnostics: list[Diagnostic] = Field(default_factory=list)
    inputs: dict[str, Any] = Field(default_factory=dict)


class ProjectModel(_Frozen):
    project: ProjectData
    systems: list[SystemData] = Field(default_factory=list)
    nodes: list[NodeData] = Field(default_factory=list)
    edges: list[EdgeData] = Field(default_factory=list)
    sequences: list[SequenceData] = Field(default_factory=list)
    library: list[LibraryItemData] = Field(default_factory=list)
    # node_id (en chaîne, pour la sérialisation JSON) -> field_id -> valeur résolue
    resolved: dict[str, dict[str, ResolvedValue]] = Field(default_factory=dict)

    # --- Accès ----------------------------------------------------------
    def node(self, node_id: int) -> NodeData:
        for n in self.nodes:
            if n.id == node_id:
                return n
        raise KeyError(node_id)

    def nodes_of_type(self, *types: str) -> list[NodeData]:
        return [n for n in self.nodes if n.type in types]

    def edges_of_type(self, *types: str) -> list[EdgeData]:
        return [e for e in self.edges if e.type in types]

    def library_item(self, item_id: int) -> LibraryItemData:
        for item in self.library:
            if item.id == item_id:
                return item
        raise KeyError(item_id)

    def resolved_value(self, node_id: int, field_id: str) -> ResolvedValue | None:
        return self.resolved.get(str(node_id), {}).get(field_id)

    def with_resolved(self, resolved: dict[str, dict[str, ResolvedValue]]) -> "ProjectModel":
        return self.model_copy(update={"resolved": resolved})


def canonical_json(model: ProjectModel) -> str:
    """JSON canonique : listes d'entités triées par id, clés triées, flottants en repr."""
    data = model.model_dump(mode="json")
    for key in ("systems", "nodes", "edges", "sequences", "library"):
        data[key] = sorted(data[key], key=lambda d: d["id"])
    for seq in data["sequences"]:
        seq["steps"] = sorted(seq["steps"], key=lambda s: s["position"])
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def input_hash(model: ProjectModel, engine_version: str) -> str:
    payload = canonical_json(model) + "\n" + engine_version
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
