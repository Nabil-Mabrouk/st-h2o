"""Chimie des bains : des consignes aux concentrations par espèce (§9.1)."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.qcore import results
from app.domain.qcore.graph import LibraryItemData, NodeData, ProjectModel
from app.domain.qcore.results import Diagnostic, Ref


@dataclass(frozen=True)
class Species:
    id: int
    key: str
    charge: int
    molar_mass: float
    conservative: bool


@dataclass(frozen=True)
class ProductContribution:
    """Ligne de composition qui apporte une espèce à partir d'un produit."""

    product_id: int
    product_key: str
    line: int
    product_molar_mass: float
    nu: float
    purity: float


@dataclass
class BathChemistry:
    setpoints: dict[int, float] = field(default_factory=dict)  # id d'espèce -> g/L
    # id d'espèce -> lignes qui l'apportent (produit), et lignes en g/L d'espèce
    product_lines: dict[int, list[ProductContribution]] = field(default_factory=dict)
    ion_lines: dict[int, int] = field(default_factory=dict)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    assumptions: list[Diagnostic] = field(default_factory=list)


def species_of(item: LibraryItemData) -> Species:
    p = item.properties
    return Species(id=item.id, key=item.key, charge=int(p.get("charge", 0)),
                   molar_mass=float(p["molar_mass"]), conservative=bool(p.get("conservative", True)))


def _item(model: ProjectModel, item_id, library: str) -> LibraryItemData | None:
    if not isinstance(item_id, int):
        return None
    try:
        item = model.library_item(item_id)
    except KeyError:
        return None
    return item if item.library_id == library else None


def bath_chemistry(model: ProjectModel, bath: NodeData) -> BathChemistry:
    out = BathChemistry()
    lines = bath.properties.get("components") or []
    skipped: set[int] = set()

    def invalid(i: int, why: str) -> None:
        out.diagnostics.append(results.error(
            "INVALID_COMPONENT", "incomplete",
            f"Bain {bath.name}, ligne {i + 1} de la composition : {why}.",
            [Ref(kind="node", id=bath.id, field="components")], line=i,
        ))

    def skip(sp: Species) -> None:
        if sp.id not in skipped:
            skipped.add(sp.id)
            out.diagnostics.append(results.warning(
                "NON_CONSERVATIVE_SPECIES_SKIPPED",
                f"Bain {bath.name} : {sp.key} n'est pas conservative et n'entre pas dans le bilan.",
                [Ref(kind="node", id=bath.id, field="components"), Ref(kind="library_item", id=sp.id)],
                species=sp.key,
            ))

    for i, line in enumerate(lines):
        basis, value = line.get("basis"), line.get("value")
        if basis is None:
            invalid(i, "base non renseignée")
            continue
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            invalid(i, "consigne non renseignée")
            continue
        value = float(value)

        if basis == "G_PER_L_ION":
            ion = _item(model, line.get("ion"), "ions")
            if ion is None:
                invalid(i, "la base « g d'espèce par L » exige une espèce")
                continue
            sp = species_of(ion)
            if not sp.conservative:
                skip(sp)
                continue
            out.setpoints[sp.id] = out.setpoints.get(sp.id, 0.0) + value
            out.ion_lines[sp.id] = out.ion_lines.get(sp.id, 0) + 1
            continue

        product = _item(model, line.get("product"), "products")
        if product is None:
            invalid(i, "une base produit exige un produit")
            continue
        props = product.properties
        purity = float(props["purity"])
        if basis == "ML_PER_L_PRODUCT":
            density = props.get("density")
            if density is None:
                out.diagnostics.append(results.error(
                    "MISSING_REQUIRED_FIELD", "incomplete",
                    f"Le produit {product.key} est dosé en mL/L : sa masse volumique est requise.",
                    [Ref(kind="library_item", id=product.id, field="density"),
                     Ref(kind="node", id=bath.id, field="components")],
                    field="density",
                ))
                continue
            active = value * float(density) * purity
        elif basis == "G_PER_L_PRODUCT":
            active = value * purity
        else:
            invalid(i, f"base inconnue {basis!r}")
            continue

        components = []
        for comp in product.components:
            ion = _item(model, comp.child_id, "ions")
            if ion is None:
                invalid(i, f"le produit {product.key} cite une espèce absente de la bibliothèque")
                break
            components.append((species_of(ion), float(comp.coefficient)))
        else:
            if not components:
                invalid(i, f"le produit {product.key} n'a aucune composition")
                continue
            m_p = props.get("molar_mass")
            if m_p is None:
                m_p = sum(nu * sp.molar_mass for sp, nu in components)
                out.assumptions.append(results.info(
                    "PRODUCT_MOLAR_MASS_FROM_IONS",
                    f"Masse molaire de {product.key} calculée à partir de sa composition : {m_p:.6g} g/mol.",
                    [Ref(kind="library_item", id=product.id, field="molar_mass")], molar_mass=m_p,
                ))
            m_p = float(m_p)
            for sp, nu in components:
                if not sp.conservative:
                    skip(sp)
                    continue
                c = active / m_p * nu * sp.molar_mass
                out.setpoints[sp.id] = out.setpoints.get(sp.id, 0.0) + c
                out.product_lines.setdefault(sp.id, []).append(ProductContribution(
                    product_id=product.id, product_key=product.key, line=i,
                    product_molar_mass=m_p, nu=nu, purity=purity,
                ))
    return out
