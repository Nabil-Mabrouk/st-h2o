# Chapitre 8 — Modèle et manifeste

Ce chapitre fixe le contenu de `app/domain/surface_treatment/manifest.py`
(domaine `surface_treatment`, version `1.0.0`). Il traduit les concepts des
chapitres 2 à 4 dans le méta-modèle de qcore ([qcore 3 et 4](../../qcore/)).
Les mentions **[D-xx]** renvoient à [`decisions.md`](./decisions.md).

## 8.1 Correspondance avec qcore

| Spécification | qcore | Type du manifeste |
|---|---|---|
| Étude | `Project` | champs globaux, §8.2 |
| Ligne | `System` | `LINE` |
| Bain actif | `Node` dans une ligne | `PROCESS_BATH` |
| Rinçage | `Node` dans une ligne | `RINSE` |
| Eau d'appoint | `Node` hors ligne | `WATER_SOURCE` |
| Réseau d'effluents | `Node` hors ligne | `NETWORK` |
| Appoint, surverse ou cascade, pompage, vidange | `Edge` | `MAKEUP`, `OVERFLOW`, `TRANSFER`, `DUMP` |
| Gamme, étape | `Sequence`, `SequenceStep` | §8.5 |
| Ion, produit, dissociation | `LibraryItem`, `Composition` | bibliothèques `ions`, `products` |
| Évaporation | champ calculé surchargeable ([qcore 4.6](../../qcore/04-manifeste-et-validation.md)) | `evaporation`, fonction `evaporation` |
| Entraînement par les pièces | Pas de liaison saisie : il est déduit des gammes par le solveur (§9.2) | — |
| Volume d'eau | grandeur conservée, brique `balance` | §9.3 |
| Concentration d'une espèce | grandeur transportée, brique `transport` | §9.4 |

## 8.2 Champs de l'étude

| Champ | Type | Unité | Requis | Rôle |
|---|---|---|---|---|
| `operating_hours_per_year` | quantity | h/an | si une vidange existe | Valeurs annuelles. |
| `tracked_species` | collection de `library_ref` (`ions`) | — | non | Espèces calculées. Si le champ est absent, toutes les espèces conservatives présentes dans les bains, avec l'hypothèse `DEFAULT_TRACKED_SPECIES` **[D-07]**. |
| `ambient_temperature` | quantity (min −20) | °C | dès qu'une évaporation est calculée | Température de l'air de l'atelier. |
| `ambient_relative_humidity` | number 0–1 | fraction | idem | Humidité relative de l'atelier. |
| `default_ventilation` | select (§8.4) | — | non | Ventilation des cuves qui n'en précisent pas. |
| `evaporation_calibration` | number (min 0) | — | non | Facteur de calage du modèle. Absent : 1, avec l'hypothèse `EVAPORATION_UNCALIBRATED` **[D-10]**. |

## 8.3 Types de nœuds

### `PROCESS_BATH` — Bain de traitement (dans une ligne)

| Groupe | Champ | Type | Unité | Requis | Remarque |
|---|---|---|---|---|---|
| Général | `volume` | quantity | L | si vidange | Volume utile. |
| Général | `length`, `width` | quantity | mm | pour l'évaporation calculée | Plan d'eau intérieur. |
| Général | `temperature` | quantity (min −20) | °C | pour l'évaporation calculée | |
| Niveau | `level_control` | select `MAKEUP_AUTO` · `OVERFLOW` | — | oui | Choix du flux de fermeture (§9.3). Valeur suggérée : `MAKEUP_AUTO`. |
| Évaporation | §8.4 | | | | |
| Composition | `components` | collection | — | oui (≥ 1) | Lignes `{product, ion, value, basis}`. |

Une ligne de `components` :

| Champ | Type | Règle |
|---|---|---|
| `product` | `library_ref` `products` | Renseigné si la base porte sur un produit. |
| `ion` | `library_ref` `ions` | Renseigné si `basis` = `G_PER_L_ION`. |
| `value` | number (min 0) | Consigne. |
| `basis` | select | `G_PER_L_PRODUCT` (g de produit commercial par L de bain), `ML_PER_L_PRODUCT` (mL de produit commercial par L), `G_PER_L_ION` (g d'espèce par L). Pas de pourcentage **[D-05]**. |

### `RINSE` — Rinçage (dans une ligne)

| Champ | Type | Unité | Requis | Remarque |
|---|---|---|---|---|
| `volume` | quantity | L | si vidange | |
| `length`, `width` | quantity | mm | pour l'évaporation calculée | |
| `temperature` | quantity | °C | non | Absente : température ambiante, avec l'hypothèse `ASSUMED_AMBIENT_TEMPERATURE`. |
| `level_control` | select | — | oui | Valeur suggérée : `OVERFLOW`. |
| Évaporation | §8.4 | | | |

Un rinçage n'a pas de composition déclarée. Il reçoit les espèces par les
transferts (§4.4).

### `WATER_SOURCE` — Source d'eau (hors ligne)

| Champ | Type | Requis | Remarque |
|---|---|---|---|
| `quality` | collection `{ion, concentration (g/L)}` | non | Une espèce suivie absente vaut 0, avec l'hypothèse `ASSUMED_CLEAN_WATER`. Cette valeur est fournie **explicitement** à `transport` ([qcore 5.2](../../qcore/05-briques-de-calcul.md), règle 2). |

### `NETWORK` — Réseau d'effluents (hors ligne)

| Champ | Type | Requis |
|---|---|---|
| `category` | select `PHYSICO_CHEMICAL` · `CONCENTRATES` · `EVAPORATOR` · `INTERNAL_RECYCLING` · `OTHER` | oui |

Cette nomenclature reste à valider (§2.4). Elle sert seulement à regrouper les
résultats.

## 8.4 Groupe Évaporation (commun à `PROCESS_BATH` et `RINSE`) [D-10]

| Champ | Type | Unité | Remarque |
|---|---|---|---|
| `evaporation` | **computed**, fonction `evaporation`, `overridable`, `allow_ignore` | L/h | Pour un bain : `depends_on` = `length`, `width`, `temperature`, `project.ambient_temperature`, `project.ambient_relative_humidity`. Pour un rinçage : idem, sans `temperature`. `uses` = les champs ci-dessous et `project.default_ventilation`, `project.evaporation_calibration`. Mode saisi : débit mesuré. Mode ignoré : hypothèse `FIELD_IGNORED`, en avertissement pour un bain. |
| `ventilation` | select `NONE` · `LATERAL_EXHAUST` · `PUSH_PULL` · `CUSTOM` | — | Absente : `default_ventilation`, sinon `NONE` avec l'hypothèse `ASSUMED_DEFAULT_VENTILATION`. |
| `air_velocity` | quantity | m/s | Requis si `CUSTOM`. |
| `agitation` | select `NONE` · `AIR` · `MECHANICAL` | — | Absente : `NONE`. |
| `cover` | boolean | — | Absent : pas de couvercle. |
| `water_activity` | number 0–1 | — | Absente : 1, avec l'hypothèse `ASSUMED_WATER_ACTIVITY`. |
| `heated_hours_per_year` | quantity | h/an | Pour le total annuel d'eau évaporée seulement (§9.7). |

Avec la ventilation par défaut de l'étude, une cuve n'exige que longueur,
largeur et température, et un rinçage non chauffé seulement longueur et
largeur.

## 8.5 Types de liaisons

| Type | Source → destination | Champs | Contraintes |
|---|---|---|---|
| `MAKEUP` — Appoint d'eau | `WATER_SOURCE` → `PROCESS_BATH`, `RINSE` | `mode` (`FIXED` · `AUTO`), `flow` (L/h, requis si `FIXED`) | `AUTO` seulement vers un bac en `MAKEUP_AUTO`. |
| `OVERFLOW` — Surverse ou cascade | `PROCESS_BATH`, `RINSE` → `PROCESS_BATH`, `RINSE`, `NETWORK` | aucun : débit calculé | Une seule par bac, et seulement depuis un bac en `OVERFLOW`. |
| `TRANSFER` — Pompage | `PROCESS_BATH`, `RINSE` → `PROCESS_BATH`, `RINSE`, `NETWORK` | `mode`, `flow` | `AUTO` seulement vers un bac en `MAKEUP_AUTO`. Exemple : compensation de l'évaporation d'un bain par l'eau d'un rinçage. |
| `DUMP` — Vidange périodique | `PROCESS_BATH`, `RINSE` → `NETWORK` | `frequency` (/an), `volume_fraction` (0–1) | Une seule par bac. Hors régime continu **[D-04]**. |

Le sens des cascades est défini par l'utilisateur et n'est jamais déduit de la
position des bacs **[D-02]**. Une cascade à contre-courant comprend :

- un appoint `FIXED` dans le rinçage le plus propre ;
- des surverses de proche en proche vers le rinçage le plus chargé ;
- une surverse finale vers un réseau.

## 8.6 Gammes et étapes

| Objet | Champ | Type | Unité | Requis | Rôle |
|---|---|---|---|---|---|
| Gamme | `production_rate` | quantity | m²/h | oui | Cadence |
| Gamme | `drag_out` | quantity | L/m² | oui | Entraînement **[D-01]** |
| Étape | `drag_out_override` | quantity | L/m² | non | Remplace `drag_out` pour le liquide emporté **en sortant** de ce bac |
| Étape | `dwell_time` | quantity | s | non | Information |

Types de nœuds permis pour une étape : `PROCESS_BATH` et `RINSE`. Un bac
peut apparaître plusieurs fois dans une gamme et dans plusieurs gammes.

## 8.7 Bibliothèques

**`ions`** (simple) : `key` (symbole, ex. `Na+`), `name`, `charge` (entier
signé), `molar_mass` (g/mol), `conservative` (booléen). Une espèce non
conservative (H⁺, OH⁻) n'entre pas dans le bilan, avec l'avertissement
`NON_CONSERVATIVE_SPECIES_SKIPPED` **[D-06]**.

**`products`** (compound, composants `ions`) : `key`, `name`, `supplier`,
`sds_reference`, `density` (kg/L, requise pour une base mL/L), `purity`
(fraction massique de matière active, requise), `molar_mass` (g/mol). Si la
masse molaire est absente, elle est calculée, avec l'hypothèse
`PRODUCT_MOLAR_MASS_FROM_IONS`. Le coefficient de composition ν est en mol
d'espèce par mol de matière active.

**Bibliothèque initiale** : `surface_treatment/data/chemical_library.json`,
issue de `archives/ressources/chemical_database.json` et chargée sur le
serveur par :

```
docker compose exec backend python -m scripts.seed_qcore_library app/domain/surface_treatment/data/chemical_library.json
```

Elle contient 13 espèces et 5 produits (`HCL_33`, `H2SO4_96`, `NAOH_30`,
`HNO3_68`, `H3BO3`). Corrections appliquées :

| Donnée de l'archive | Problème | Traitement |
|---|---|---|
| Pureté en % | La base n'est pas indiquée | Conversion en fraction. |
| Pas de masse molaire de produit | Indispensable à la conversion | HCl 36,46 ; H₂SO₄ 98,08 ; NaOH 40,00 ; NiSO₄ 154,76 ; HNO₃ 63,01 ; H₃BO₃ 61,83 g/mol. |
| H⁺ et OH⁻ | Non conservatifs | `conservative = false`. |
| Acide borique → 3 H⁺ + BO₃³⁻ | Spéciation incorrecte | Suivi comme bore total (`B`, 10,81 g/mol, ν = 1) **[D-06]**. |
| « Sulfate de Nickel (Solution 100 g/L Ni) », pureté 10 % | Définition ambiguë | Exclu de la bibliothèque partagée ; listé dans `excluded` du fichier, à valider. |
| Textes des FDS | Encodage dégradé, aucune référence de document | Non repris ; `sds_reference` reste à renseigner. La provenance est dans `source`. |

## 8.8 Vues

```python
ui = UIConfig(
    enabled_views=["SYNOPTIC", "SEQUENCES", "TABLES", "LIBRARY", "RESULTS"],
    default_view="SYNOPTIC",
    tables=[TableView(
        id="evaporation", label={"fr": "Évaporation des cuves", "en": "Tank evaporation"},
        node_types=["PROCESS_BATH", "RINSE"],
        columns=["length", "width", "temperature", "ventilation", "agitation", "cover", "evaporation"],
    )],
)
```
