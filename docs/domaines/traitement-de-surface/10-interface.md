# Chapitre 10 — Interface propre au domaine

L'essentiel de l'interface est générique : pages, formulaires générés, vues
synoptique, gammes, tableau et résultats
([qcore 7](../../qcore/07-interface-generique.md)). Ce chapitre ne décrit que
ce que le domaine ajoute, dans `frontend/src/domain/surface_treatment/`.

## 10.1 Enregistrements

`surface_treatment/index.ts`, importé par `frontend/src/domain/registrations.ts`
(qcore 7.1) :

```ts
registerDomainComponent("surface_treatment", "results", ResultsReport);
registerFieldWidget("surface_treatment", "PROCESS_BATH.components", BathCompositionEditor);
registerStepHint("surface_treatment", …);   // débit d'entraînement d'une étape (§10.3)
```

Les textes propres au domaine (en-têtes du rapport, éditeur de composition)
sont dans `surface_treatment/texts.ts`, en français et en anglais, comme ceux
de la landing.

## 10.2 Composants

**`BathCompositionEditor`** : tableau des composants d'un bain.

- Une nouvelle ligne n'a pas de base : il faut la choisir avant le produit
  ou l'espèce, pour ne pas orienter la saisie.
- La base choisie détermine si l'on choisit un produit ou un ion. Changer de
  base retire la référence devenue sans objet (le produit pour une base en
  espèce, l'espèce pour une base en produit).
- La conversion en espèces est affichée, par exemple « Na⁺ 22,93 g/L ».
  Elle vient du dernier run : ce sont les concentrations d'origine
  « consigne » (`fixed`) de la cuve dans `results.tanks`. L'interface ne
  refait pas le calcul ; avant le premier run, l'éditeur indique que la
  conversion s'affichera après un calcul.
- Un bain sans composant est signalé (au moins une consigne est requise).

**`ResultsReport`** :

1. Tableau par bac : entrées et sorties sommées par type, avec des libellés
   traduits (appoint, entraînement, surverse, pompage, évaporation) ; évaporation avec
   son origine (calculée, saisie, ignorée), concentrations marquées
   « consigne », « calculée » ou « indéterminée ».
2. Tableau des bains : demande chimique par espèce (g/h, et g/an si
   `operating_hours_per_year` est renseigné dans les entrées figées du run),
   consommation de produit (g/h, avec le code du produit).
3. Tableau par réseau : débit, flux et concentration moyenne par espèce,
   équivalents (cations, anions).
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
| `SEQUENCES` | Gammes et étapes. Pour chaque étape, le débit d'entraînement `cadence × entraînement` (L/h) est affiché à titre d'aide (`registerStepHint`) ; l'entraînement propre à l'étape (`drag_out_override`) remplace celui de la gamme. |
| `TABLES` | Tableau « Évaporation des cuves » (§8.8) : on règle tout l'atelier en une passe, et on applique une ventilation à une sélection de cuves. |
| `LIBRARY` | Ions et produits. |
| `RESULTS` | `ResultsReport`. |

L'inspecteur d'une cuve affiche l'évaporation avec `ComputedFieldInput`, par
exemple « 7,31 L/h — calculée ». Le détail montre la surface, Δp, la
vitesse d'air, les facteurs et les hypothèses. S'il manque une donnée,
l'inspecteur indique laquelle.

## 10.4 Page d'accueil

La landing de st-h2o, inspirée de celle de Quantum Core (thème sombre), est
propre à ce domaine :

| Fichier | Rôle |
|---|---|
| `frontend/src/pages/Landing.tsx` | Assemblage : Navbar, sections, Footer. `landing-manifest.json` ne fournit plus que `project`, `domain` et `skin`. |
| `frontend/src/domain/landing/content.ts` | Tous les textes, en français et en anglais (langue choisie par i18next). |
| `frontend/src/domain/landing/StLanding.tsx` | Sections : hero, bandeau, piliers, étapes, exemple chiffré, FAQ, capture d'e-mail. |
| `frontend/src/domain/landing/CascadeFigure.tsx` | Schéma SVG de la ligne de démonstration. |
| `frontend/src/domain/landing/st-landing.css` | Styles, tous scopés sous `.landing.st`. |

Règles :

- Les chiffres du schéma et de l'exemple sont ceux des cas **T2 et T3**
  (§11.2). Si ces cas changent, la landing change dans le même commit.
- La landing ne promet rien que la documentation ne prévoie : pas de
  pourcentage d'économie générique, pas de garantie, pas de témoignage
  inventé.
- La capture d'e-mail réutilise le bloc `EmailCapture` du châssis
  (`POST /leads`, collecteur de la flotte).

## 10.5 Tests

Dans `surface_treatment/surface_treatment.test.tsx`, sur des fixtures
produites par l'API réelle (`__fixtures__/run_t2.json`, `project_t2.json`,
et `manifest.json`, export du manifeste) :

- `ResultsReport` : rendu à partir du run figé de T2 (2,984 g/L dans R1,
  567 g/h et 190 L/h au réseau, 570,2 g/h de demande, g/an affichés,
  215 L/h d'appoints) ; enregistrements du domaine présents.
- `ResultsReport` : les flux portent des libellés traduits, jamais les codes
  du moteur.
- `BathCompositionEditor` : une nouvelle ligne n'a pas de base et ne propose
  aucun sélecteur avant ce choix ; changer la base change le sélecteur et
  retire la référence sans objet ; la conversion vient du dernier run.
- Tableau d'évaporation : les colonnes déclarées sont présentes, une ligne
  par cuve.

Les fixtures se régénèrent en rejouant T2 par l'API (comme
`test_api_end_to_end.py`) si le format des résultats change.
- Landing (`pages/Landing.test.tsx`) : sections présentes, valeurs de T2/T3
  affichées, bascule FR/EN, envoi de la capture à `POST /leads`, même
  structure de contenu dans les deux langues.
