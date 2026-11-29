# Traitement de surface — Journal des décisions

Le chapitre 7 pose les questions ; ce journal enregistre les réponses. Les
décisions d'architecture du noyau sont dans
[`qcore/decisions.md`](../../qcore/decisions.md).

Statuts :

- **provisoire** : choisie pour avancer, à faire valider par le métier ;
- **validée** : confirmée par un spécialiste, avec un exemple chiffré (§7.7) ;
- **remplacée** : abandonnée ; la décision qui la remplace est indiquée.

| ID | Question (ch. 7) | Décision | Statut | Date |
|---|---|---|---|---|
| D-01 | §7.1 Entraînement | Saisi en L/m² sur la gamme, avec une surcharge possible par étape pour le liquide emporté en sortant du bac. Débit = cadence (m²/h) × entraînement. Les pièces entrent sèches dans la première étape. | provisoire | 2026-11-29 |
| D-02 | §7.2 Sens des cascades | Défini par des liaisons `OVERFLOW` explicites, jamais déduit de la position des bacs. | provisoire | 2026-11-29 |
| D-03 | §7.2 Évaporation | ~~Débit saisi en L/h, sans modèle.~~ Saisir chaque cuve à la main est trop pénible. | remplacée par D-10 | 2026-11-29 |
| D-04 | §7.1 Vidanges | Hors régime continu. Volume et masse annuels sont calculés à la concentration stationnaire et présentés à part ; le débit moyen est donné à titre indicatif. | provisoire | 2026-11-29 |
| D-05 | §7.3 Bases de concentration | g de produit commercial par L, mL de produit commercial par L, g d'espèce par L. Pas de pourcentage. Pureté en fraction massique, densité en kg/L. | provisoire | 2026-11-29 |
| D-06 | §7.3 Espèces suivies | Seules les espèces `conservative` entrent dans le bilan (H⁺ et OH⁻ sont exclus). L'acide borique est suivi comme bore total (`B`). L'évaporation n'emporte aucune espèce. | provisoire | 2026-11-29 |
| D-07 | §7.3 Conditions aux limites | Un bain impose la concentration des seules espèces de sa composition ; les autres espèces y sont inconnues. Si `tracked_species` est absent, toutes les espèces conservatives présentes dans les bains sont suivies. | provisoire | 2026-11-29 |
| D-08 | §7.4 Méthode et tolérances | Résolution directe par les briques `balance` puis `transport` de qcore. Tolérance relative `1e-9`, conditionnement maximal `1e12`. Un débit négatif est une incohérence, ramené à 0 seulement s'il est sous la tolérance. | provisoire | 2026-11-29 |
| D-09 | §7.1 Base de temps | Les flux continus sont rapportés à l'heure de production. Les valeurs annuelles utilisent `operating_hours_per_year`, et `heated_hours_per_year` pour l'évaporation. | provisoire | 2026-11-29 |
| D-10 | §7.2 Évaporation | Champ calculé surchargeable (qcore A-12), calculé par défaut avec la corrélation de Carrier/ASHRAE. Entrées : surface, température du bain, température et humidité de l'atelier, vitesse d'air déduite de la ventilation. S'y ajoutent des facteurs d'agitation et de couvercle, l'activité de l'eau et un calage par étude. Une mesure peut être saisie, ou l'évaporation ignorée explicitement. Coefficients à caler en phase 4 (§9.8). | provisoire | 2026-11-29 |

## Historique

| Date | Changement |
|---|---|
| 2026-11-29 | Décisions D-01 à D-09 (provisoires). |
| 2026-11-29 | D-03 remplacée par D-10 (évaporation calculée), à la demande du responsable du projet. |
| 2026-11-29 | Documentation réorganisée : qcore au centre, un sous-répertoire par domaine. Hydraulique et matière passent par les briques `balance` et `transport` ; l'évaporation devient un champ calculé de qcore. Les valeurs de T1 à T13 sont inchangées. |
| 2026-11-29 | Phase 2 : moteur réalisé. `dump` retiré du lexique (mot courant du code : `json.dump`, `model_dump`) ; « vidange » y reste. T10 précisé : l'évaporation incalculable donne `MISSING_INPUT`, signalé avec les champs requis manquants. Valeurs de T1 à T13 inchangées. |
| 2026-11-29 | Phase 4 : interface V1. `overflow` retiré du lexique (propriété CSS courante, employée par l'interface de qcore) ; « surverse » y reste. |
