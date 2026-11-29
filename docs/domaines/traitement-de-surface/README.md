# Domaine traitement de surface (`surface_treatment`)

Ce domaine modélise des lignes de traitement de surface pour en déduire le
bilan eau et chimie :

- consommations d'eau ;
- concentrations dans les rinçages ;
- demandes en réactifs des bains ;
- charges envoyées aux réseaux d'effluents.

C'est le premier domaine réel construit sur [qcore](../../qcore/), et
l'application de ce dépôt (st-h2o).

## Statut

| Partie | Statut |
|---|---|
| Spécification (chapitres 1 à 7) | Base à valider par un spécialiste procédé |
| Réalisation (chapitres 8 à 11) | Moteur réalisé (phase 2), API et persistance (phase 3), interface V1 (phase 4) : T1 à T13 passent, T2 aussi par l'API, et le rapport de T2 est vérifié par les tests de l'interface. Décisions de calcul **provisoires** ([`decisions.md`](./decisions.md)) |

Les mots **doit**, **devrait** et **à confirmer** désignent une exigence, une
recommandation, et un point que les sources ne permettent pas de trancher.
**[D-xx]** renvoie au journal des décisions. « qcore N.M » renvoie à la
documentation du noyau.

## Spécification métier (indépendante de toute technologie)

1. [Objectifs, périmètre et principes](./specification/chapitre-01-objectifs-et-perimetre.md)
2. [Concepts métier et données](./specification/chapitre-02-concepts-et-donnees.md)
3. [Configuration d'une étude](./specification/chapitre-03-configuration.md)
4. [Bibliothèque chimique et bains](./specification/chapitre-04-chimie.md)
5. [Bilans hydrauliques et matière](./specification/chapitre-05-calculs.md)
6. [Résultats, contrôles et critères d'acceptation](./specification/chapitre-06-resultats-et-acceptation.md)
7. [Décisions métier à valider](./specification/chapitre-07-decisions-a-valider.md)

## Réalisation sur qcore

8. [Modèle et manifeste](./08-modele-et-manifeste.md)
9. [Moteur de calcul](./09-moteur-de-calcul.md)
10. [Interface propre au domaine](./10-interface.md)
11. [Tests et cas de référence](./11-tests-et-cas-de-reference.md)

[Journal des décisions](./decisions.md) (D-01 à D-10)

## Code

| Emplacement | Contenu |
|---|---|
| `app/domain/surface_treatment/` | `manifest.py`, `lexicon.py`, `chemistry.py`, `evaporation.py`, `compile.py`, `hydraulics.py`, `mass_balance.py`, `solver.py`, `data/chemical_library.json` |
| `frontend/src/domain/surface_treatment/` | `index.ts`, `BathCompositionEditor.tsx`, `ResultsReport.tsx`, `texts.ts`, `surface_treatment.test.tsx`, `__fixtures__/` |
| `tests/domain/surface_treatment/` | §11.1 |

## Lexique du domaine

Ces termes sont interdits dans qcore (qcore 1.6). La liste fait foi dans
`app/domain/surface_treatment/lexicon.py`, et ce tableau doit rester
identique à ce fichier.

| Français | Code et anglais |
|---|---|
| bac, cuve, bain, rinçage, gamme, entraînement, surverse, évaporation, vidange, effluent, réactif, ion, dissociation, stœchiométrie, traitement de surface | `tank`, `bath`, `rinse`, `drag`, `drag_out`, `evaporation`, `effluent`, `reagent`, `ion`, `surface_treatment`, `PROCESS_BATH`, `RINSE`, `WATER_SOURCE`, `PIECES_OUT` |

## Origine et archives

- [`archives/`](./archives/) contient la documentation de l'ancien
  QuantumH2O (Next.js/Prisma). Elle n'est pas normative, et ses écarts sont
  au §7.6. `archives/README.md` est encodé en UTF-16.
- Projets de référence, en lecture seule :
  - `C:\Projects\666-quantum-h2o` : monolithe Next.js (janvier 2026) ;
  - `quantum-core/packages/quantum-st` : bibliothèque Python de bilan
    matière, dont le principe est repris et les défauts corrigés (§9.12).

## Glossaire

| Terme | Sens |
|---|---|
| Ligne | Installation physique constituée de bacs. |
| Bac | Cuve physique ; sa position ne détermine pas le parcours des pièces. |
| Gamme | Parcours logique d'une famille de pièces, avec une cadence. |
| Étape | Passage d'une gamme dans un bac ; un bac peut servir à plusieurs étapes. |
| Entraînement (*drag-out*) | Liquide emporté par les pièces d'un bac au suivant. |
| Réseau d'effluents | Destination des eaux de rinçage, surverses et vidanges. |
| Espèce suivie, conservative | Ion dont la masse se conserve et qui entre dans le bilan [D-06]. |
| Dirichlet | Bac dont la concentration d'une espèce est imposée (consigne d'un bain). |
| État stationnaire | Régime où débits et concentrations ne varient plus. |
