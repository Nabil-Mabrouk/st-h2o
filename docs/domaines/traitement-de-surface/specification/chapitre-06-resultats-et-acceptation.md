# Chapitre 6 — Résultats, contrôles et critères d'acceptation

## 6.1 Résultats attendus

Pour une configuration calculable, l'analyse doit présenter au minimum :

- les débits entrants et sortants de chaque bac, ventilés par type de flux ;
- les concentrations des espèces suivies dans les bacs où elles sont
  déterminées ;
- les charges massiques associées aux transferts et aux rejets ;
- les débits et charges agrégés par réseau de collecte ;
- les données d'entrée, unités, hypothèses et état du calcul ;
- les avertissements ou erreurs affectant l'interprétation.

Les valeurs affichées doivent conserver une précision interne suffisante
pour les calculs suivants. L'arrondi d'affichage ne doit pas modifier les
bilans.

## 6.2 Diagnostic des configurations

Le système doit distinguer au minimum :

- configuration valide et calcul terminé ;
- résultat disponible avec des hypothèses ou avertissements ;
- entrées incomplètes ;
- incohérence de conservation ou de référence ;
- absence de solution ou problème numérique ;
- résultat périmé par rapport aux entrées modifiées.

Un échec de calcul ne doit pas être présenté comme un résultat nul ou comme
une simulation réussie.

## 6.3 Traçabilité

Un résultat doit être rattachable à la configuration et aux hypothèses qui
l'ont produit. La vue de résultats doit permettre d'identifier les paramètres
pertinents (cadence, entraînement, appoints, cascades, évaporation,
composition chimique et destinations). Une comparaison de scénarios doit
indiquer quelles entrées diffèrent.

Le stockage d'un historique immuable, l'export et la signature d'un rapport
restent à décider.

## 6.4 Critères d'acceptation fonctionnels

Une réalisation couvrant cette spécification sera acceptable lorsque :

1. une étude peut être enregistrée, rechargée et modifiée sans confondre
   l'ordre physique des bacs avec l'ordre logique d'une gamme ;
2. une gamme peut utiliser les bacs de sa ligne et sa cadence et son
   entraînement sont affichés avec des unités explicites ;
3. les composants d'un bain conservent leurs bases de concentration, sans
   conversion silencieuse entre bases incompatibles ;
4. les appoints, transferts, cascades, pompages, évaporations et rejets
   configurés sont pris en compte dans les bilans pertinents ;
5. la conservation hydraulique et celle de chaque espèce suivie sont vérifiées
   avec des tolérances définies et documentées ;
6. les résultats par bac et par réseau distinguent débit volumique,
   concentration et charge massique ;
7. les données insuffisantes, les hypothèses et les échecs de résolution sont
   signalés sans substituer un zéro ou une valeur par défaut trompeuse ;
8. une modification d'entrée ne laisse pas un résultat antérieur apparaître
   comme courant ;
9. des scénarios de référence validés par un spécialiste métier deviennent
   des tests de non-régression, avec résultats de référence et tolérances.

Les valeurs numériques des exemples de `archives/blog/` ne sont pas des seuils
d'acceptation tant que leurs hypothèses et calculs n'ont pas été vérifiés.
Les exemples qui ont été vérifiés, et corrigés si nécessaire, sont devenus
les cas de référence T1 à T13 du
[chapitre 11](../11-tests-et-cas-de-reference.md). Ils répondent au
critère 9 tant qu'aucun cas industriel mesuré n'est disponible (phase 5 du
[plan de réalisation](../../../plan-de-realisation.md)).

## 6.5 Contraintes de réalisation

Les exigences de ce document ne justifient pas de modifier le châssis. Toute
mise en œuvre doit préserver le contrat de déploiement et de santé, les
catalogues de modules et les fichiers d'environnement gérés par les scripts.
Les points d'extension doivent être choisis conformément à
[`MODULES.md`](../../../../MODULES.md) et [`AGENTS.md`](../../../../AGENTS.md). La stack actuelle
reste en place.
