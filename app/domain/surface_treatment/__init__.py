"""Domaine traitement de surface (docs/domaines/traitement-de-surface/)."""

from app.domain.qcore.registry import DomainDefinition

from .evaporation import evaporation
from .lexicon import LEXICON
from .manifest import MANIFEST
from .solver import solve

ENGINE_VERSION = "0.1.0"

DOMAIN = DomainDefinition(
    manifest=MANIFEST,
    solver=solve,
    engine_version=ENGINE_VERSION,
    computed={"evaporation": evaporation},
    lexicon=LEXICON,
)
