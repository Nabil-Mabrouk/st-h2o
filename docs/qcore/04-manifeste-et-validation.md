# qcore 4 — Manifeste, validation, unités et champs calculés

## 4.1 Rôle du manifeste

Le manifeste est défini **en Python**, avec les modèles pydantic de
`qcore/manifest.py` (A-03). C'est la source de vérité unique :

- le backend s'en sert pour valider toutes les écritures ;
- l'interface le reçoit par l'API pour générer ses formulaires ;
- `frontend/src/domain/qcore/types.ts` en est la transcription TypeScript.

## 4.2 Schéma

```python
I18nLabel = str | dict[Literal["fr", "en"], str]

class FieldBase(BaseModel):
    id: str                      # clé dans `properties`, snake_case
    label: I18nLabel
    help: I18nLabel | None = None
    required: bool = False       # exigé au calcul, pas à l'enregistrement
    summary: bool = False        # affiché sur la carte du nœud
    suggested: Any = None        # pré-remplissage proposé par l'interface,
                                 # JAMAIS appliqué par le backend

class QuantityField(FieldBase):   type: Literal["quantity"]; unit: str; min: float | None = 0; max: float | None = None
class NumberField(FieldBase):     type: Literal["number"];   min: float | None = None; max: float | None = None
class StringField(FieldBase):     type: Literal["string"];   max_length: int = 200
class BooleanField(FieldBase):    type: Literal["boolean"]
class SelectField(FieldBase):     type: Literal["select"];   options: list[Option]
class LibraryRefField(FieldBase): type: Literal["library_ref"]; library_id: str
class NodeRefField(FieldBase):    type: Literal["node_ref"]; node_types: list[str]
class CollectionField(FieldBase): type: Literal["collection"]; fields: list[FieldDefinition]; max_items: int = 50
class ComputedField(FieldBase):   type: Literal["computed"]; unit: str; function: str
                                  depends_on: list[str]; uses: list[str] = []
                                  overridable: bool = True; allow_ignore: bool = True   # §4.6

class FieldGroup(BaseModel):  id: str; label: I18nLabel; fields: list[FieldDefinition]

class NodeType(BaseModel):
    id: str; label: I18nLabel; description: I18nLabel | None
    icon: str; color: str
    in_system: bool              # True : le nœud appartient à un système
    groups: list[FieldGroup]

class EdgeType(BaseModel):
    id: str; label: I18nLabel; color: str
    source_types: list[str]; target_types: list[str]
    max_out_per_source: int | None = None
    groups: list[FieldGroup]

class SystemType(BaseModel):  id: str; label: I18nLabel; groups: list[FieldGroup]

class SequenceSchema(BaseModel):
    label: I18nLabel; step_label: I18nLabel
    step_node_types: list[str]
    groups: list[FieldGroup]; step_groups: list[FieldGroup]

class LibraryDefinition(BaseModel):
    id: str; label: I18nLabel
    kind: Literal["simple", "compound"]
    component_library: str | None = None
    key_label: I18nLabel; groups: list[FieldGroup]
    composition_groups: list[FieldGroup] = []

class TableView(BaseModel):       # vue « tableau de série », qcore 7.4
    id: str; label: I18nLabel
    node_types: list[str]; columns: list[str]   # identifiants de champs

class UIConfig(BaseModel):
    enabled_views: list[Literal["SYNOPTIC", "SEQUENCES", "TABLES", "LIBRARY", "RESULTS", "GRAPH"]]
    default_view: str
    tables: list[TableView] = []

class DomainManifest(BaseModel):
    id: str; version: str; name: I18nLabel
    ui: UIConfig
    project_groups: list[FieldGroup]
    system_types: list[SystemType]
    node_types: list[NodeType]; edge_types: list[EdgeType]
    sequence: SequenceSchema | None = None      # facultatif (témoin B)
    libraries: list[LibraryDefinition] = []
```

## 4.3 Cohérence du manifeste

`registry.register()` vérifie le manifeste et **refuse de démarrer** au
moindre défaut :

- identifiants uniques ;
- références de types existantes ;
- unités connues du registre (§4.5) ;
- options de `select` non vides ;
- pour chaque `ComputedField` : la fonction existe dans le domaine, et
  `depends_on` et `uses` désignent des champs existants (§4.6). Un champ
  calculé n'est permis que sur un type de nœud, jamais dans une collection ;
- les colonnes des `TableView` existent pour chacun des `node_types` de la
  vue.

## 4.4 Validation des propriétés

`qcore/validation.py` applique ces règles à chaque écriture d'une étude, d'un
système, d'un nœud, d'une liaison, d'une séquence, d'une étape ou d'un
élément de bibliothèque :

1. Une clé absente du manifeste est rejetée (422, avec le chemin du champ).
2. Le type de valeur est contrôlé :
   - nombre fini pour `quantity` et `number` ;
   - booléen, ou chaîne ;
   - option existante pour `select` ;
   - pour `computed`, voir le §4.6.
3. Les bornes `min` et `max` sont vérifiées. Une `quantity` est positive ou
   nulle par défaut.
4. `library_ref` : l'élément existe, appartient à la bonne bibliothèque et est
   visible de l'utilisateur.
5. `node_ref` : le nœud appartient à la même étude et son type est permis.
6. Liaison :
   - les deux extrémités sont dans la même étude ;
   - leurs types sont permis ;
   - `max_out_per_source` est respecté ;
   - une liaison ne relie pas un nœud à lui-même.
7. Étape : le nœud appartient au système de la séquence, et son type est dans
   `step_node_types`.
8. **Absent ≠ zéro** : une propriété absente n'est jamais remplacée par
   `suggested`.

`required` n'est pas vérifié à l'enregistrement, pour permettre de sauvegarder
une étude incomplète. Il l'est au lancement d'un run : un champ manquant
produit `MISSING_REQUIRED_FIELD` et le statut `incomplete` (qcore 5.5). Une
exigence conditionnelle, par exemple « tel champ est requis si tel autre
vaut X », relève du solveur du domaine.

## 4.5 Unités

- Chaque `quantity` et chaque `computed` déclare **une unité fixe**. La
  valeur est stockée dans cette unité et toujours affichée avec elle. Il n'y
  a pas de choix d'unité par l'utilisateur en V1.
- `qcore/units.py` tient le registre des unités : dimension et facteur vers
  l'unité canonique de la dimension.

  | Dimension | Unité canonique |
  |---|---|
  | longueur | m |
  | surface | m² |
  | volume | L |
  | temps | h |
  | masse | g |
  | quantité de matière | mol |
  | température | °C |
  | pression | kPa |
  | vitesse | m/s |
  | énergie | kJ |
  | puissance | kW |

  Les unités composées, comme L/h ou g/L, se décomposent sur ces
  dimensions.
- `units.convert(value, from_unit, to_unit)` lève une erreur entre
  dimensions incompatibles. Aucune conversion n'est silencieuse.

## 4.6 Champs calculés surchargeables

Une grandeur peut souvent se déduire d'autres champs par une corrélation,
mais une mesure doit pouvoir la remplacer. qcore fournit ce mécanisme ; le
domaine ne fournit que la fonction de calcul.

**Déclaration** : un `ComputedField` contient

- `function` : nom d'une fonction du domaine (`DomainDefinition.computed`,
  qcore 6.1) ;
- `depends_on` : champs **requis** pour calculer, sous la forme `champ` (même
  objet) ou `project.champ` ;
- `uses` : champs **facultatifs** que la fonction lit s'ils sont présents ;
- `overridable` : une valeur saisie peut remplacer le calcul ;
- `allow_ignore` : la grandeur peut être explicitement ignorée.

**Stockage** dans `properties[<id>]` :

| Contenu | Mode | Valeur résolue |
|---|---|---|
| absent, ou `{"mode": "computed"}` | calculé | résultat de la fonction |
| `{"mode": "entered", "value": 5.0}` | saisi | `value` (validée comme une `quantity`) |
| `{"mode": "ignored"}` | ignoré | 0, avec l'hypothèse `FIELD_IGNORED` |

Un champ calculé dont aucun mode n'est choisi **se calcule**. Ce n'est pas
une donnée inventée : c'est le sens même de la déclaration, et le mode est
toujours affiché (point à confirmer par un deuxième domaine, qcore 1.7).

**Contrat de la fonction** (pure) :

```python
def fn(ctx: ComputedContext) -> ComputedResult: ...

class ComputedContext:      # lecture seule
    node: NodeData          # le nœud et ses propriétés
    project: Mapping        # propriétés de l'étude
    model: ProjectModel     # l'étude entière, bibliothèque référencée comprise
    units: module units     # registre d'unités
    def get(field_id)       # « champ » (nœud) ou « project.champ » (étude)

class ComputedResult(BaseModel):
    value: float | None
    missing: list[str] = []          # données manquantes constatées par la fonction elle-même
    assumptions: list[str] = []      # codes d'hypothèse appliqués
    diagnostics: list[Diagnostic] = []   # avertissements et informations, jamais d'erreur
    inputs: dict = {}                # paramètres effectivement utilisés, constantes comprises
```

`missing` sert aux exigences **conditionnelles** que `depends_on` ne peut pas
exprimer (par exemple : tel champ n'est requis que pour telle option). La
valeur résolue est alors `None`. Les `diagnostics` sont émis sans `refs` :
qcore y ajoute la référence du champ. Une fonction qui renvoie une erreur
lève `ComputedFieldError`, car une donnée manquante passe par `missing`.

**Résolution** par `qcore/computed.py` :

1. On lit le mode.
2. En mode calculé, on vérifie que les `depends_on` sont présents. S'il en
   manque, le résultat est `value = None` avec `missing = [...]`, sans appeler
   la fonction.
3. Sinon, on appelle la fonction.
4. Le résultat est un `ResolvedValue(value, unit, origin, missing,
   assumptions, diagnostics, inputs)`.

Un stockage incompatible avec la déclaration (mode inconnu, valeur saisie
absente ou non numérique, saisie ou ignorance non permise) lève
`ComputedFieldError`. La validation des écritures (§4.4) l'empêche en amont,
avec une erreur 422.

Pour un solveur :

- `computed.require(model, node_id, field_id)` renvoie la valeur utilisable
  ou le diagnostic `MISSING_INPUT` ;
- `computed.unresolved_inputs(model)` renvoie un `MISSING_INPUT` pour chaque
  champ en mode calculé resté sans valeur ;
- `computed.resolved_notes(model)` renvoie les diagnostics des fonctions
  (avec la référence du champ) et les hypothèses, regroupées par code en un
  seul diagnostic `info` qui cite tous les champs concernés.

Cette résolution sert à deux endroits, avec **la même fonction** :

- `GET /projects/{pid}` renvoie les valeurs résolues de chaque nœud
  (`computed`), sans lancer de run ;
- le `ProjectModel` remis au solveur contient ces mêmes valeurs
  (`model.resolved(node_id, field_id)`).

La valeur affichée et la valeur calculée ne peuvent donc pas diverger.
L'interface ne recalcule jamais un champ calculé.
