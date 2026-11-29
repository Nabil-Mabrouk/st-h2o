"""Manifeste de domaine (qcore 4.2) et vérification de sa cohérence (qcore 4.3)."""

from __future__ import annotations

from typing import Annotated, Any, Iterable, Literal, Union

from pydantic import BaseModel, Field

from . import units

I18nLabel = Union[str, dict[Literal["fr", "en"], str]]


class Option(BaseModel):
    value: str
    label: I18nLabel


class FieldBase(BaseModel):
    id: str
    label: I18nLabel
    help: I18nLabel | None = None
    required: bool = False
    summary: bool = False
    suggested: Any = None


class QuantityField(FieldBase):
    type: Literal["quantity"] = "quantity"
    unit: str
    min: float | None = 0
    max: float | None = None


class NumberField(FieldBase):
    type: Literal["number"] = "number"
    min: float | None = None
    max: float | None = None


class StringField(FieldBase):
    type: Literal["string"] = "string"
    max_length: int = 200


class BooleanField(FieldBase):
    type: Literal["boolean"] = "boolean"


class SelectField(FieldBase):
    type: Literal["select"] = "select"
    options: list[Option]


class LibraryRefField(FieldBase):
    type: Literal["library_ref"] = "library_ref"
    library_id: str


class NodeRefField(FieldBase):
    type: Literal["node_ref"] = "node_ref"
    node_types: list[str]


class CollectionField(FieldBase):
    type: Literal["collection"] = "collection"
    fields: list["FieldDefinition"]
    max_items: int = 50


class ComputedField(FieldBase):
    """Champ calculé surchargeable (qcore 4.6)."""

    type: Literal["computed"] = "computed"
    unit: str
    function: str
    depends_on: list[str] = Field(default_factory=list)
    uses: list[str] = Field(default_factory=list)
    overridable: bool = True
    allow_ignore: bool = True
    min: float | None = 0  # borne de la valeur saisie


FieldDefinition = Annotated[
    Union[
        QuantityField,
        NumberField,
        StringField,
        BooleanField,
        SelectField,
        LibraryRefField,
        NodeRefField,
        CollectionField,
        ComputedField,
    ],
    Field(discriminator="type"),
]
CollectionField.model_rebuild()


class FieldGroup(BaseModel):
    id: str
    label: I18nLabel
    fields: list[FieldDefinition]


class NodeType(BaseModel):
    id: str
    label: I18nLabel
    description: I18nLabel | None = None
    icon: str = "box"
    color: str = "slate"
    in_system: bool = True
    groups: list[FieldGroup] = Field(default_factory=list)


class EdgeType(BaseModel):
    id: str
    label: I18nLabel
    color: str = "slate"
    source_types: list[str]
    target_types: list[str]
    max_out_per_source: int | None = None
    groups: list[FieldGroup] = Field(default_factory=list)


class SystemType(BaseModel):
    id: str
    label: I18nLabel
    groups: list[FieldGroup] = Field(default_factory=list)


class SequenceSchema(BaseModel):
    label: I18nLabel
    step_label: I18nLabel
    step_node_types: list[str]
    groups: list[FieldGroup] = Field(default_factory=list)
    step_groups: list[FieldGroup] = Field(default_factory=list)


class LibraryDefinition(BaseModel):
    id: str
    label: I18nLabel
    kind: Literal["simple", "compound"]
    component_library: str | None = None
    key_label: I18nLabel
    groups: list[FieldGroup] = Field(default_factory=list)
    composition_groups: list[FieldGroup] = Field(default_factory=list)


ViewId = Literal["SYNOPTIC", "SEQUENCES", "TABLES", "LIBRARY", "RESULTS", "GRAPH"]


class TableView(BaseModel):
    id: str
    label: I18nLabel
    node_types: list[str]
    columns: list[str]


class UIConfig(BaseModel):
    enabled_views: list[ViewId]
    default_view: ViewId
    tables: list[TableView] = Field(default_factory=list)


class DomainManifest(BaseModel):
    id: str
    version: str
    name: I18nLabel
    ui: UIConfig
    project_groups: list[FieldGroup] = Field(default_factory=list)
    system_types: list[SystemType] = Field(default_factory=list)
    node_types: list[NodeType] = Field(default_factory=list)
    edge_types: list[EdgeType] = Field(default_factory=list)
    sequence: SequenceSchema | None = None
    libraries: list[LibraryDefinition] = Field(default_factory=list)

    # --- Accès ----------------------------------------------------------
    def node_type(self, type_id: str) -> NodeType:
        for t in self.node_types:
            if t.id == type_id:
                return t
        raise KeyError(type_id)

    def edge_type(self, type_id: str) -> EdgeType:
        for t in self.edge_types:
            if t.id == type_id:
                return t
        raise KeyError(type_id)


def iter_fields(groups: Iterable[FieldGroup]) -> Iterable[FieldDefinition]:
    """Champs de premier niveau d'une liste de groupes."""
    for g in groups:
        yield from g.fields


def fields_by_id(groups: Iterable[FieldGroup]) -> dict[str, FieldDefinition]:
    return {f.id: f for f in iter_fields(groups)}


class ManifestError(ValueError):
    def __init__(self, errors: list[str]):
        super().__init__("Manifeste invalide :\n- " + "\n- ".join(errors))
        self.errors = errors


def check_manifest(manifest: DomainManifest, computed_functions: Iterable[str] = ()) -> list[str]:
    """Liste des incohérences du manifeste (vide si cohérent)."""
    errors: list[str] = []
    functions = set(computed_functions)

    def unique(kind: str, ids: list[str]) -> None:
        seen: set[str] = set()
        for i in ids:
            if i in seen:
                errors.append(f"{kind} en double : {i}")
            seen.add(i)

    node_ids = [t.id for t in manifest.node_types]
    unique("type de nœud", node_ids)
    unique("type de liaison", [t.id for t in manifest.edge_types])
    unique("type de système", [t.id for t in manifest.system_types])
    unique("bibliothèque", [lib.id for lib in manifest.libraries])
    library_ids = {lib.id for lib in manifest.libraries}
    node_set = set(node_ids)
    project_fields = fields_by_id(manifest.project_groups)

    def check_fields(where: str, groups: list[FieldGroup], *, allow_computed: bool) -> None:
        unique(f"groupe ({where})", [g.id for g in groups])
        local = fields_by_id(groups)
        unique(f"champ ({where})", [f.id for f in iter_fields(groups)])
        for f in iter_fields(groups):
            check_field(where, f, local, allow_computed=allow_computed)

    def check_field(where: str, f: Any, local: dict[str, Any], *, allow_computed: bool) -> None:
        here = f"{where}.{f.id}"
        if f.type in ("quantity", "computed") and not units.is_known(f.unit):
            errors.append(f"{here} : unité inconnue {f.unit!r}")
        if f.type == "select" and not f.options:
            errors.append(f"{here} : select sans option")
        if f.type == "library_ref" and f.library_id not in library_ids:
            errors.append(f"{here} : bibliothèque inconnue {f.library_id!r}")
        if f.type == "node_ref":
            for t in f.node_types:
                if t not in node_set:
                    errors.append(f"{here} : type de nœud inconnu {t!r}")
        if f.type == "collection":
            unique(f"champ ({here})", [c.id for c in f.fields])
            for c in f.fields:
                if c.type == "computed":
                    errors.append(f"{here}.{c.id} : champ calculé interdit dans une collection")
                else:
                    check_field(here, c, {}, allow_computed=False)
        if f.type == "computed":
            if not allow_computed:
                errors.append(f"{here} : champ calculé permis seulement sur un type de nœud")
            if f.function not in functions:
                errors.append(f"{here} : fonction de calcul inconnue {f.function!r}")
            for dep in [*f.depends_on, *f.uses]:
                if dep.startswith("project."):
                    if dep.removeprefix("project.") not in project_fields:
                        errors.append(f"{here} : dépendance inconnue {dep!r}")
                elif dep not in local or dep == f.id:
                    errors.append(f"{here} : dépendance inconnue {dep!r}")

    check_fields("project", manifest.project_groups, allow_computed=False)
    for st in manifest.system_types:
        check_fields(f"system:{st.id}", st.groups, allow_computed=False)
    for nt in manifest.node_types:
        check_fields(f"node:{nt.id}", nt.groups, allow_computed=True)
    for et in manifest.edge_types:
        check_fields(f"edge:{et.id}", et.groups, allow_computed=False)
        for t in [*et.source_types, *et.target_types]:
            if t not in node_set:
                errors.append(f"edge:{et.id} : type de nœud inconnu {t!r}")
    if manifest.sequence is not None:
        seq = manifest.sequence
        check_fields("sequence", seq.groups, allow_computed=False)
        check_fields("step", seq.step_groups, allow_computed=False)
        for t in seq.step_node_types:
            if t not in node_set:
                errors.append(f"sequence : type de nœud inconnu {t!r}")
    for lib in manifest.libraries:
        check_fields(f"library:{lib.id}", lib.groups, allow_computed=False)
        check_fields(f"composition:{lib.id}", lib.composition_groups, allow_computed=False)
        if lib.kind == "compound" and lib.component_library not in library_ids:
            errors.append(f"library:{lib.id} : bibliothèque de composants inconnue {lib.component_library!r}")

    ui = manifest.ui
    if ui.default_view not in ui.enabled_views:
        errors.append(f"ui : vue par défaut {ui.default_view!r} non activée")
    if "SEQUENCES" in ui.enabled_views and manifest.sequence is None:
        errors.append("ui : vue SEQUENCES activée sans schéma de séquence")
    if ui.tables and "TABLES" not in ui.enabled_views:
        errors.append("ui : tableaux déclarés sans la vue TABLES")
    unique("tableau", [t.id for t in ui.tables])
    for table in ui.tables:
        for t in table.node_types:
            if t not in node_set:
                errors.append(f"tableau {table.id} : type de nœud inconnu {t!r}")
                continue
            available = fields_by_id(manifest.node_type(t).groups)
            for col in table.columns:
                if col not in available:
                    errors.append(f"tableau {table.id} : colonne {col!r} absente du type {t}")
    return errors
