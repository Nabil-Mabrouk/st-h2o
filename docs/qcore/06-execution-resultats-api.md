# qcore 6 — Exécution, résultats et API

## 6.1 Registre de domaines

```python
@dataclass(frozen=True)
class DomainDefinition:
    manifest: DomainManifest
    solver: Callable[[ProjectModel], RunResult]
    engine_version: str                                   # à incrémenter à chaque changement de calcul
    computed: dict[str, Callable[[ComputedContext], ComputedResult]] = field(default_factory=dict)
    lexicon: list[str] = field(default_factory=list)      # qcore 1.6

registry.register(defn)      # appelé par app/domain/routers.py ; vérifie le manifeste (qcore 4.3)
registry.get(domain_id) -> DomainDefinition
registry.list() -> list[DomainManifest]
```

## 6.2 `ProjectModel`

`qcore/graph.py` construit une copie en mémoire, immuable et sérialisable,
de l'étude :

- propriétés de l'étude, systèmes, nœuds, liaisons, séquences et étapes
  ordonnées ;
- éléments de bibliothèque **référencés**, avec leurs compositions ;
- valeurs résolues de tous les champs calculés (`resolved`).

`service.load_model()` la construit. Le solveur n'accède à rien d'autre.

## 6.3 `RunResult`

```python
class Ref(BaseModel):        kind: Literal["project","system","node","edge","sequence","step","library_item"]; id: int; field: str | None = None
class Diagnostic(BaseModel): code: str; severity: Literal["info","warning","error"]; message: str; refs: list[Ref] = []; data: dict = {}
                             blocks: Literal["incomplete","inconsistent","no_solution","error"] | None = None  # statut imposé par une erreur
class Check(BaseModel):      name: str; value: float; tolerance: float; passed: bool; refs: list[Ref] = []

class RunResult(BaseModel):
    status: Literal["ok", "warning", "incomplete", "inconsistent", "no_solution", "error"]
    diagnostics: list[Diagnostic]
    assumptions: list[Diagnostic]    # hypothèses appliquées, toujours affichées
    checks: list[Check]
    results: dict | None             # propre au domaine ; None sauf ok/warning
    meta: dict                       # engine_version, domain_version, input_hash, revision, duration_ms
```

| Situation | `status` | `results` |
|---|---|---|
| Calcul valide | `ok` | présent |
| Avertissements | `warning` | présent |
| Entrées incomplètes | `incomplete` | `None` |
| Incohérence de référence ou de bilan | `inconsistent` | `None` |
| Pas de solution, problème numérique | `no_solution` | `None` |
| Exception non prévue | `error` : message générique, trace dans les logs | `None` |
| Résultat périmé | `is_current = false`, calculé à la lecture | inchangé |

Le statut se déduit du champ `blocks` des erreurs (`results.aggregate_status`).
L'ordre de priorité est `incomplete` > `inconsistent` > `no_solution` >
`error` > `warning` > `ok`. Une erreur sans `blocks` compte comme `error`. Un statut sans résultat n'expose **aucune** valeur
numérique, et un échec n'est jamais converti en zéro. Une hypothèse seule ne
dégrade pas le statut.

## 6.4 Exécution et péremption

`POST /api/qcore/projects/{id}/runs` :

1. `service.load_model()` construit le `ProjectModel`.
2. `execution.execute(defn, model)` :
   - résout les champs calculés (`resolve_all`) ;
   - vérifie les champs `required` (`check_required`, `MISSING_REQUIRED_FIELD`).
     Une collection requise doit contenir au moins un élément ;
   - signale les champs calculés incalculables (`unresolved_inputs`,
     `MISSING_INPUT`) ;
   - si l'une de ces lacunes existe, renvoie `incomplete` avec **toutes** les
     lacunes, sans appeler le solveur ; sinon appelle le solveur et ajoute
     `engine_version` à `meta`.

   Cette fonction ne touche pas la base : les tests d'un domaine passent par
   elle, et le service l'appellera tel quel.
3. `input_hash` = SHA-256 du JSON canonique du `ProjectModel` (clés triées,
   flottants en `repr`) concaténé à `engine_version`.
4. Le solveur s'exécute de façon **synchrone** dans le backend, avec une
   limite de 500 nœuds par étude (sinon 422).
5. Le run est enregistré avec `inputs`, `result`, `revision`, `input_hash` et
   `duration_ms`. Il n'est plus jamais modifié.

Un run est **courant** si son `input_hash` est égal au hash recalculé de
l'étude actuelle. La modification d'un élément de bibliothèque utilisé, ou de
la version du moteur, rend donc un run périmé, même si l'étude elle-même n'a
pas changé.

## 6.5 API REST

Toutes les routes sont sous `/api/qcore` et exigent `get_current_user`. Elles
sont déclarées dans `qcore/api.py` (`qcore_router`).

| Méthode et chemin | Effet |
|---|---|
| `GET /domains` · `GET /domains/{d}/manifest` | Domaines enregistrés · manifeste complet |
| `GET /projects` · `POST /projects` | Études de l'utilisateur · création (`domain_id`, `name`) |
| `GET /projects/{pid}` | Étude complète : propriétés, systèmes, nœuds avec leurs champs calculés résolus (`computed`), liaisons, séquences et étapes, dernier run et `is_current` |
| `PATCH`/`DELETE /projects/{pid}` | Modification · suppression en cascade |
| `POST /projects/{pid}/systems` · `PATCH`/`DELETE …/systems/{sid}` | Systèmes |
| `POST /projects/{pid}/nodes` · `PATCH`/`DELETE …/nodes/{nid}` | Nœuds |
| `PATCH /projects/{pid}/nodes` | Modification groupée : `[{id, properties}]` appliqué en une transaction et une révision (vue tableau, qcore 7.4) |
| `PUT /projects/{pid}/systems/{sid}/order` | Ordre des nœuds d'un système ; ne touche à aucune séquence |
| `POST /projects/{pid}/edges` · `PATCH`/`DELETE …/edges/{eid}` | Liaisons |
| `POST /projects/{pid}/sequences` · `PATCH`/`DELETE …/sequences/{qid}` | Séquences |
| `PUT /projects/{pid}/sequences/{qid}/steps` | Remplace la liste ordonnée des étapes |
| `POST /projects/{pid}/runs` | Lance un calcul |
| `GET /projects/{pid}/runs` · `GET …/runs/{rid}` | Historique résumé · run complet |
| `GET /domains/{d}/libraries/{lib}/items` | Éléments partagés et personnels, avec leurs compositions |
| `POST /domains/{d}/libraries/{lib}/items` | Élément personnel ; `shared: true` exige `require_admin` |
| `PATCH`/`DELETE /library-items/{iid}` | Propriétaire, ou administrateur pour un élément partagé |

Conventions :

- Toute écriture sur une étude accepte `?expected_revision=N` et renvoie la
  nouvelle `revision` dans sa réponse.
- `POST /projects` et `PATCH /projects/{pid}` renvoient l'étude complète,
  comme `GET /projects/{pid}`, qui contient aussi `input_hash` (empreinte
  actuelle) et `last_run` (résumé, avec `is_current`).
- Un nœud renvoyé contient `computed` : `{champ: ResolvedValue}` (qcore 4.6).
- Un run renvoyé contient son résumé (`id`, `status`, `revision`,
  `engine_version`, `input_hash`, `duration_ms`, `is_current`), `result` (le
  `RunResult`, dont `meta` porte `engine_version`, `domain_version`,
  `input_hash`, `revision`, `duration_ms`) et `inputs` (le `ProjectModel`
  figé, champs calculés résolus). La liste des runs ne renvoie que les
  résumés.
- Une exception du solveur donne un run `error` (`ENGINE_ERROR`), jamais une
  réponse 500.
- Un élément de bibliothèque renvoyé : `id`, `key`, `name`, `shared`,
  `properties`, `source`, `components = [{child_id, coefficient,
  properties}]`. Les composants d'un élément `compound` appartiennent à sa
  `component_library` et sont visibles de l'utilisateur ; un coefficient est
  strictement positif.

Codes d'erreur :

- 401 : non connecté ;
- 403 : écriture sur la bibliothèque partagée sans être administrateur ;
- 404 : ressource d'une autre personne, ou domaine, bibliothèque inconnus ;
- 409 : révision périmée, suppression référencée, clé de bibliothèque déjà
  prise ;
- 422 : validation, au format de FastAPI : `detail = [{loc, msg, type}]`,
  avec `loc` pointant sur le champ (par exemple
  `["properties", "<champ calculé>", "mode"]` ou `["body", 1, "properties", "x"]`
  pour le deuxième élément d'un `PATCH` groupé). Toutes les erreurs d'une
  requête sont renvoyées ensemble.

## 6.6 Droits

| Action | Qui |
|---|---|
| Lire ou modifier une étude et ses runs | Son propriétaire |
| Lire la bibliothèque partagée | Tout utilisateur connecté |
| Modifier la bibliothèque partagée | Administrateur |
| Gérer sa bibliothèque personnelle | Son propriétaire |

Le partage d'études entre utilisateurs n'est pas prévu en V1.
