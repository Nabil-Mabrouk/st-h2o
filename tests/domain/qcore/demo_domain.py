"""Domaine de démonstration propre aux tests de qcore (qcore 8.1).

Abstrait à dessein : des « postes » reliés par des « liaisons », une grandeur
conservée (débit) et une grandeur transportée (teneur). Il exerce le registre,
le manifeste, les champs calculés et les briques sans dépendre d'un domaine réel.
"""

from __future__ import annotations

from app.domain.qcore import results
from app.domain.qcore.balance import BFlow, solve_balance
from app.domain.qcore.computed import ComputedContext, ComputedResult, require
from app.domain.qcore.graph import ProjectModel
from app.domain.qcore.manifest import (
    BooleanField,
    ComputedField,
    DomainManifest,
    EdgeType,
    FieldGroup,
    NodeType,
    NumberField,
    QuantityField,
    SelectField,
    Option,
    SystemType,
    TableView,
    UIConfig,
)
from app.domain.qcore.registry import DomainDefinition
from app.domain.qcore.results import Ref, RunResult
from app.domain.qcore.transport import TFlow, solve_transport


def area(ctx: ComputedContext) -> ComputedResult:
    a, b = ctx.get("a"), ctx.get("b")
    return ComputedResult(value=a * b, inputs={"a": a, "b": b})


MANIFEST = DomainManifest(
    id="demo",
    version="0.1.0",
    name="Démonstration",
    ui=UIConfig(
        enabled_views=["SYNOPTIC", "TABLES", "RESULTS"],
        default_view="SYNOPTIC",
        tables=[TableView(id="sizes", label="Tailles", node_types=["STATION"], columns=["a", "b", "area"])],
    ),
    project_groups=[FieldGroup(id="g", label="Général", fields=[NumberField(id="scale", label="Échelle")])],
    system_types=[SystemType(id="CHAIN", label="Chaîne")],
    node_types=[
        NodeType(
            id="STATION",
            label="Poste",
            groups=[
                FieldGroup(
                    id="size",
                    label="Taille",
                    fields=[
                        NumberField(id="a", label="a"),
                        NumberField(id="b", label="b"),
                        ComputedField(id="area", label="Aire", unit="m²", function="area",
                                      depends_on=["a", "b"], uses=["project.scale"]),
                        NumberField(id="setpoint", label="Consigne"),
                        BooleanField(id="closed", label="Fermé"),
                    ],
                )
            ],
        ),
        NodeType(
            id="INLET",
            label="Entrée",
            in_system=False,
            groups=[FieldGroup(id="g", label="Entrée", fields=[NumberField(id="value", label="Teneur")])],
        ),
        NodeType(id="OUTLET", label="Sortie", in_system=False),
    ],
    edge_types=[
        EdgeType(
            id="LINK",
            label="Liaison",
            source_types=["INLET", "STATION"],
            target_types=["STATION", "OUTLET"],
            groups=[
                FieldGroup(
                    id="g",
                    label="Liaison",
                    fields=[
                        SelectField(id="mode", label="Mode",
                                    options=[Option(value="FIXED", label="Fixe"), Option(value="CLOSE", label="Fermeture")]),
                        QuantityField(id="rate", label="Débit", unit="L/h"),
                    ],
                )
            ],
        )
    ],
)


def solve(model: ProjectModel) -> RunResult:
    stations = [str(n.id) for n in model.nodes_of_type("STATION")]
    refs = {str(n.id): Ref(kind="node", id=n.id) for n in model.nodes}
    diags = []
    for n in model.nodes_of_type("STATION"):
        r = require(model, n.id, "area")
        if isinstance(r, results.Diagnostic):
            diags.append(r)
    flows = []
    for e in model.edges_of_type("LINK"):
        closing = e.properties.get("mode") == "CLOSE"
        flows.append(BFlow(id=str(e.id), src=str(e.source_id), dst=str(e.target_id),
                           rate=None if closing else e.properties["rate"],
                           closure_of=str(e.source_id) if closing else None,
                           ref=Ref(kind="edge", id=e.id)))
    if diags:
        return results.build_result(diags)
    bal = solve_balance(stations, flows, node_refs=refs)
    if not bal.ok:
        return results.build_result(bal.diagnostics, checks=bal.checks)
    fixed = {str(n.id): n.properties["value"] for n in model.nodes_of_type("INLET")}
    fixed.update({str(n.id): n.properties["setpoint"] for n in model.nodes_of_type("STATION")
                  if "setpoint" in n.properties})
    tr = solve_transport(stations, fixed, [TFlow(f.id, f.src, f.dst, bal.rates[f.id]) for f in flows],
                         node_refs=refs)
    return results.build_result(
        bal.diagnostics + tr.diagnostics,
        checks=bal.checks + tr.checks,
        results={"rates": bal.rates, "values": tr.values, "imbalance": tr.imbalance},
    )


# Lexique fictif : sert seulement à éprouver le détecteur de vocabulaire.
LEXICON = ("zorglub",)

DOMAIN = DomainDefinition(manifest=MANIFEST, solver=solve, engine_version="0.1.0",
                          computed={"area": area}, lexicon=LEXICON)
