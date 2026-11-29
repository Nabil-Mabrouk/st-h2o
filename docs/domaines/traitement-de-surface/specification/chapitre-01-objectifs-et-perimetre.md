# Chapitre 1 — Objectifs et périmètre

## 1.1 Besoin métier

Les ateliers de traitement de surface utilisent des bains et des rinçages
successifs. Les pièces peuvent entraîner du liquide d'un bac à l'autre ; l'eau
ajoutée, les cascades, l'évaporation, les pompages de récupération et les
vidanges déterminent ensemble les consommations, les concentrations et les
effluents à traiter.

QuantumH2O doit aider un ingénieur procédé à décrire cette installation et à
évaluer les conséquences hydrauliques et chimiques de ses choix. Le but est de
rendre les hypothèses et les résultats consultables et vérifiables, plutôt que
de remplacer le raisonnement par une valeur opaque.

## 1.2 Objectifs

Le produit doit permettre de :

- représenter une ou plusieurs lignes de traitement et leurs bacs ;
- décrire des gammes et leur séquence logique de traitement ;
- caractériser les bains à partir de produits chimiques et d'espèces ioniques ;
- représenter les appoints d'eau, les transferts, les cascades et les
  destinations des effluents ;
- calculer, lorsque les données et hypothèses le permettent, les bilans de
  débit et de matière à l'équilibre ;
- comparer des scénarios, notamment les stratégies d'eau d'appoint et de
  récupération, sans perdre les paramètres utilisés ;
- présenter des résultats accompagnés de leurs unités, hypothèses et
  avertissements.

## 1.3 Périmètre fonctionnel

La première spécification couvre :

1. le périmètre d'une étude et de ses lignes ;
2. la configuration des bacs et des gammes ;
3. la bibliothèque d'ions et de produits, et la composition des bains ;
4. la configuration des flux hydrauliques et des réseaux ;
5. les bilans hydrauliques et de matière nécessaires à l'analyse ;
6. les validations, résultats et informations de traçabilité.

## 1.4 Hors périmètre ou non spécifié

Les sources disponibles ne définissent pas suffisamment les fonctions
suivantes pour en faire des exigences de cette version :

- dimensionnement détaillé d'équipements (pompes, résines, évaporateurs ou
  STEP), coûts et optimisation automatique ;
- conformité réglementaire ou garantie de qualité de pièce ;
- simulation dynamique dépendant du temps, des cycles de charge ou des
  variations de production ;
- modélisation de toutes les géométries, lignes continues ou tunnels de
  pulvérisation ;
- ingestion de mesures instrumentées, calibration ou validation sur données
  d'usine ;
- génération d'un rapport réglementaire ou d'un dossier d'ingénierie certifié.

Ces domaines pourront faire l'objet d'exigences séparées après clarification
des données nécessaires et validation métier.

## 1.5 Principes de spécification

- **Séparer le physique du logique** : un bac appartient à une ligne ; une
  gamme décrit l'ordre de passage des pièces.
- **Rendre les unités explicites** : aucune conversion implicite entre
  secondes et heures, litres et mètres cubes, ni entre bases de concentration.
- **Ne pas inventer de données** : un calcul incomplet ou indéterminé doit être
  signalé, pas remplacé par un résultat plausible par défaut.
- **Être traçable** : chaque résultat doit pouvoir être relié aux données et
  hypothèses qui l'ont produit.
- **Respecter le châssis** : cette spécification décrit des comportements
  métier, pas des changements à `app/core/`, `app/modules/`, aux contrats
  fleet, aux fichiers d'environnement ou à la stack.
