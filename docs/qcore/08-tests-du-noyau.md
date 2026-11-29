# qcore 8 — Tests du noyau

Les tests de qcore ne dépendent d'**aucun** domaine réel. Ils utilisent des
cas abstraits et un domaine de démonstration propre aux tests.

## 8.1 Organisation

```
tests/domain/qcore/
  (tests/conftest.py)      fixture `api` : application réelle, base SQLite jetable
                           (ou TEST_DATABASE_URL), utilisateurs de test avec jeton
  demo_domain.py           domaine minimal « demo » (2 types de nœuds, 1 type de liaison,
                           1 champ calculé a×b, solveur = balance + transport)
  test_manifest_registry.py  cohérence (qcore 4.3), registre, solveur demo, input_hash, statuts
  test_units_linalg.py     conversions, refus des dimensions incompatibles ; rang, conditionnement
  test_computed.py         C1 à C4 (§8.2)
  test_balance.py          B1 à B5 (§8.2)
  test_transport.py        B6 à B10 (§8.2)
  test_properties.py       propriétés sur des réseaux générés (§8.2)
  test_execution.py        execute, champs requis, exigences conditionnelles et diagnostics des champs calculés
  test_validation.py       règles du qcore 4.4
  test_api_projects.py     CRUD, isolation, révision, suppressions, PATCH groupé, liaisons, ordre et étapes
  test_api_runs.py         run, input_hash, is_current, erreur du moteur ; bibliothèque : droits, visibilité,
                           compositions, suppression référencée
  test_architecture.py     §8.3
  test_vocabulary.py       §8.3
```

Pour rejouer toute la suite sur PostgreSQL (base jetable, migrée ou vide) :

```
TEST_DATABASE_URL=postgresql+asyncpg://user:pass@127.0.0.1:55432/test pytest tests/domain -q
```

## 8.2 Cas abstraits

Les débits sont en u/h et les valeurs sans unité. Un nœud cité mais absent
de `nodes` est une frontière.

| Cas | Données | Attendu |
|---|---|---|
| **B1** Chaîne | `nodes = [A, B]`. S→A = 10 ; A→B inconnu, ferme A ; B→X = 3 ; B→Y inconnu, ferme B | A→B = 10, B→Y = 7, contrôles passés |
| **B2** Déficit | `nodes = [A]`. S→A = 2 ; A→X = 5 ; A→Y inconnu, ferme A | `NEGATIVE_CLOSURE`, `data = {node: A, value: −3, sense: "deficit"}` |
| **B3** Boucle fermée | `nodes = [A, B]`. A→B ferme A ; B→A ferme B ; aucun autre flux | `SINGULAR_BALANCE`, avec A et B cités |
| **B4** Fermeture absente ou en double | Un nœud sans flux de fermeture ; un autre avec deux | `CLOSURE_MISSING` et `CLOSURE_DUPLICATE` dans le **même** résultat |
| **B5** Flux parallèles | `nodes = [A]`. S→A = 1 et S→A = 2 (deux flux) ; A→X ferme A | A→X = 3 |
| **B6** Mélange | `nodes = [A]`, `fixed = {S1: 10, S2: 0}`. S1→A = 2 ; S2→A = 3 ; A→X = 5 | v_A = **4** ; flux A→X = 20 |
| **B7** Nœud imposé | `nodes = [F, A]`, `fixed = {F: 100, S: 0}`. F→A = 1 ; S→A = 9 ; A→X = 10 | v_A = **10** ; `imbalance[F]` = **100** |
| **B8** Accumulation | `nodes = [A]`, `fixed = {S: 5}`. S→A = 1 ; A→X = 1 avec `carries = False` | `ACCUMULATION`, A cité, pas de valeurs |
| **B9** Frontière sans valeur | `fixed = {}`. S→A = 1 porteur | `MISSING_BOUNDARY_VALUE` sur S |
| **B10** Valeur indéterminée | Nœud B sans aucun flux porteur | `values[B] = None`, `UNDETERMINED_VALUE` |
| **C1** Champ calculé | Fonction `a × b` ; a = 2, b = 3, mode absent | 6, origine `computed`, `inputs = {a: 2, b: 3}` |
| **C2** Donnée manquante | Idem, sans b | `value = None`, `missing = ["b"]`, fonction non appelée ; au run, `MISSING_INPUT` et `incomplete` |
| **C3** Mode saisi | `{"mode": "entered", "value": 5}` | 5, origine `entered`, fonction non appelée |
| **C4** Mode ignoré | `{"mode": "ignored"}` | 0, hypothèse `FIELD_IGNORED` ; refusé si `allow_ignore = False` (422) |

Propriétés vérifiées sur des réseaux générés aléatoirement (graine fixe) :

- conservation par nœud et globale (`balance`, `transport`) ;
- principe du maximum : les valeurs calculées ne descendent jamais sous le
  minimum des valeurs connues, et, en l'absence de sortie non porteuse, ne
  dépassent pas leur maximum. Une sortie qui n'emporte pas la grandeur
  concentre le nœud : le dépassement est alors physique et attendu ;
- invariance par permutation de l'ordre des nœuds et des flux ;
- déterminisme de `input_hash`.

## 8.3 Gardes d'architecture et de vocabulaire

- **`test_architecture.py`** : aucun fichier de `app/domain/qcore/` n'importe
  `app.domain.<domaine>`. Aucun domaine n'importe un autre domaine.
  `frontend/src/domain/qcore/architecture.test.ts` vérifie la même règle côté
  interface.
- **`test_vocabulary.py`** :
  1. rassemble les lexiques de tous les domaines enregistrés
     (`DomainDefinition.lexicon`) ;
  2. cherche chaque terme en **mot entier**, au singulier et au pluriel
     (+s, +x), sans tenir compte de la casse ni des accents, dans `app/domain/qcore/`, `frontend/src/domain/qcore/` et
     `docs/qcore/` ;
  3. échoue en indiquant le fichier, la ligne et le terme trouvé.

  Un terme du lexique ne doit pas être un mot courant de la langue ou du code
  (par exemple « valeur », « flux », « nœud »). C'est le lexique qui doit
  être corrigé, jamais l'exception ajoutée au test.

## 8.4 Tests de l'interface générique

Avec Vitest et Testing Library, sur le manifeste de démonstration de
`qcore/testing.tsx` (vocabulaire neutre, comme `demo_domain.py`) :

| Fichier | Vérifie |
|---|---|
| `qcore/fields/fields.test.tsx` | `FieldInput` : un champ vidé est envoyé à `null` (absent), jamais à 0 ; un champ non touché n'est pas dans le `PATCH` ; virgule décimale ; champ requis marqué ; une 422 s'affiche sur le champ et le brouillon est gardé. `ComputedFieldInput` : trois modes, données manquantes nommées, paramètres utilisés, retour au calcul = absent. `CollectionEditor` : ajout, retrait, réordonnancement, collection vide = absente. |
| `qcore/views/views.test.tsx` | Vue `TABLES` : colonnes déclarées ; la modification groupée envoie un seul `PATCH /projects/{pid}/nodes?expected_revision=…`. Vue `RESULTS` : un statut bloquant n'affiche aucun chiffre ; rendu JSON sans composant de domaine ; bandeau « périmé » ; un diagnostic désigne l'objet et le champ cités. |
| `qcore/diagnostics.test.ts` | Messages traduits de `MISSING_REQUIRED_FIELD` et `MISSING_INPUT` : libellés des champs (champs de l'étude compris) et nom de l'objet, jamais les identifiants. |
| `qcore/pages/pages.test.tsx` | `ProjectPage` avec une API simulée : onglets du manifeste ; un diagnostic ouvre l'inspecteur sur le nœud et met le champ en évidence ; 409 de révision → bandeau « modifiée ailleurs » et brouillon gardé ; 409 de suppression → références listées ; 404 → « introuvable ». |
| `domain/routes.test.tsx` | Les routes de `routes.tsx` sont montées dans le shell (modèle de `App.domainRoutes.test.tsx`) ; sans compte connecté, renvoi vers `/login`. |
| `qcore/architecture.test.ts` | Règles de dépendance de qcore 2.4 côté interface (8.3). |

## 8.5 Avant chaque commit

```bash
pytest tests/domain -q
cd frontend && npm run typecheck && npm run test && npm run build
docker compose build          # si requirements.txt ou Dockerfile a changé
alembic -n domain revision --autogenerate -m "..."   # si un models.py a changé ; relire le script
```
