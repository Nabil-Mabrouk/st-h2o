"""Registre des domaines (qcore 6.1).

Les domaines s'enregistrent depuis la racine de composition
(app/domain/routers.py), jamais depuis qcore.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping

from .computed import ComputedFunction
from .graph import ProjectModel
from .manifest import DomainManifest, ManifestError, check_manifest
from .results import RunResult


@dataclass(frozen=True)
class DomainDefinition:
    manifest: DomainManifest
    solver: Callable[[ProjectModel], RunResult]
    engine_version: str
    computed: Mapping[str, ComputedFunction] = field(default_factory=dict)
    lexicon: tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return self.manifest.id


class Registry:
    def __init__(self) -> None:
        self._domains: dict[str, DomainDefinition] = {}

    def register(self, defn: DomainDefinition) -> None:
        """Enregistre un domaine ; refuse un manifeste incohérent ou un doublon."""
        errors = check_manifest(defn.manifest, defn.computed.keys())
        if not defn.engine_version:
            errors.append("engine_version vide")
        if defn.id in self._domains and self._domains[defn.id] is not defn:
            errors.append(f"domaine déjà enregistré : {defn.id}")
        if errors:
            raise ManifestError(errors)
        self._domains[defn.id] = defn

    def get(self, domain_id: str) -> DomainDefinition:
        return self._domains[domain_id]

    def list(self) -> list[DomainManifest]:
        return [d.manifest for d in self._domains.values()]

    def definitions(self) -> list[DomainDefinition]:
        return list(self._domains.values())

    def clear(self) -> None:
        """Réservé aux tests."""
        self._domains.clear()


registry = Registry()
