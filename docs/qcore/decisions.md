# qcore — Journal des décisions d'architecture

Les décisions propres à un domaine sont dans le `decisions.md` de ce domaine.

| ID | Décision | Raison | Date |
|---|---|---|---|
| A-01 | Pas de dépôt séparé pour qcore tant qu'il n'existe qu'un domaine réel. Le code vit dans `app/domain/qcore/`. | Un seul consommateur ; un paquet privé compliquerait le build Docker du châssis. | 2026-11-29 |
| A-02 | qcore n'importe jamais un domaine. La composition se fait dans `routers.py` et `routes.tsx`. | Rendre l'extraction future triviale (qcore 2.8). | 2026-11-29 |
| A-03 | Le manifeste est défini en Python et servi par l'API. | Une seule source de vérité, et une validation côté serveur. | 2026-11-29 |
| A-04 | Les solveurs s'exécutent dans le backend, de façon synchrone. Pas de moteur séparé ni de flux NDJSON. | Les calculs visés durent quelques millisecondes ; moins de pièces à déployer. | 2026-11-29 |
| A-05 | Toute liaison est une arête explicite ; pas d'arêtes virtuelles. | Une représentation unique par liaison. | 2026-11-29 |
| A-06 | `numpy` seul côté calcul. | Systèmes de petite taille ; un graphe à une arête par couple de nœuds interdirait les liaisons parallèles. | 2026-11-29 |
| A-07 | Colonnes `JSON` portables, et non `JSONB`. | Le châssis tourne aussi sur SQLite. | 2026-11-29 |
| A-08 | Pas d'éditeur de graphe libre en V1 : synoptique ordonné, tableau des liaisons, vue tableau. | Suffisant pour les domaines visés ; aucune dépendance frontend ajoutée. | 2026-11-29 |
| A-09 | Règle de vocabulaire : aucun terme de domaine dans qcore (code et documentation). Chaque domaine déclare un lexique, vérifié par un test. | La généricité doit être vérifiable, pas déclarative. | 2026-11-29 |
| A-10 | Règle de promotion : un concept ne monte dans qcore que s'il s'exprime dans les deux domaines témoins (énergie thermique, air comprimé). | Éviter qu'un noyau conçu avec un seul domaine en épouse la forme. | 2026-11-29 |
| A-11 | Les bilans sont des briques de qcore : `balance` (conservation avec flux de fermeture) et `transport` (grandeur portée par les flux, valeurs imposées, déséquilibre). | Mécanisme commun aux domaines témoins ; le cœur numérique et ses diagnostics deviennent réutilisables. | 2026-11-29 |
| A-12 | Les grandeurs dérivées sont des « champs calculés surchargeables » déclarés dans le manifeste (`computed`, `entered`, `ignored`). La même fonction sert l'affichage et le calcul. | Motif générique ; évite toute divergence entre la valeur affichée et la valeur calculée. | 2026-11-29 |
| A-13 | La documentation de qcore est centrale ; chaque domaine a son sous-répertoire `docs/domaines/<domaine>/`. | Même découpage que le code ; un domaine s'ajoute sans toucher au reste. | 2026-11-29 |
