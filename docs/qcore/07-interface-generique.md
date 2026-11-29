# qcore 7 — Interface générique

Elle vit dans `frontend/src/domain/qcore/` et utilise React 19,
react-router-dom 7, Tailwind 4 et i18next, déjà présents. Elle est générée à
partir du manifeste : un champ ajouté au manifeste apparaît dans les
formulaires sans code d'interface.

## 7.1 Routes

Elles sont déclarées dans `frontend/src/domain/routes.tsx`, avec des chemins
relatifs. Rien n'est ajouté dans `App.tsx`.

| Chemin | Page |
|---|---|
| `etudes` | `ProjectListPage` : études de l'utilisateur ; création (nom, domaine) |
| `etudes/:projectId` | `ProjectPage` : onglets selon `ui.enabled_views` |
| `etudes/:projectId/runs/:runId` | `RunPage` : run archivé (résultat, entrées, hypothèses) |
| `bibliotheque` | `LibraryPage` : bibliothèques de chaque domaine |

`RequireUser.tsx`, calqué sur `AdminRoute.tsx`, redirige vers `/login` si
aucun utilisateur n'est connecté. Ce garde ne sert que l'ergonomie : la
protection réelle est `get_current_user` côté serveur. `Navbar.tsx` reçoit
les liens « Études » et « Bibliothèque ».

## 7.2 Accès à l'API

`qcore/api.ts` regroupe des fonctions typées, toutes construites sur
`apiFetch` (`frontend/src/api.ts`). `qcore/types.ts` transcrit les schémas
Python.

- Toute écriture envoie `expected_revision`. Sur un 409, l'interface affiche
  « modifiée ailleurs » et propose de recharger.
- Un 422 s'affiche sur le champ désigné par `loc`.
- Un 409 de suppression affiche la liste des références à retirer.
- Pas d'enregistrement optimiste : une valeur n'est présentée comme
  enregistrée qu'après la réponse du serveur. Un indicateur « modifications
  non enregistrées » reste visible pendant la saisie.

## 7.3 Formulaires générés

`FieldInput` choisit le composant selon `field.type` :

| Type | Composant | Comportement |
|---|---|---|
| `quantity`, `number` | `QuantityInput`, `NumberInput` | Champ vide = absent, jamais 0. Unité affichée. Bouton « Utiliser la valeur suggérée ». |
| `string`, `boolean`, `select` | `TextInput`, `Toggle`, `Select` | Libellés traduits. |
| `library_ref` | `LibraryPicker` | Recherche dans la bibliothèque. |
| `node_ref` | `NodePicker` | Nœuds de l'étude des types permis. |
| `collection` | `CollectionEditor` | Tableau éditable : ajout, retrait, réordonnancement. |
| `computed` | `ComputedFieldInput` | Valeur résolue, unité et origine (« calculée », « saisie », « ignorée »). Sélecteur de mode, et champ de saisie en mode saisi. En mode calculé : liste des données manquantes ou détail des paramètres utilisés et des hypothèses. |

`FieldGroupTabs` présente les groupes en onglets. `NodeInspector`,
`EdgeInspector`, `SequenceInspector` et `LibraryItemEditor` s'en servent.
Un champ `required` vide est marqué « requis pour le calcul », sans bloquer
l'enregistrement.

Les `I18nLabel` du manifeste sont résolus selon la langue courante. Les textes
propres à l'interface sont des clés `qcore.*`, ajoutées à
`frontend/public/locales/{fr,en}/common.json`.

## 7.4 Vues

| Vue | Contenu |
|---|---|
| `SYNOPTIC` | Une colonne par système. Les nœuds y sont rangés par `position` sous forme de `NodeCard` (icône, couleur, champs `summary`). Les nœuds hors système sont dans un bandeau à part. Réordonnancement par glisser-déposer et au clavier (↑ ↓). Panneau **Liaisons** : tableau source → destination, type et champs, avec ajout limité aux combinaisons permises. Tracé SVG simple des liaisons, en lecture seule. |
| `SEQUENCES` | Séquences de chaque système. Les étapes sont une liste ordonnée éditable ; un même nœud peut y revenir. |
| `TABLES` | Une vue « tableau de série » par `TableView` du manifeste : une ligne par nœud des types visés, une colonne par champ, champs calculés compris. Édition en série, et application d'une valeur à une sélection de lignes. Les modifications sont enregistrées par `PATCH /projects/{pid}/nodes`, en une seule révision. |
| `LIBRARY` | Bibliothèques du domaine de l'étude. |
| `RESULTS` | Voir ci-dessous. |

Vue `RESULTS` :

- Bouton **Calculer**, puis affichage du run.
- Un bandeau de statut. Pour `incomplete`, `inconsistent` et `no_solution`,
  aucun chiffre n'est affiché, seulement les diagnostics. Chaque diagnostic
  ouvre l'inspecteur sur l'objet et le champ cités dans `refs`.
- Un bandeau « Résultat périmé » si `is_current = false`.
- Le contenu de `results` est rendu par le composant de domaine enregistré, ou
  à défaut par un rendu JSON lisible.
- Les hypothèses sont toujours affichées. Les `checks` sont dans un volet
  repliable « Contrôles de bilan ».
- L'historique des runs permet d'ouvrir `RunPage`.

## 7.5 Registre de composants

```ts
registerDomainComponent(domainId, "results", Component);
registerFieldWidget(domainId, "<NODE_TYPE>.<field_id>", Component);
registerNodeCard(domainId, "<NODE_TYPE>", Component);
```

Sans enregistrement, le rendu générique s'applique (`GenericNodeCard`,
`CollectionEditor`, rendu JSON). Chaque domaine fait ses enregistrements
dans `<domaine>/index.ts`, que `routes.tsx` importe.

## 7.6 États et accessibilité

- Chaque page traite les états chargement, vide, erreur réseau et 404.
- Labels liés, navigation au clavier, erreurs annoncées par `aria-live`.
- Les couleurs viennent de `theme.css` et de `branding.local.css`, ainsi que
  des couleurs de type déclarées dans le manifeste.

## 7.7 Reporté

- La vue `GRAPH` : éditeur de graphe libre, qui demandera d'ajouter une
  dépendance.
- La comparaison de scénarios.
- L'export PDF ou tableur.
