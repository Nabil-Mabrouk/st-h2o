"""Manifeste du domaine traitement de surface (chapitre 8)."""

from __future__ import annotations

from app.domain.qcore.manifest import (
    BooleanField,
    CollectionField,
    ComputedField,
    DomainManifest,
    EdgeType,
    FieldGroup,
    LibraryDefinition,
    LibraryRefField,
    NodeType,
    NumberField,
    Option,
    QuantityField,
    SelectField,
    SequenceSchema,
    StringField,
    SystemType,
    TableView,
    UIConfig,
)

TANK_TYPES = ("PROCESS_BATH", "RINSE")

VENTILATION_OPTIONS = [
    Option(value="NONE", label={"fr": "Aucune", "en": "None"}),
    Option(value="LATERAL_EXHAUST", label={"fr": "Aspiration latérale", "en": "Lateral exhaust"}),
    Option(value="PUSH_PULL", label={"fr": "Soufflage-aspiration", "en": "Push-pull"}),
    Option(value="CUSTOM", label={"fr": "Vitesse d'air saisie", "en": "Custom air velocity"}),
]

LEVEL_CONTROL = SelectField(
    id="level_control",
    label={"fr": "Régulation de niveau", "en": "Level control"},
    required=True,
    options=[
        Option(value="MAKEUP_AUTO", label={"fr": "Appoint régulé", "en": "Automatic make-up"}),
        Option(value="OVERFLOW", label={"fr": "Surverse", "en": "Overflow"}),
    ],
)

FLOW_MODE = SelectField(
    id="mode",
    label={"fr": "Mode", "en": "Mode"},
    required=True,
    options=[
        Option(value="FIXED", label={"fr": "Débit fixé", "en": "Fixed flow"}),
        Option(value="AUTO", label={"fr": "Régulé (calculé)", "en": "Automatic (computed)"}),
    ],
)


def _general_group(*, temperature_help: str | None = None) -> FieldGroup:
    return FieldGroup(
        id="general",
        label={"fr": "Général", "en": "General"},
        fields=[
            QuantityField(id="volume", label={"fr": "Volume utile", "en": "Working volume"}, unit="L"),
            QuantityField(id="length", label={"fr": "Longueur", "en": "Length"}, unit="mm", summary=True),
            QuantityField(id="width", label={"fr": "Largeur", "en": "Width"}, unit="mm", summary=True),
            QuantityField(id="temperature", label={"fr": "Température", "en": "Temperature"}, unit="°C",
                          min=-20, help=temperature_help),
        ],
    )


def _evaporation_group(*, rinse: bool) -> FieldGroup:
    depends = ["length", "width", "project.ambient_temperature", "project.ambient_relative_humidity"]
    uses = ["ventilation", "air_velocity", "agitation", "cover", "water_activity",
            "project.default_ventilation", "project.evaporation_calibration"]
    if rinse:
        uses = ["temperature", *uses]
    else:
        depends = ["length", "width", "temperature", *depends[2:]]
    return FieldGroup(
        id="evaporation_group",
        label={"fr": "Évaporation", "en": "Evaporation"},
        fields=[
            ComputedField(id="evaporation", label={"fr": "Évaporation", "en": "Evaporation"}, unit="L/h",
                          function="evaporation", depends_on=depends, uses=uses, summary=True),
            SelectField(id="ventilation", label={"fr": "Ventilation", "en": "Ventilation"},
                        options=VENTILATION_OPTIONS),
            QuantityField(id="air_velocity", label={"fr": "Vitesse d'air", "en": "Air velocity"}, unit="m/s"),
            SelectField(id="agitation", label={"fr": "Agitation", "en": "Agitation"}, options=[
                Option(value="NONE", label={"fr": "Aucune", "en": "None"}),
                Option(value="AIR", label={"fr": "Air", "en": "Air"}),
                Option(value="MECHANICAL", label={"fr": "Mécanique", "en": "Mechanical"}),
            ]),
            BooleanField(id="cover", label={"fr": "Couvercle", "en": "Cover"}),
            NumberField(id="water_activity", label={"fr": "Activité de l'eau", "en": "Water activity"},
                        min=0, max=1),
            QuantityField(id="heated_hours_per_year", label={"fr": "Heures chauffées par an",
                                                             "en": "Heated hours per year"}, unit="h/an"),
        ],
    )


COMPONENT = CollectionField(
    id="components",
    label={"fr": "Composition", "en": "Composition"},
    required=True,
    fields=[
        LibraryRefField(id="product", label={"fr": "Produit", "en": "Product"}, library_id="products"),
        LibraryRefField(id="ion", label={"fr": "Espèce", "en": "Species"}, library_id="ions"),
        NumberField(id="value", label={"fr": "Consigne", "en": "Setpoint"}, min=0),
        SelectField(id="basis", label={"fr": "Base", "en": "Basis"}, options=[
            Option(value="G_PER_L_PRODUCT", label={"fr": "g de produit / L", "en": "g product / L"}),
            Option(value="ML_PER_L_PRODUCT", label={"fr": "mL de produit / L", "en": "mL product / L"}),
            Option(value="G_PER_L_ION", label={"fr": "g d'espèce / L", "en": "g species / L"}),
        ]),
    ],
)

NODE_TYPES = [
    NodeType(
        id="PROCESS_BATH",
        label={"fr": "Bain de traitement", "en": "Process bath"},
        icon="flask",
        color="amber",
        groups=[
            _general_group(),
            FieldGroup(id="level", label={"fr": "Niveau", "en": "Level"},
                       fields=[LEVEL_CONTROL.model_copy(update={"suggested": "MAKEUP_AUTO"})]),
            _evaporation_group(rinse=False),
            FieldGroup(id="composition", label={"fr": "Composition", "en": "Composition"}, fields=[COMPONENT]),
        ],
    ),
    NodeType(
        id="RINSE",
        label={"fr": "Rinçage", "en": "Rinse"},
        icon="droplets",
        color="sky",
        groups=[
            _general_group(temperature_help="Absente : température ambiante."),
            FieldGroup(id="level", label={"fr": "Niveau", "en": "Level"},
                       fields=[LEVEL_CONTROL.model_copy(update={"suggested": "OVERFLOW"})]),
            _evaporation_group(rinse=True),
        ],
    ),
    NodeType(
        id="WATER_SOURCE",
        label={"fr": "Eau d'appoint", "en": "Make-up water"},
        icon="faucet",
        color="blue",
        in_system=False,
        groups=[FieldGroup(id="quality", label={"fr": "Qualité", "en": "Quality"}, fields=[
            CollectionField(id="quality", label={"fr": "Teneurs", "en": "Contents"}, fields=[
                LibraryRefField(id="ion", label={"fr": "Espèce", "en": "Species"}, library_id="ions"),
                QuantityField(id="concentration", label={"fr": "Concentration", "en": "Concentration"},
                              unit="g/L"),
            ]),
        ])],
    ),
    NodeType(
        id="NETWORK",
        label={"fr": "Réseau d'effluents", "en": "Effluent network"},
        icon="pipe",
        color="stone",
        in_system=False,
        groups=[FieldGroup(id="general", label={"fr": "Général", "en": "General"}, fields=[
            SelectField(id="category", label={"fr": "Catégorie", "en": "Category"}, required=True, options=[
                Option(value="PHYSICO_CHEMICAL", label={"fr": "Physico-chimique", "en": "Physico-chemical"}),
                Option(value="CONCENTRATES", label={"fr": "Concentrés", "en": "Concentrates"}),
                Option(value="EVAPORATOR", label={"fr": "Évaporateur", "en": "Evaporator"}),
                Option(value="INTERNAL_RECYCLING", label={"fr": "Recyclage interne", "en": "Internal recycling"}),
                Option(value="OTHER", label={"fr": "Autre", "en": "Other"}),
            ]),
        ])],
    ),
]

_FLOW_FIELDS = FieldGroup(id="flow", label={"fr": "Débit", "en": "Flow"}, fields=[
    FLOW_MODE,
    QuantityField(id="flow", label={"fr": "Débit", "en": "Flow"}, unit="L/h"),
])

EDGE_TYPES = [
    EdgeType(id="MAKEUP", label={"fr": "Appoint d'eau", "en": "Water make-up"}, color="blue",
             source_types=["WATER_SOURCE"], target_types=list(TANK_TYPES), groups=[_FLOW_FIELDS]),
    EdgeType(id="OVERFLOW", label={"fr": "Surverse ou cascade", "en": "Overflow or cascade"}, color="sky",
             source_types=list(TANK_TYPES), target_types=[*TANK_TYPES, "NETWORK"], max_out_per_source=1),
    EdgeType(id="TRANSFER", label={"fr": "Pompage", "en": "Transfer"}, color="violet",
             source_types=list(TANK_TYPES), target_types=[*TANK_TYPES, "NETWORK"], groups=[_FLOW_FIELDS]),
    EdgeType(id="DUMP", label={"fr": "Vidange périodique", "en": "Periodic dump"}, color="stone",
             source_types=list(TANK_TYPES), target_types=["NETWORK"], max_out_per_source=1,
             groups=[FieldGroup(id="dump", label={"fr": "Vidange", "en": "Dump"}, fields=[
                 QuantityField(id="frequency", label={"fr": "Fréquence", "en": "Frequency"}, unit="/an",
                               required=True),
                 NumberField(id="volume_fraction", label={"fr": "Fraction du volume", "en": "Volume fraction"},
                             min=0, max=1, required=True),
             ])]),
]

PROJECT_GROUPS = [
    FieldGroup(id="general", label={"fr": "Général", "en": "General"}, fields=[
        QuantityField(id="operating_hours_per_year", label={"fr": "Heures de production par an",
                                                            "en": "Operating hours per year"}, unit="h/an"),
        CollectionField(id="tracked_species", label={"fr": "Espèces suivies", "en": "Tracked species"}, fields=[
            LibraryRefField(id="ion", label={"fr": "Espèce", "en": "Species"}, library_id="ions"),
        ]),
    ]),
    FieldGroup(id="workshop", label={"fr": "Atelier", "en": "Workshop"}, fields=[
        QuantityField(id="ambient_temperature", label={"fr": "Température ambiante", "en": "Ambient temperature"},
                      unit="°C", min=-20),
        NumberField(id="ambient_relative_humidity", label={"fr": "Humidité relative", "en": "Relative humidity"},
                    min=0, max=1),
        SelectField(id="default_ventilation", label={"fr": "Ventilation par défaut", "en": "Default ventilation"},
                    options=VENTILATION_OPTIONS),
        NumberField(id="evaporation_calibration", label={"fr": "Calage de l'évaporation",
                                                         "en": "Evaporation calibration"}, min=0),
    ]),
]

SEQUENCE = SequenceSchema(
    label={"fr": "Gamme", "en": "Process route"},
    step_label={"fr": "Étape", "en": "Step"},
    step_node_types=list(TANK_TYPES),
    groups=[FieldGroup(id="route", label={"fr": "Gamme", "en": "Route"}, fields=[
        QuantityField(id="production_rate", label={"fr": "Cadence", "en": "Production rate"}, unit="m²/h",
                      required=True),
        QuantityField(id="drag_out", label={"fr": "Entraînement", "en": "Drag-out"}, unit="L/m²", required=True),
    ])],
    step_groups=[FieldGroup(id="step", label={"fr": "Étape", "en": "Step"}, fields=[
        QuantityField(id="drag_out_override", label={"fr": "Entraînement en sortie", "en": "Drag-out override"},
                      unit="L/m²"),
        QuantityField(id="dwell_time", label={"fr": "Temps de séjour", "en": "Dwell time"}, unit="s"),
    ])],
)

LIBRARIES = [
    LibraryDefinition(id="ions", label={"fr": "Espèces", "en": "Species"}, kind="simple",
                      key_label={"fr": "Symbole", "en": "Symbol"},
                      groups=[FieldGroup(id="props", label={"fr": "Propriétés", "en": "Properties"}, fields=[
                          NumberField(id="charge", label={"fr": "Charge", "en": "Charge"}, required=True),
                          QuantityField(id="molar_mass", label={"fr": "Masse molaire", "en": "Molar mass"},
                                        unit="g/mol", required=True),
                          BooleanField(id="conservative", label={"fr": "Conservative", "en": "Conservative"}),
                      ])]),
    LibraryDefinition(id="products", label={"fr": "Produits", "en": "Products"}, kind="compound",
                      component_library="ions", key_label={"fr": "Code", "en": "Code"},
                      groups=[FieldGroup(id="props", label={"fr": "Propriétés", "en": "Properties"}, fields=[
                          StringField(id="supplier", label={"fr": "Fournisseur", "en": "Supplier"}),
                          StringField(id="sds_reference", label={"fr": "Référence FDS", "en": "SDS reference"}),
                          QuantityField(id="density", label={"fr": "Masse volumique", "en": "Density"}, unit="kg/L"),
                          NumberField(id="purity", label={"fr": "Pureté (fraction massique)", "en": "Purity"},
                                      min=0, max=1, required=True),
                          QuantityField(id="molar_mass", label={"fr": "Masse molaire", "en": "Molar mass"},
                                        unit="g/mol"),
                      ])]),
]

MANIFEST = DomainManifest(
    id="surface_treatment",
    version="1.0.0",
    name={"fr": "Traitement de surface", "en": "Surface treatment"},
    ui=UIConfig(
        enabled_views=["SYNOPTIC", "SEQUENCES", "TABLES", "LIBRARY", "RESULTS"],
        default_view="SYNOPTIC",
        tables=[TableView(
            id="evaporation", label={"fr": "Évaporation des cuves", "en": "Tank evaporation"},
            node_types=list(TANK_TYPES),
            columns=["length", "width", "temperature", "ventilation", "agitation", "cover", "evaporation"],
        )],
    ),
    project_groups=PROJECT_GROUPS,
    system_types=[SystemType(id="LINE", label={"fr": "Ligne", "en": "Line"})],
    node_types=NODE_TYPES,
    edge_types=EDGE_TYPES,
    sequence=SEQUENCE,
    libraries=LIBRARIES,
)
