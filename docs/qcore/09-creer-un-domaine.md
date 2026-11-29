# qcore 9 — Créer un domaine

Ce guide décrit les étapes pour ajouter un domaine. Remplacez `<domaine>` par
l'identifiant du domaine, en snake_case.

## 9.1 Avant d'écrire du code

1. Rédiger la **spécification métier** dans
   `docs/domaines/<domaine>/specification/` : objectifs, concepts, données,
   calculs attendus, résultats, décisions à valider. Elle est indépendante de
   qcore.
2. Écrire la **correspondance avec qcore** : quel concept métier devient un
   système, un nœud, une liaison, une séquence, un élément de bibliothèque,
   un champ calculé, une grandeur conservée (avec ses flux de fermeture), une
   grandeur transportée (avec ses valeurs imposées).
3. Établir le **lexique** du domaine : ses termes métier, qui seront
   interdits dans qcore.
4. Identifier ce qui **ne rentre pas** dans les briques de qcore. Cela reste
   dans le solveur du domaine. Si un concept semble générique, le confronter
   aux domaines témoins (qcore 1.5) avant de proposer de le monter dans
   qcore.
5. Écrire au moins trois **cas de référence** calculés à la main.

## 9.2 Backend

```
app/domain/<domaine>/
  __init__.py      DOMAIN = DomainDefinition(manifest=MANIFEST, solver=solve,
                                             engine_version="0.1.0",
                                             computed={...}, lexicon=LEXICON)
  lexicon.py       LEXICON = [...]
  manifest.py      MANIFEST = DomainManifest(...)
  solver.py        def solve(model: ProjectModel) -> RunResult
  …                modules propres au domaine
```

- Le solveur s'organise en quatre temps :
  1. vérifier les exigences conditionnelles du domaine ;
  2. traduire le `ProjectModel` vers `balance` et `transport` ;
  3. appeler les briques ;
  4. traduire leurs résultats et diagnostics dans le vocabulaire du domaine.
- Chaque fonction de champ calculé respecte le contrat du qcore 4.6. Elle
  liste ses constantes dans `inputs`.
- Le domaine s'enregistre dans `app/domain/routers.py` :
  `registry.register(<domaine>.DOMAIN)`.
- Une bibliothèque initiale se charge avec `python -m
  scripts.seed_qcore_library <fichier.json>` : le fichier porte `domain_id`,
  `source` et `libraries` (format dans `qcore/seed.py`). Le chargement est
  idempotent (mise à jour par clé), les éléments sont partagés et leurs
  propriétés validées contre le manifeste.
- Les tables restent celles de qcore : un domaine n'ajoute pas de table. S'il
  en a vraiment besoin, il faut le justifier dans la documentation du domaine
  et ajouter une migration.

## 9.3 Interface

```
frontend/src/domain/<domaine>/
  index.ts         enregistrements dans le registre qcore (qcore 7.5)
  …                composants spécifiques (rapport de résultats, widgets)
```

Ajouter `import "./<domaine>";` à `frontend/src/domain/registrations.ts`
(qcore 7.1). Sans composant enregistré, le rendu
générique s'applique : un domaine peut fonctionner sans aucun code
d'interface.

## 9.4 Tests et documentation

- `tests/domain/<domaine>/` contient les cas de référence et les tests du
  solveur, de la traduction et des champs calculés.
- Le lexique est vérifié automatiquement contre qcore (qcore 8.3).
- `docs/domaines/<domaine>/` contient `README.md`, `specification/`, le
  modèle et le manifeste, le moteur, l'interface, les tests et
  `decisions.md`.
- Ajouter le domaine à `docs/domaines/README.md` et au plan de réalisation.

## 9.5 Liste de contrôle

- [ ] Spécification, correspondance avec qcore, lexique, cas de référence.
- [ ] `manifest.py` accepté par `registry.register()`.
- [ ] Solveur pur, qui utilise les briques de qcore là où elles s'appliquent.
- [ ] Champs calculés : fonctions pures et testées.
- [ ] Enregistrement dans `routers.py` et `routes.tsx`.
- [ ] `test_vocabulary.py` et `test_architecture.py` passent.
- [ ] Cas de référence verts.
- [ ] Documentation du domaine à jour.
