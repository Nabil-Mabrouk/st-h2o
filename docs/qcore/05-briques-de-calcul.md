# qcore 5 — Briques de calcul

Les briques sont des fonctions pures de `app/domain/qcore/`. Elles ne
connaissent que des nœuds, des flux et des valeurs. Un solveur de domaine
traduit son modèle vers ces briques, puis traduit leurs résultats dans son
vocabulaire.

## 5.1 Brique `balance` : bilan conservatif avec flux de fermeture

**Problème.** Pour une grandeur conservée (débit volumique, masse, énergie),
chaque nœud interne doit être équilibré. Chaque nœud interne désigne
**exactement un** flux inconnu qui ferme son bilan : son flux de fermeture.

```python
@dataclass(frozen=True)
class BFlow:
    id: str
    src: str                 # nœud ; un nœud absent de `nodes` est une frontière
    dst: str
    rate: float | None       # None = inconnu
    closure_of: str | None   # nœud que ce flux ferme (obligatoire si rate is None)
    ref: Ref | None = None   # objet de l'étude à citer dans les diagnostics

def solve_balance(nodes: list[str], flows: list[BFlow], *, rel_tol: float = 1e-9) -> BalanceSolution

class BalanceSolution(BaseModel):
    rates: dict[str, float]          # débit de chaque flux, connus et calculés
    checks: list[Check]
    diagnostics: list[Diagnostic]
    ok: bool
```

**Règles**

1. Un nœud cité par un flux mais absent de `nodes` est une **frontière**
   (entrée ou sortie du système). Il n'a pas d'équation.
2. Chaque nœud de `nodes` a exactement un flux avec `closure_of == nœud`, et
   ce flux le touche (`src` ou `dst`). Sinon : `CLOSURE_MISSING` ou
   `CLOSURE_DUPLICATE`. Toutes les violations sont collectées avant l'arrêt.
3. Équation de chaque nœud interne : `Σ rate(entrants) − Σ rate(sortants) =
   0`. Plusieurs flux entre deux mêmes nœuds s'additionnent.
4. Le système carré (une inconnue par nœud) est résolu directement
   (`linalg.solve`).
5. Si le rang est insuffisant : `SINGULAR_BALANCE`, en citant les nœuds de
   la composante en cause.
6. Un flux de fermeture négatif au-delà de la tolérance donne
   `NEGATIVE_CLOSURE`. Le diagnostic indique le nœud, la valeur et le sens
   (`deficit` si un flux sortant devrait être négatif, `excess` si c'est un
   flux entrant). En deçà de la tolérance, la valeur est ramenée à 0.
7. Tolérance : `tol = rel_tol × max(1, Σ |débits connus|)`.
8. Contrôles : résidu de chaque nœud, et résidu global (entrées depuis les
   frontières = sorties vers les frontières).

## 5.2 Brique `transport` : grandeur portée par les flux

**Problème.** Une grandeur intensive (teneur, température, humidité…) est
portée par les flux. Chaque nœud interne est parfaitement mélangé, et ses
sorties portent sa valeur. Certains nœuds ont une valeur imposée.

```python
@dataclass(frozen=True)
class TFlow:
    id: str
    src: str
    dst: str
    rate: float              # issu de balance, ou connu
    carries: bool = True     # False : le flux sort sans emporter la grandeur
    ref: Ref | None = None

def solve_transport(nodes: list[str], fixed: dict[str, float], flows: list[TFlow],
                    *, rel_tol: float = 1e-9, max_cond: float = 1e12) -> TransportSolution

class TransportSolution(BaseModel):
    values: dict[str, float | None]   # valeur de chaque nœud (interne ou frontière)
    fluxes: dict[str, float]          # rate × valeur de la source, pour chaque flux porteur
    imbalance: dict[str, float]       # pour chaque nœud interne imposé : sortie − entrée
    checks: list[Check]
    diagnostics: list[Diagnostic]
    ok: bool
```

**Règles**

1. Valeurs connues : les nœuds de `fixed`, internes (valeur imposée) ou
   frontières.
2. Une frontière d'où part un flux porteur **doit** figurer dans `fixed`.
   Sinon : `MISSING_BOUNDARY_VALUE`. qcore ne suppose jamais 0. Le domaine
   peut fournir 0, mais il doit le faire explicitement, avec une hypothèse.
3. Pour chaque nœud interne inconnu `i` :
   ```
   L_i · v_i − Σ_{flux porteurs j→i, j inconnu} q · v_j  =  Σ_{flux porteurs k→i, k connu} q · v_k
   L_i = Σ des débits porteurs sortant de i
   ```
4. Avant la résolution, un parcours de graphe isole les nœuds inconnus d'où
   aucun flux porteur (de débit non nul) ne rejoint une frontière ou un nœud
   imposé : ce sont les nœuds **sans issue**. Si l'un d'eux est alimenté
   depuis l'extérieur de ce groupe, par un nœud inconnu ou par une valeur
   connue non nulle : `ACCUMULATION`, avec les nœuds cités, et aucune valeur
   n'est renvoyée. Il n'y a pas d'état stationnaire.
5. Sinon (aucun flux porteur, ou seulement des apports de valeur nulle), la
   valeur des nœuds sans issue est indéterminée : `values[i] = None`, avec
   l'information `UNDETERMINED_VALUE`. Les autres nœuds sont résolus
   normalement.
6. Si le conditionnement dépasse `max_cond` : `ILL_CONDITIONED`. Aucun signe
   n'est imposé aux valeurs : une grandeur transportée peut être négative
   (une température, par exemple). C'est au domaine de vérifier ses propres
   bornes physiques.
7. **Déséquilibre d'un nœud imposé** :
   ```
   imbalance_i = Σ_{sortants porteurs} q · v_i − Σ_{entrants porteurs} q · v_src
   ```
   C'est l'apport extérieur nécessaire pour maintenir la valeur imposée. Le
   domaine lui donne un sens : consommation d'un produit, puissance de chauffe, eau
   à extraire…
8. Contrôles : résidu ligne par ligne, et conservation globale sur
   l'ensemble des nœuds inconnus. Tolérance :
   `rel_tol × max(1, max |second membre|)`.

Pour plusieurs grandeurs transportées, le domaine appelle `solve_transport`
une fois par grandeur. Les flux de `balance` sont réutilisés.

## 5.3 Brique `computed`

C'est la résolution des champs calculés surchargeables (qcore 4.6). Elle est
exposée par `qcore/computed.py` : `resolve_field`, `resolve_all`, `require`,
`unresolved_inputs` et `resolved_notes`.

## 5.4 Utilitaires `linalg`

`qcore/linalg.py` :

- assemble une matrice dense à partir de triplets `(ligne, colonne,
  coefficient)` qui s'additionnent ;
- calcule le rang (`numpy.linalg.matrix_rank`) et le conditionnement
  (`numpy.linalg.cond`) ;
- résout le système (`numpy.linalg.solve`) ;
- calcule les résidus.

Il ne lève jamais d'exception vers le solveur : il renvoie un diagnostic.

## 5.5 Catalogue des diagnostics de qcore

| Code | Gravité | Statut | Émis par |
|---|---|---|---|
| `MISSING_REQUIRED_FIELD` | error | incomplete | `execution.check_required`, au lancement du run (qcore 4.4, 6.4) |
| `MISSING_INPUT` | error | incomplete | Champ calculé en mode calculé resté sans valeur : `depends_on` absent ou `missing` renvoyé par la fonction. Signalé au lancement (qcore 6.4) |
| `MISSING_BOUNDARY_VALUE` | error | incomplete | `transport` |
| `CLOSURE_MISSING`, `CLOSURE_DUPLICATE` | error | inconsistent | `balance` |
| `NEGATIVE_CLOSURE` | error | inconsistent | `balance` |
| `SINGULAR_BALANCE` | error | no_solution | `balance` |
| `ACCUMULATION` | error | no_solution | `transport` |
| `ILL_CONDITIONED` | error | no_solution | `balance`, `transport` |
| `RESIDUAL_OUT_OF_TOLERANCE` | error | no_solution | `balance`, `transport` |
| `UNDETERMINED_VALUE` | info | — | `transport` |
| `ENGINE_ERROR` | error | error | Service : exception imprévue du solveur, trace dans les logs, message générique |
| `FIELD_IGNORED` | info | (hypothèse) | `computed` |

Les messages de qcore sont génériques, par exemple « le nœud *N* ne peut
pas être équilibré : il manque *Y* ». Le domaine peut remplacer le message
par un texte dans son vocabulaire. Il conserve alors le `code` et `data`, de
sorte que l'interface et les tests ne dépendent que du code.

Un domaine peut définir ses propres codes en plus de ceux-ci. Il ne doit pas
redéfinir un code de qcore avec un autre sens.
