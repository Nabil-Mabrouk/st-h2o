"""Lexique du domaine : termes interdits dans qcore (qcore 1.6, 8.3).

Doit rester identique au tableau « Lexique du domaine » de
docs/domaines/traitement-de-surface/README.md.
"""

LEXICON: tuple[str, ...] = (
    # Français
    "bac",
    "cuve",
    "bain",
    "rinçage",
    "gamme",
    "entraînement",
    "surverse",
    "évaporation",
    "vidange",
    "effluent",
    "réactif",
    "ion",
    "dissociation",
    "stœchiométrie",
    "traitement de surface",
    # Code et anglais
    "tank",
    "bath",
    "rinse",
    "drag",
    "drag_out",
    "overflow",
    "evaporation",
    "reagent",
    "surface_treatment",
    "PROCESS_BATH",
    "RINSE",
    "WATER_SOURCE",
    "PIECES_OUT",
)
