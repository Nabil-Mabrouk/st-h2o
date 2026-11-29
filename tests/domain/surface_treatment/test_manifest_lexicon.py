"""Manifeste accepté par le registre ; lexique fidèle à la documentation (§11.1)."""

import re
from pathlib import Path

from app.domain.qcore.manifest import check_manifest
from app.domain.qcore.registry import Registry
from app.domain.surface_treatment import DOMAIN
from app.domain.surface_treatment.lexicon import LEXICON

README = Path(__file__).resolve().parents[3] / "docs" / "domaines" / "traitement-de-surface" / "README.md"

# Mots courants de la langue ou du code : un lexique ne doit pas les contenir (qcore 8.3).
COMMON_WORDS = {"valeur", "flux", "nœud", "débit", "eau", "niveau", "source", "réseau", "pièce", "étape",
                "value", "flow", "node", "level", "source", "network", "step", "dump", "load", "data"}


def test_manifest_registers():
    assert check_manifest(DOMAIN.manifest, DOMAIN.computed.keys()) == []
    Registry().register(DOMAIN)


def test_evaporation_is_an_overridable_computed_field_on_every_tank():
    for t in ("PROCESS_BATH", "RINSE"):
        fields = {f.id: f for g in DOMAIN.manifest.node_type(t).groups for f in g.fields}
        evap = fields["evaporation"]
        assert evap.type == "computed" and evap.overridable and evap.allow_ignore and evap.unit == "L/h"
    bath = {f.id: f for g in DOMAIN.manifest.node_type("PROCESS_BATH").groups for f in g.fields}
    rinse = {f.id: f for g in DOMAIN.manifest.node_type("RINSE").groups for f in g.fields}
    assert "temperature" in bath["evaporation"].depends_on
    assert "temperature" not in rinse["evaporation"].depends_on and "temperature" in rinse["evaporation"].uses


def test_lexicon_is_not_empty_and_has_no_common_word():
    assert LEXICON
    assert not COMMON_WORDS & {t.lower() for t in LEXICON}


def test_lexicon_matches_documentation_table():
    text = README.read_text(encoding="utf-8")
    section = text.split("## Lexique du domaine", 1)[1].split("\n## ", 1)[0]
    row = next(line for line in section.splitlines() if line.startswith("| bac"))
    cells = [c for c in row.strip("|").split("|")]
    documented = {t.strip().strip("`") for c in cells for t in c.split(",") if t.strip()}
    assert documented == set(LEXICON), (documented ^ set(LEXICON))


def test_no_lexicon_term_is_a_substring_trap():
    # Les termes sont cherchés en mot entier : aucun ne doit contenir d'espace en bord.
    assert all(t == t.strip() and not re.search(r"\s{2,}", t) for t in LEXICON)
