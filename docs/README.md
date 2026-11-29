# Documentation

Ce dépôt construit **qcore**, un noyau générique pour des applications
d'ingénierie qui remplacent des classeurs Excel, ainsi que son premier
domaine, le **traitement de surface** (application st-h2o).

La documentation doit **toujours être à jour** (voir « Tenue de la
documentation » dans le [plan](./plan-de-realisation.md)).

## Par où commencer

| Vous voulez… | Lisez |
|---|---|
| Comprendre ce que qcore sait résoudre | [qcore 1 — Classe de problèmes](./qcore/01-classe-de-problemes.md) |
| Comprendre l'architecture et ses règles | [qcore 2 — Architecture](./qcore/02-architecture.md) |
| Travailler sur le traitement de surface | [domaines/traitement-de-surface/](./domaines/traitement-de-surface/) |
| Ajouter un domaine | [qcore 9 — Créer un domaine](./qcore/09-creer-un-domaine.md) |
| Savoir où en est le projet | [Plan de réalisation](./plan-de-realisation.md) |

## Organisation

```
docs/
  README.md                  ce fichier
  plan-de-realisation.md     phases, avancement, règles de tenue de la doc
  qcore/                     noyau générique, sans vocabulaire de domaine
    01 … 09, decisions.md (A-xx)
  domaines/
    README.md                liste des domaines
    traitement-de-surface/
      specification/         chapitres 1 à 7 (besoin métier)
      08 … 11                réalisation sur qcore
      decisions.md (D-xx)
      archives/              ancien projet QuantumH2O
```

## Règles de cohérence avec le dépôt

- Toute réalisation respecte [`AGENTS.md`](../AGENTS.md),
  [`CLAUDE.md`](../CLAUDE.md) et [`MODULES.md`](../MODULES.md).
  - Le code métier va dans `app/domain/` et `frontend/src/domain/`.
  - Les migrations vont dans `alembic/domain/versions/`.
- On ne modifie ni le contrat avec le fleet dashboard (`GET /health`, labels
  Traefik, noms de conteneurs), ni `.env`/`.env.local`, ni `MODULE_FLAGS`, ni
  les fichiers du châssis, à l'exception de `Navbar.tsx`.
- La stack actuelle est conservée. Le seul ajout est `numpy` (qcore 2.7).
- Le code et la documentation de qcore n'emploient aucun terme de domaine
  (qcore 1.6). Un test le vérifie.
