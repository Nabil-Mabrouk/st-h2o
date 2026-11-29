# qcore 3 — Méta-modèle et persistance

## 3.1 Concepts

| Concept | Rôle | Témoin A (énergie) | Témoin B (air comprimé) |
|---|---|---|---|
| `Project` | Étude appartenant à un utilisateur, rattachée à un domaine | Étude thermique d'un atelier | Audit d'un réseau |
| `System` | Regroupement ordonné de nœuds | Zone de production | Réseau |
| `Node` | Élément typé avec des propriétés | Four, échangeur | Compresseur, poste |
| `Edge` | Liaison orientée et typée entre deux nœuds de la même étude ; plusieurs liaisons possibles entre deux mêmes nœuds | Conduite | Tronçon |
| `Sequence` | Parcours ordonné dans un système, avec ses propres propriétés | Parcours d'une charge | (non utilisé) |
| `SequenceStep` | Passage d'une séquence par un nœud ; un nœud peut revenir plusieurs fois | Passage dans un four | — |
| `LibraryItem` | Élément de référence réutilisable | Matériau, fluide | Modèle de compresseur |
| `Composition` | Lien parent → enfant avec un coefficient | Mélange de fluides | Équipement d'un poste |
| `Run` | Calcul figé : entrées, version du moteur, résultat | Bilan thermique | Bilan de débit |

Les **types** (quels nœuds existent, quels champs ils portent, quelles
liaisons sont permises) sont décrits par le manifeste du domaine (qcore 4) et
non en base. La base ne stocke que les instances et leurs propriétés, en JSON.

## 3.2 Tables

Toutes les tables sont préfixées `qc_`. Elles ont un `id` entier, ainsi que
`created_at` et `updated_at` en UTC. `users.id` est l'entier du châssis.

**`qc_projects`**

| Colonne | Type | Règle |
|---|---|---|
| `owner_id` | FK `users.id`, indexée | Propriétaire. Seul le propriétaire accède à l'étude en V1. |
| `domain_id` | `String(64)` | Doit être un domaine enregistré. Non modifiable. |
| `name` | `String(200)` | Obligatoire. |
| `description` | `Text`, nullable | |
| `properties` | `JSON` | Champs globaux de l'étude (`manifest.project_groups`). |
| `revision` | `Integer`, 1 par défaut | Incrémentée dans la même transaction que toute écriture sur l'étude ou son contenu. |

**`qc_systems`** : `project_id` (FK, suppression en cascade), `type`
(`String(64)`), `name`, `position`, `properties` (`JSON`).

**`qc_nodes`** : `project_id` (FK, cascade), `system_id` (FK nullable, `NULL`
pour un nœud hors système), `type`, `name`, `position` (ordre dans le
système), `properties` (`JSON`).

**`qc_edges`** : `project_id` (FK, cascade), `type`, `source_node_id` et
`target_node_id` (FK `qc_nodes`, suppression **restreinte**), `properties`
(`JSON`). Il n'y a pas de contrainte d'unicité sur (source, destination).

**`qc_sequences`** : `project_id` (FK, cascade), `system_id` (FK, cascade),
`name`, `position`, `properties` (`JSON`).

**`qc_sequence_steps`** : `sequence_id` (FK, cascade), `position` (unique avec
`sequence_id`), `node_id` (FK, suppression **restreinte**), `properties`
(`JSON`).

**`qc_library_items`** : `domain_id`, `library_id` (`String(64)`), `owner_id`
(FK nullable ; `NULL` désigne un élément partagé, géré par un
administrateur), `key` (identifiant métier, unique par `(domain_id,
library_id, owner_id)`), `name`, `properties` (`JSON`), `source` (`Text`,
provenance de la donnée).

**`qc_compositions`** : `parent_id` et `child_id` (FK `qc_library_items`,
cascade sur le parent, restreinte sur l'enfant), `coefficient` (`Float`),
`properties` (`JSON`).

**`qc_runs`** :

| Colonne | Contenu |
|---|---|
| `project_id` | FK, cascade |
| `created_by` | FK `users.id` |
| `domain_id`, `engine_version` | Domaine et version du moteur |
| `revision`, `input_hash` | Révision de l'étude au lancement, empreinte des entrées |
| `status`, `duration_ms` | Statut du run, durée du calcul |
| `inputs` | `JSON` : `ProjectModel` complet, avec la bibliothèque utilisée et les champs calculés résolus |
| `result` | `JSON` : `RunResult` complet |

Les tables sont déclarées dans `qcore/models.py`, importé par
`app/domain/models.py`. Alembic (`alembic/domain/env.py`) et le `create_all`
de développement les voient donc sans réglage supplémentaire.

## 3.3 Règles d'intégrité

- **Isolation** : toute lecture et toute écriture sont filtrées par
  `owner_id`. Une ressource d'une autre personne renvoie 404.
- **Suppression référencée** : supprimer un nœud encore utilisé par une
  liaison ou une étape, ou un élément de bibliothèque utilisé par une
  composition ou une étude, renvoie 409 avec la liste des références. Rien
  n'est supprimé implicitement.
- **Ordre** : l'ordre des nœuds d'un système et celui des étapes d'une
  séquence sont indépendants. Réordonner l'un ne modifie jamais l'autre.
- **Concurrence** : toute écriture accepte `expected_revision`. Si la
  révision ne correspond plus, la réponse est 409 et rien n'est écrit.
- **Absent ≠ zéro** : une propriété non renseignée est absente du JSON.
  Recevoir `null` supprime la clé.
