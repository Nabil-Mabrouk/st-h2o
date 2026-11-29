# Plan de réalisation

Ce plan couvre le noyau qcore et le domaine traitement de surface (TS). Chaque
phase se termine par un état déployable : tests et build verts, contrat avec
la flotte intact. Une case est cochée **dans le commit** qui la réalise.

Légende : `[ ]` à faire · `[~]` en cours · `[x]` fait.

## Phase 0 — Documentation et décisions

- [x] Spécification métier TS (chapitres 1 à 7).
- [x] Analyse de QuantumH2O, Quantum Core et quantum-st.
- [x] Documentation de qcore (qcore 1 à 9, décisions A-01 à A-13).
- [x] Réalisation TS (chapitres 8 à 11, décisions D-01 à D-10).
- [ ] Revue des décisions D-01 à D-10 par le responsable métier.

## Phase 1 — Briques de qcore (aucune base, aucune interface)

- [x] Ajouter `numpy` épinglé à `requirements.txt`, puis `docker compose
      build`.
- [x] `qcore/results.py`, `units.py`, `linalg.py`.
- [x] `qcore/manifest.py` (champs calculés et vues tableau compris),
      `graph.py`, `registry.py`.
- [x] `qcore/computed.py` (qcore 4.6).
- [x] `qcore/balance.py`, `qcore/transport.py` (qcore 5).
- [x] Tests : `tests/domain/qcore/` hors API. Cas B1 à B10 et C1 à C4,
      propriétés, `demo_domain.py`, `test_architecture.py`,
      `test_vocabulary.py` (184 tests).

**Sortie** : tous les tests de qcore passent, sans aucun domaine réel.

## Phase 2 — Moteur TS sur les briques

- [x] `surface_treatment/lexicon.py` et `manifest.py` (chapitre 8).
- [x] `chemistry.py` (§9.1) et `evaporation.py` (§9.8).
- [x] `compile.py` (§9.2), `hydraulics.py` (§9.3), `mass_balance.py` (§9.4).
- [x] `solver.py` (§9.0, §9.5 à §9.11).
- [x] qcore : `execution.py` (`execute`, `check_required`), exigences
      conditionnelles et diagnostics des champs calculés (`missing`,
      `diagnostics`, `unresolved_inputs`, `resolved_notes`, qcore 4.6).
- [x] Tests : `tests/domain/surface_treatment/` hors bout en bout. Cas T1 à
      T13, propriétés ; `tests/domain/qcore/test_execution.py` (359 tests au
      total).

**Sortie** : T1 à T13 passent. `test_vocabulary.py` passe avec le lexique TS.

## Phase 3 — Persistance et API

- [x] `qcore/models.py`, importé par `app/domain/models.py`.
- [x] Migration `alembic -n domain revision --autogenerate -m "qcore: tables
      initiales"` (`0001_qcore_initial`), relue, testée en montée et en
      descente sur SQLite et PostgreSQL 16.3.
- [x] `qcore/validation.py`, `schemas.py`, `service.py` (CRUD, révision,
      `PATCH` groupé, `load_model`, `input_hash`, runs par `execution.execute`),
      `api.py`.
- [x] `app/domain/routers.py` : enregistrement de TS et export de
      `qcore_router`.
- [x] `surface_treatment/data/chemical_library.json`, corrigé selon le §8.7,
      `qcore/seed.py` et `scripts/seed_qcore_library.py`.
- [x] Tests : API de qcore avec le domaine `demo` ; bout en bout TS (§11.4).
      404 tests, sur SQLite et sur PostgreSQL (`TEST_DATABASE_URL`).
- [x] Sur le serveur, après le déploiement : charger la bibliothèque initiale
      (commande au §8.7 du domaine). Fait le 2026-11-29 : 18 éléments créés
      (13 espèces, 5 produits).

**Sortie** : T2 passe par l'API. `migrate` crée les tables `qc_*`.
`GET /health` est inchangé.

## Phase 4 — Interface V1

- [x] `qcore/types.ts`, `api.ts`, `RequireUser.tsx`, `registry.tsx`.
- [x] `qcore/fields/*`, dont `ComputedFieldInput` ; `FieldGroupTabs` et les
      inspecteurs.
- [x] Pages : liste, étude, run, bibliothèque.
- [x] Vues : `SYNOPTIC`, `SEQUENCES`, `TABLES`, `LIBRARY`, `RESULTS`.
- [x] TS : `index.ts`, `BathCompositionEditor`, `ResultsReport`.
- [x] `routes.tsx` (pages chargées à la demande, `registrations.ts`),
      `Navbar.tsx`, clés `qcore.*` dans `common.json` (fr, en).
- [x] Tests Vitest (qcore 8.4, §10.5), dont `architecture.test.ts`.
- [x] Recette dans un navigateur, sur le serveur : saisir T2 dans
      l'interface et retrouver les valeurs du §11.2 dans les résultats.
      Faite le 2026-11-29 (run n° 2 : statut ok, toutes les valeurs de T2,
      contrôles de bilan satisfaits).

**Sortie** : T2 se saisit et se lit de bout en bout dans l'interface.
`typecheck`, `test` et `build` passent.

## Phase 5 — Validation métier TS

- [ ] Saisir au moins deux lignes réelles mesurées, et comparer aux mesures.
- [ ] Caler le modèle d'évaporation (D-10) sur des appoints mesurés :
      vitesses d'air, facteurs, `a_w` typiques.
- [ ] Trancher D-01 à D-10 : chaque décision passe à *validée* ou est
      remplacée. Mettre à jour les chapitres et les tests.
- [ ] Ajouter les lignes réelles comme cas T14 et suivants.
- [ ] Valider ou retirer les produits `à valider` de la bibliothèque.

**Sortie** : `engine_version` TS passe à `1.0.0`.

## Phase 6 — Scénarios et comparaison (à spécifier avant de commencer)

- Un scénario est une étude dérivée qui stocke des surcharges de propriétés
  par rapport à une étude de base. C'est une fonction générique de qcore.
- Comparaison de deux runs, avec la liste des entrées qui diffèrent.
- Export CSV des résultats.

## Phase 7 — Extensions (chacune à spécifier et à ajouter ici avant d'être engagée)

- qcore :
  - orchestration multi-systèmes (un résultat d'un système devient l'entrée
    d'un autre) ;
  - vue `GRAPH` ;
  - grandeurs conservées couplées.
- TS :
  - bilan thermique des bains ;
  - rinçage par aspersion ;
  - vidanges en régime transitoire ;
  - pré-dimensionnement de résines.
- Assistant de saisie par LLM, via `llm-proxy`.
- Deuxième domaine réel. Réexamen des candidats à la généralisation
  (qcore 1.5), puis extraction de qcore (qcore 2.8).

## Tenue de la documentation

1. Un changement de comportement, de schéma, d'API ou de calcul met à jour
   la documentation concernée **dans le même commit**.
2. Une décision est consignée dans `qcore/decisions.md` (A-xx) ou dans le
   `decisions.md` du domaine (D-xx), avec sa date et son validateur.
3. Une case n'est cochée que lorsque le travail est mergé.
4. Un écart entre la documentation et le code est corrigé immédiatement, ou
   consigné ici comme anomalie.
5. La documentation de qcore reste soumise à la règle de vocabulaire
   (qcore 1.6).
