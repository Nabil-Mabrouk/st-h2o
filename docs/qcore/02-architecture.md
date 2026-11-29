# qcore 2 — Architecture

## 2.1 Origine

qcore reprend les concepts de **Quantum Core**
(`C:\Projects\808-quantum-core\quantum-core`, monorepo de mars 2026, en
lecture seule) :

- le méta-modèle polymorphe (`System`, `Node`, `Edge`, `Sequence`,
  `LibraryItem`, `Composition`) ;
- le manifeste de domaine ;
- le registre de solveurs ;
- les formulaires générés à partir du manifeste et le registre de
  composants.

Le code n'est pas copié : Quantum Core était écrit pour une autre stack
(Next.js, Prisma, moteur Python séparé). qcore est réécrit dans la stack du
châssis gitsky de ce dépôt : FastAPI, SQLAlchemy async, Alembic, React 19,
Vite.

## 2.2 Noyau et domaines

Un **domaine** fournit au noyau :

1. un **manifeste** : types de nœuds, de liaisons, de systèmes, de
   séquences, bibliothèques, champs, vues (qcore 4) ;
2. un **solveur** : `solve(model) -> RunResult`, qui s'appuie de préférence
   sur les briques de calcul de qcore (qcore 5) ;
3. des **fonctions de champs calculés**, référencées par le manifeste
   (qcore 4.6) ;
4. un **lexique** : ses termes métier, interdits dans qcore (qcore 1.6) ;
5. éventuellement, des **composants d'interface** qui remplacent le rendu
   générique (qcore 7).

Un nouveau domaine s'ajoute sans modifier qcore (qcore 9).

## 2.3 Emplacement des fichiers

```
app/domain/
  models.py                ← point d'entrée imposé par le châssis : importe qcore.models
  routers.py               ← point d'entrée imposé : RACINE DE COMPOSITION
                              (enregistre chaque domaine, expose qcore_router)
  qcore/
    manifest.py            schéma pydantic du manifeste
    models.py              tables SQLAlchemy qc_*
    schemas.py             entrées/sorties de l'API
    validation.py          validation des propriétés contre le manifeste
    units.py               registre d'unités, conversions
    graph.py               ProjectModel : étude en mémoire pour un solveur
    computed.py            résolution des champs calculés surchargeables
    execution.py           lancement sans base : champs requis, champs calculés, solveur
    balance.py             brique : bilan conservatif avec flux de fermeture
    transport.py           brique : grandeur portée par les flux
    linalg.py              assemblage, rang, conditionnement, résolution
    results.py             RunResult, Diagnostic, Check, statuts
    registry.py            registre des domaines
    service.py             CRUD, révision, exécution des runs
    seed.py                chargement idempotent d'une bibliothèque partagée (JSON)
    api.py                 APIRouter /api/qcore
  <domaine>/               un dossier par domaine (voir docs/domaines/)
    __init__.py            DOMAIN = DomainDefinition(...)
    lexicon.py             LEXICON = [...]
    manifest.py  solver.py  …

alembic/domain/versions/   migrations des tables qc_* (0001_qcore_initial)
scripts/seed_qcore_library.py   charge une bibliothèque partagée depuis un JSON
tests/domain/qcore/        tests du noyau (qcore 8)
tests/domain/<domaine>/    tests de chaque domaine

frontend/src/domain/
  routes.tsx               ← point d'entrée imposé : RACINE DE COMPOSITION côté interface
  registrations.ts         import du index.ts de chaque domaine (chargé par routes.tsx)
  qcore/                   interface générique (qcore 7)
  <domaine>/               composants propres au domaine, index.ts d'enregistrement
```

## 2.4 Règles de dépendance

1. qcore n'importe **jamais** un domaine, ni en Python ni en TypeScript, et
   n'en emploie pas le vocabulaire (qcore 1.6).
2. Un domaine importe qcore, jamais un autre domaine.
3. Les domaines sont reliés au noyau uniquement dans les racines de
   composition : `app/domain/routers.py` (`registry.register(...)`) et
   `frontend/src/domain/routes.tsx` et `registrations.ts` (import de
   `<domaine>/index.ts`).
4. Un solveur, une brique de calcul et une fonction de champ calculé sont des
   **fonctions pures**. Elles n'accèdent ni à la base, ni au réseau, ni à
   l'horloge, et se testent donc sans serveur.

Deux tests automatiques vérifient les règles 1 et 2 (qcore 8.3).

## 2.5 Ce qui n'est pas repris de Quantum Core

| Fonction de Quantum Core | Dans ce dépôt |
|---|---|
| Authentification, sessions | `app/core/auth/` (`get_current_user`, `require_admin`), `AuthContext.tsx` |
| Administration des utilisateurs | `MODULE_ADMIN` |
| Blog, tutoriels | `MODULE_TUTORIALS` |
| Leads, landing | `MODULE_LEADS`, `Landing.tsx` |
| Journal de sécurité | `MODULE_SECURITY_MIDDLEWARE` |
| Déploiement Docker et Traefik | Châssis et flotte |
| Moteur Python séparé (`x-internal-secret`) | Inutile : les solveurs s'exécutent dans le backend (A-04) |
| Flux NDJSON | Inutile en V1 : les calculs visés durent quelques millisecondes |
| Orchestrateur multi-systèmes (tri de Kahn, bus de flux) | Reporté (plan, phase 6) |
| Arêtes virtuelles déduites des champs `node-selector` | Non retenu : une liaison n'a qu'une représentation, l'arête explicite (A-05) |

## 2.6 Contraintes du châssis

- Aucune modification de `app/core/`, de `app/modules/`, ni de
  `frontend/src/` hors `domain/`. Seule exception prévue : `Navbar.tsx`, qui
  est à personnaliser.
- Aucune modification de `GET /health`, des labels Traefik, des noms de
  conteneurs, de `.env`/`.env.local` ni de `MODULE_FLAGS`.
- Les routeurs exposés par `app/domain/routers.py` portent un nom qui se
  termine par `_router`, chacun avec son propre préfixe.
- Les tables sont préfixées `qc_`. Une migration
  `alembic -n domain revision --autogenerate`, relue, accompagne chaque
  changement de modèle.
- Les colonnes JSON utilisent `sqlalchemy.JSON` (portable SQLite et
  PostgreSQL, A-07).
- Aucun endpoint d'inscription. Les éventuels appels LLM passent par
  `llm-proxy`.

## 2.7 Dépendances

| Côté | Paquet | Raison |
|---|---|---|
| Backend | `numpy`, en version exacte épinglée | Résolution linéaire dense, rang, conditionnement |
| Frontend | aucune en V1 | React, Tailwind et i18next suffisent |

Paquets écartés :

- `networkx` : il n'admet qu'une arête par couple de nœuds, alors que qcore
  autorise plusieurs liaisons entre deux mêmes nœuds ;
- `pandas` ;
- `scipy` : à réévaluer si un domaine dépasse quelques centaines
  d'inconnues ;
- une bibliothèque de graphe libre côté interface.

Toute modification de `requirements.txt` impose `docker compose build` avant
le push.

## 2.8 Extraction future

Au lancement d'une deuxième application, qcore pourra sortir de ce dépôt sous
l'une de ces formes :

- des paquets versionnés : Python `qcore` et npm pour l'interface ;
- un module du châssis gitsky (`MODULE_QCORE`), mis à jour par
  `copier update`.

Grâce aux règles du §2.4, l'extraction consiste à déplacer
`app/domain/qcore/`, `frontend/src/domain/qcore/` et `docs/qcore/`.
