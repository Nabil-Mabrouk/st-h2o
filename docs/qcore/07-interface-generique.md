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
| `etudes` | `ProjectListPage` : études de l'utilisateur ; création (nom, domaine) et suppression |
| `etudes/:projectId` | `ProjectPage` : onglets selon `ui.enabled_views`, inspecteur latéral |
| `etudes/:projectId/runs/:runId` | `RunPage` : run archivé (résultat, hypothèses, entrées figées, métadonnées) |
| `bibliotheque` | `LibraryPage` : bibliothèques de chaque domaine |

Les quatre routes sont enfants de `RequireUser.tsx`, calqué sur
`AdminRoute.tsx`, qui redirige vers `/login` si aucun utilisateur n'est
connecté. Ce garde ne sert que l'ergonomie : la protection réelle est
`get_current_user` côté serveur.

Les pages sont chargées à la demande (`React.lazy`) : la landing ne
télécharge pas l'interface d'étude. Avant chaque page, `routes.tsx` charge
`frontend/src/domain/registrations.ts`, qui importe le `index.ts` de chaque
domaine ; le registre (7.5) est donc rempli avant le premier rendu.
`routes.tsx` et `registrations.ts` sont les deux seules racines de
composition côté interface (qcore 2.4).

`Navbar.tsx` affiche les liens « Études » et « Bibliothèque » à un
utilisateur connecté.

## 7.2 Accès à l'API

`qcore/api.ts` regroupe des fonctions typées (`qcApi`), toutes construites sur
`apiFetch` (`frontend/src/api.ts`). `qcore/types.ts` transcrit les schémas
Python. Une réponse en erreur lève `ApiError` (`status`, `detail`), qui
distingue :

- `isStale` : 409 de révision (`detail.current` présent) ;
- `references` : 409 de suppression (`detail.references`) ;
- `fieldErrors` : 422, au format de FastAPI (`[{loc, msg}]`).

Dans `ProjectPage`, toute écriture passe par `mutate(write)`, qui envoie la
révision courante en `expected_revision`, puis recharge l'étude.

- Sur un 409 de révision, un bandeau « modifiée ailleurs » propose de
  recharger. Le formulaire garde son brouillon.
- Un 422 s'affiche sur le champ désigné par `loc` (le segment qui suit
  `properties`) ; pour une collection, sur la ligne et la colonne. Un message
  qui ne désigne aucun champ s'affiche sous le formulaire.
- Un 409 de suppression affiche la liste des références à retirer.
- Pas d'enregistrement optimiste : une valeur n'est présentée comme
  enregistrée qu'après la réponse du serveur. Un indicateur « modifications
  non enregistrées » reste visible pendant la saisie, et « Annuler » rend la
  version enregistrée.

## 7.3 Formulaires générés

`FieldInput` choisit le composant selon `field.type` :

| Type | Composant | Comportement |
|---|---|---|
| `quantity`, `number` | `NumberInput` | Champ vide = absent, jamais 0. Virgule ou point décimal ; une saisie non numérique est signalée et n'est pas envoyée. Unité affichée. Bouton « Utiliser la valeur suggérée » si le champ est vide et que le manifeste en propose une. |
| `string` | `TextInput` | Vide = absent. |
| `boolean` | `Toggle` | Trois états : absent, oui, non (absent ≠ non). |
| `select` | `Select` | Libellés traduits ; option vide = absent ; valeur suggérée comme pour les nombres. |
| `library_ref` | `LibraryPicker` | Liste des éléments visibles de la bibliothèque, avec un champ de recherche au-delà de 8 éléments. |
| `node_ref` | `NodePicker` | Nœuds de l'étude des types permis. |
| `collection` | `CollectionEditor` | Tableau éditable : ajout, retrait, réordonnancement. Une collection vidée est absente ; dans une ligne aussi, une valeur vide est absente. |
| `computed` | `ComputedFieldInput` | Valeur résolue, unité et origine (« calculée », « saisie », « ignorée »). Sélecteur de mode, et champ de saisie en mode saisi. Revenir au mode calculé retire la clé (absent = calculé). En mode calculé : liste des données manquantes, nommées par leur libellé, ou détail des paramètres utilisés (`inputs`) et des hypothèses. La valeur affichée est celle résolue par le serveur pour la dernière version enregistrée ; pendant une modification locale, le champ l'indique au lieu d'afficher une valeur périmée. |

`FieldGroupTabs` présente les groupes en onglets ; un onglet qui contient une
erreur est marqué. `PropertiesForm` y ajoute le brouillon local, le bouton
Enregistrer et le placement des erreurs. Le `PATCH` ne contient que les
champs modifiés ; un champ vidé y vaut `null`, ce qui supprime la clé.

Les inspecteurs (`Inspectors.tsx`) s'en servent : `ProjectInspector`
(propriétés de l'étude, affiché quand rien n'est sélectionné),
`SystemInspector`, `NodeInspector`, `EdgeInspector` et `SequenceInspector`.
Chacun édite aussi le nom, quand l'objet en a un, et propose la suppression.
`LibraryItemEditor` édite un élément de bibliothèque : clé, nom, propriétés,
composants d'une bibliothèque composée (élément, coefficient, champs de
`composition_groups`) et source de la donnée.

Un champ `required` vide est marqué « requis pour le calcul », sans bloquer
l'enregistrement.

Les `I18nLabel` du manifeste sont résolus selon la langue courante
(`labels.ts`). Les textes propres à l'interface sont des clés `qcore.*`,
ajoutées à `frontend/public/locales/{fr,en}/common.json`. L'arrondi
d'affichage est de 4 chiffres significatifs, la valeur complète au survol.

## 7.4 Vues

| Vue | Contenu |
|---|---|
| `SYNOPTIC` | Une colonne par système. Les nœuds y sont rangés par `position` sous forme de `NodeCard` (couleur du type, nom, champs `summary`, valeur résolue des champs calculés comprise). Les nœuds hors système sont dans un bandeau à part. Réordonnancement par glisser-déposer, au clavier (↑ ↓ sur une carte) et par boutons, enregistré par `PUT …/systems/{sid}/order`. Si le domaine a des séquences, un bandeau rappelle que l'ordre des nœuds ne modifie pas celui des étapes. Formulaires d'ajout d'un système et d'un nœud (types `in_system` dans une colonne, les autres dans le bandeau). Panneau **Liaisons** : tableau source → destination, type et champs, avec ajout limité aux types de source et de destination permis. Tracé SVG simple des liaisons, en lecture seule. |
| `SEQUENCES` | Séquences de chaque système. Les étapes sont une liste ordonnée éditable, avec les champs de `step_groups` sur chaque ligne ; un même nœud peut y revenir. « Enregistrer » remplace la liste par `PUT …/sequences/{qid}/steps`. Le domaine peut afficher une aide sous chaque étape (7.5). Les propriétés de la séquence s'éditent dans l'inspecteur. |
| `TABLES` | Une vue « tableau de série » par `TableView` du manifeste : une ligne par nœud des types visés, une colonne par champ, champs calculés compris. Édition en série, et application d'une valeur à une sélection de lignes (case à cocher, colonne, valeur). Les modifications sont enregistrées par `PATCH /projects/{pid}/nodes`, en un seul appel et une seule révision ; les erreurs reviennent sur la ligne et la colonne concernées. |
| `LIBRARY` | Bibliothèques du domaine de l'étude, un onglet par bibliothèque : tableau des éléments (portée partagée ou personnelle), création, modification et suppression. Un élément partagé n'est modifiable que par un administrateur (403 sinon, affiché). Une suppression refusée liste les références. |
| `RESULTS` | Voir ci-dessous. |

Vue `RESULTS` :

- Bouton **Calculer**, puis affichage du run (`RunDisplay`, partagé avec
  `RunPage`).
- Un bandeau de statut, avec le numéro, la date, la révision et la version du
  moteur. Pour `incomplete`, `inconsistent`, `no_solution` et `error`, aucun
  chiffre n'est affiché, seulement les diagnostics.
- Les diagnostics de qcore `MISSING_REQUIRED_FIELD` et `MISSING_INPUT` sont
  rédigés par l'interface (`diagnostics.ts`), dans la langue courante, avec
  les libellés du manifeste et le nom de l'objet lu dans les entrées figées
  du run ; les autres diagnostics gardent le message du moteur. Le code du
  diagnostic est affiché sous le message.
- Chaque diagnostic qui cite un objet a un bouton « Ouvrir » : l'inspecteur
  s'ouvre sur le premier objet cité dans `refs` (autre que l'étude), sur
  l'onglet et le champ désignés, mis en évidence. Un élément de bibliothèque
  cité renvoie à l'onglet Bibliothèque.
- Un bandeau « Résultat périmé » si `is_current = false`, recalculé à chaque
  rechargement de l'étude.
- Le contenu de `results` est rendu par le composant de domaine enregistré, ou
  à défaut par un rendu JSON lisible.
- Les hypothèses sont toujours affichées. Les `checks` sont dans un volet
  repliable « Contrôles de bilan ».
- L'historique des runs permet d'ouvrir `RunPage`.

## 7.5 Registre de composants

```ts
registerDomainComponent(domainId, "results", Component);          // ResultsProps
registerFieldWidget(domainId, "<NODE_TYPE>.<field_id>", Component); // FieldWidgetProps, champ collection
registerNodeCard(domainId, "<NODE_TYPE>", Component);             // NodeCardProps
registerStepHint(domainId, ({ sequence, step, node, lang }) => texte | null);
```

Sans enregistrement, le rendu générique s'applique (`GenericNodeCard`,
`CollectionEditor`, rendu JSON, pas d'aide d'étape). Un widget de champ
remplace l'éditeur d'un champ `collection` ; il reçoit le nœud et lit
l'environnement des champs (`useFieldEnv` : bibliothèques, nœuds, dernier
run). Chaque domaine fait ses enregistrements dans `<domaine>/index.ts`,
importé par `registrations.ts` (7.1).

## 7.6 États et accessibilité

- Chaque page traite les états chargement, vide, erreur réseau et 404.
- Labels liés, onglets `tablist`/`tab`, navigation au clavier, erreurs et
  conflits annoncés par `aria-live` et `role="alert"`.
- Les styles sont dans `qcore/qcore.css`, scopés sous `.qc`. Les couleurs
  viennent de `theme.css` et de `branding.local.css` (`--color-primary`), des
  jetons de surface du site (`--bg`, `--surface`, `--text`, `--border`, mode
  sombre compris), et des couleurs de type déclarées dans le manifeste
  (palette nommée de `labels.ts`).

## 7.7 Reporté

- La vue `GRAPH` : éditeur de graphe libre, qui demandera d'ajouter une
  dépendance. Elle est ignorée si un manifeste l'active.
- La comparaison de scénarios.
- L'export PDF ou tableur.

## 7.8 Fichiers

```
frontend/src/domain/
  routes.tsx              routes de qcore (7.1), racine de composition
  registrations.ts        import du index.ts de chaque domaine
  qcore/
    types.ts  api.ts      transcription des schémas, accès à l'API (7.2)
    labels.ts             libellés, nombres, couleurs
    registry.tsx          registre (7.5)
    context.tsx           environnement des champs, état de l'étude ouverte
    RequireUser.tsx
    fields/               inputs.tsx, FieldInput, CollectionEditor,
                          ComputedFieldInput, FieldGroupTabs (+ PropertiesForm)
    Inspectors.tsx  LibraryItemEditor.tsx  RunDisplay.tsx  diagnostics.ts
    views/                SynopticView, SequencesView, TablesView,
                          LibraryView, ResultsView
    pages/                ProjectListPage, ProjectPage, RunPage, LibraryPage
    qcore.css
    testing.tsx           manifeste de démonstration et rendu pour les tests
```
