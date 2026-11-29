# Chapitre 10 — Interface propre au domaine

L'essentiel de l'interface est générique : pages, formulaires générés, vues
synoptique, gammes, tableau et résultats
([qcore 7](../../qcore/07-interface-generique.md)). Ce chapitre ne décrit que
ce que le domaine ajoute, dans `frontend/src/domain/surface_treatment/`.

## 10.1 Enregistrements

`surface_treatment/index.ts` :

```ts
registerDomainComponent("surface_treatment", "results", ResultsReport);
registerFieldWidget("surface_treatment", "PROCESS_BATH.components", BathCompositionEditor);
```

## 10.2 Composants

**`BathCompositionEditor`** : tableau des composants d'un bain.

- La base choisie détermine si l'on choisit un produit ou un ion.
- La conversion en espèces est affichée, par exemple « Na⁺ 22,93 g/L ».
  Elle est fournie par l'API ; l'interface ne refait pas le calcul.

**`ResultsReport`** :

1. Tableau par bac : entrées et sorties par type, évaporation avec son
   origine (calculée, saisie, ignorée), concentrations marquées « consigne »
   ou « calculée ».
2. Tableau des bains : demande chimique (g/h, et g/an si
   `operating_hours_per_year` est renseigné), consommation de produit.
3. Tableau par réseau : débit, flux et concentration moyenne par espèce,
   équivalents.
4. Sortie des pièces.
5. Vidanges : volumes et masses annuels, présentés à part.
6. Totaux d'eau : appoints, évaporation (horaire et annuelle), réseaux,
   sortie des pièces.

Les unités figurent dans les en-têtes. L'arrondi ne sert qu'à l'affichage
(4 chiffres significatifs, valeur complète au survol).

## 10.3 Utilisation des vues génériques

| Vue | Usage dans le domaine |
|---|---|
| `SYNOPTIC` | Une colonne par ligne. Les bacs sont dans l'ordre physique. Les sources d'eau et les réseaux sont dans le bandeau hors système. Le panneau Liaisons sert aux appoints, surverses, pompages et vidanges. Un bandeau rappelle que l'ordre physique ne modifie pas les gammes. |
| `SEQUENCES` | Gammes et étapes. Pour chaque étape, le débit d'entraînement `cadence × entraînement` (L/h) est affiché à titre d'aide. |
| `TABLES` | Tableau « Évaporation des cuves » (§8.8) : on règle tout l'atelier en une passe, et on applique une ventilation à une sélection de cuves. |
| `LIBRARY` | Ions et produits. |
| `RESULTS` | `ResultsReport`. |

L'inspecteur d'une cuve affiche l'évaporation avec `ComputedFieldInput`, par
exemple « 7,31 L/h — calculée ». Le détail montre la surface, Δp, la
vitesse d'air, les facteurs et les hypothèses. S'il manque une donnée,
l'inspecteur indique laquelle.

## 10.4 Tests

- `ResultsReport` : rendu à partir d'un `RunResult` figé de T2
  (`__fixtures__/run_t2.json`).
- `BathCompositionEditor` : changer la base change le sélecteur.
- Tableau d'évaporation : les colonnes déclarées sont présentes.
