"""Corps des requêtes de l'API qcore (qcore 6.5).

Les propriétés sont des dictionnaires libres, validés contre le manifeste par
le service : leur forme dépend du domaine. Une valeur `null` supprime la clé.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

Props = dict[str, Any]


class _Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProjectCreate(_Body):
    domain_id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    properties: Props | None = None


class ProjectUpdate(_Body):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    properties: Props | None = None


class SystemCreate(_Body):
    type: str
    name: str = Field(min_length=1, max_length=200)
    position: int | None = None
    properties: Props | None = None


class SystemUpdate(_Body):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    position: int | None = None
    properties: Props | None = None


class NodeCreate(_Body):
    type: str
    name: str = Field(min_length=1, max_length=200)
    system_id: int | None = None
    properties: Props | None = None


class NodeUpdate(_Body):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    system_id: int | None = None
    properties: Props | None = None


class NodeBulkItem(_Body):
    id: int
    properties: Props


class OrderUpdate(_Body):
    node_ids: list[int]


class EdgeCreate(_Body):
    type: str
    source_id: int
    target_id: int
    properties: Props | None = None


class EdgeUpdate(_Body):
    properties: Props | None = None


class SequenceCreate(_Body):
    system_id: int
    name: str = Field(min_length=1, max_length=200)
    properties: Props | None = None


class SequenceUpdate(_Body):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    position: int | None = None
    properties: Props | None = None


class StepIn(_Body):
    node_id: int
    properties: Props | None = None


class StepsReplace(_Body):
    steps: list[StepIn]


class ComponentIn(_Body):
    child_id: int
    coefficient: float
    properties: Props | None = None


class LibraryItemCreate(_Body):
    key: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=200)
    properties: Props | None = None
    components: list[ComponentIn] | None = None
    source: str | None = None
    shared: bool = False


class LibraryItemUpdate(_Body):
    key: str | None = Field(default=None, min_length=1, max_length=100)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    properties: Props | None = None
    components: list[ComponentIn] | None = None
    source: str | None = None
