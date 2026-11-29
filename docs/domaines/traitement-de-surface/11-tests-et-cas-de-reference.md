# Chapitre 11 — Tests et cas de référence

Les tests du domaine sont dans `tests/domain/surface_treatment/`. Ceux du
noyau, qui ne dépendent d'aucun domaine, sont décrits dans
[qcore 8](../../qcore/08-tests-du-noyau.md). Aucun calcul n'est considéré
comme livré sans son cas de référence.

## 11.1 Organisation

```
tests/domain/surface_treatment/
  conftest.py                    Study : construit un ProjectModel pas à pas ; run() passe par qcore.execution.execute
  cases.py                       études de T1, T2/T3 et des cascades à contre-courant (T4)
  test_manifest_lexicon.py       manifeste accepté par le registre ; lexique non vide, sans mot courant,
                                 identique au tableau du README (qcore 8.3)
  test_chemistry_evaporation.py  §9.1 (bases, ν, masse molaire calculée, lignes invalides) ; §9.8
  test_compile_translation.py    §9.2 (entraînement, liaisons, frontières) ; §9.3, §9.4 (régulations,
                                 excès, déficit, qualité de l'eau, enrichissement d'un bain)
  test_reference_cases.py        T1 à T13 (§11.2)
  test_properties.py             propriétés sur des lignes générées (§11.3)
  test_api_end_to_end.py         §11.4 ; évaporation calculée par l'API ; chargement de la bibliothèque initiale
```

Lancement : `pytest tests/domain -q`.

## 11.2 Cas de référence

Chaque cas est vérifié à la main dans ce document. Tolérance de comparaison
avec le moteur : écart relatif `1e-6`, sauf mention contraire. Notations :
`Qd` = débit d'entraînement, `W` = appoint. Dans T1 à T12, les évaporations
sont en mode saisi (`{"mode": "entered", "value": …}`, 0 si rien n'est
indiqué) : ces cas
testent les bilans indépendamment du modèle d'évaporation, qui a son propre
cas, T13.

**T1 — Rinçage simple** (`tuto-01`, corrigé)

- Bain P en Dirichlet : espèce Na⁺ à 50 g/L en `G_PER_L_ION`. L'archive
  confondait la soude et OH⁻ ; on suit ici un ion conservatif.
- Gamme P → R, 10 m²/h, 0,1 L/m², donc `Qd` = 1 L/h.
- R : `OVERFLOW` vers le réseau N, appoint `FIXED` de 100 L/h.
- Attendu : C_R = 50 × 1 / 101 = **0,495050 g/L** ; surverse de 100 L/h ;
  flux vers N de 49,505 g/h ; sortie des pièces de 0,495 g/h.

**T2 — Double cascade avec récupération** (`tutorial-1`)

- P : Cl⁻ à 40 g/L, évaporation 10 L/h, `MAKEUP_AUTO` alimenté par l'eau.
- Gamme P → R1 → R2, 50 m²/h, 0,3 L/m², donc `Qd` = 15 L/h.
- R2 : appoint `FIXED` de 200 L/h, surverse vers R1.
- R1 : surverse vers N, `TRANSFER FIXED` de 10 L/h vers P.
- Attendu :
  - C_R1 = **2,984384 g/L**, C_R2 = **0,2082128 g/L** ;
  - surverse R1 → N de 190 L/h, flux vers N de **567,033 g/h** ;
  - récupéré vers P : 29,8438 g/h ; sortie des pièces : 3,12319 g/h ;
  - somme 600,000 g/h ;
  - P : arrivée `AUTO` = 15 + 10 − 10 = 15 L/h ; demande chimique Cl⁻ =
    600 − 29,8438 = **570,156 g/h**.
- quantum-st donnait 2,7655 g/L : ce test bloque une régression du défaut
  n° 1.

**T3 — Même ligne sans récupération**

- T2 sans le `TRANSFER` R1 → P ; l'évaporation de P est compensée par l'eau
  (`AUTO` = 25 L/h).
- Attendu :
  - C_R1 = **2,984384 g/L**, identique à T2. L'affirmation du blog « −45 % »
    était fausse ;
  - surverse vers N de 200 L/h, soit **596,877 g/h** ;
  - demande chimique de P : **600 g/h**.
- La récupération fait donc gagner 29,84 g/h de réactif et réduit la charge
  vers le réseau de 29,84 g/h ; elle ne modifie pas la qualité des rinçages.

**T4 — Triple cascade à contre-courant** (formule analytique)

- P à 40 g/L, `Qd` = 15 L/h, W = 200 L/h dans R3, cascade R3 → R2 → R1 → N.
- Avec r = W/Qd, la formule est
  `C_k = C₀ · Σ_{j=0}^{n−k} r^j / Σ_{j=0}^{n} r^j`.
- Attendu : C_R1 = **2,998829 g/L**, C_R2 = **0,2237415 g/L**,
  C_R3 = **0,01560987 g/L**.
- Le test compare aussi le moteur à la formule pour n = 1 à 5 et plusieurs
  valeurs de r.

**T5 — Bilan hydraulique impossible**

- Rinçage R en `OVERFLOW` sans appoint, `Qd` entrant = `Qd` sortant = 15 L/h,
  évaporation de 5 L/h.
- Attendu : statut `inconsistent`, diagnostic `NEGATIVE_CLOSURE` (`deficit`) sur R avec
  « −5 L/h » dans `data`, et **aucun** résultat numérique.

**T6 — Bac répété dans une gamme**

- Gamme P1 → R → P2 → R. P1 : Cl⁻ à 40 g/L. P2 : composition SO₄²⁻
  seulement, sans évaporation, en `MAKEUP_AUTO`. R : appoint de 200 L/h,
  surverse vers N. `Qd` = 15 L/h.
- Hydraulique : R reçoit 15 + 15 + 200 et perd 15 + 15 + O, d'où O = 200 L/h ;
  l'arrivée `AUTO` de P2 vaut 0.
- Le Cl⁻ de P2 est inconnu (Dirichlet par espèce) : C_P2 = C_R.
- Attendu : 230·C_R = 600 + 15·C_R, d'où C_R = 600/215 = **2,790698 g/L** et
  C_P2(Cl⁻) = 2,790698 g/L.

**T7 — Deux gammes, mêmes bacs**

- Bain A : Cl⁻ à 40 g/L. Gamme 1 : A → R avec `Qd` = 15 L/h. Gamme 2 : A → R
  avec `Qd` = 10 L/h, ce qui donne deux flux entre le même couple de bacs.
- R : appoint de 200 L/h, surverse vers N.
- Hydraulique : O = 200 L/h, sorties liquides = 225 L/h.
- Attendu : C_R = (15 + 10) × 40 / 225 = **4,444444 g/L**. Avec un
  `DiGraph`, l'un des deux flux écraserait l'autre.

**T8 — Conversion chimique**

- (a) NaOH pur, 50 g/L en `G_PER_L_PRODUCT` (pureté 1, M calculée) donne
  Na⁺ = **28,73966 g/L**, avec l'hypothèse `PRODUCT_MOLAR_MASS_FROM_IONS`.
- (b) Soude à 30 %, ρ = 1,33, 100 mL/L donne Na⁺ = **22,93425 g/L**.
- (c) Deux produits apportant Na⁺ : les contributions s'additionnent.
- (d) Base `ML_PER_L_PRODUCT` sans densité : `incomplete` /
  `MISSING_REQUIRED_FIELD`.

**T9 — Espèces non conservatives**

- Bain composé de NaOH : OH⁻ est exclu du bilan avec
  `NON_CONSERVATIVE_SPECIES_SKIPPED`, Na⁺ est calculé et le statut est
  `warning`.

**T10 — Entrées incomplètes**

- Étude dont un bain a une évaporation en mode calculé sans longueur, et
  dont la gamme n'a pas de cadence : statut `incomplete`.
- Les deux lacunes sont signalées dans le même run : `MISSING_INPUT` sur le
  champ `evaporation` du bain (`data.missing = ["length"]`) et
  `MISSING_REQUIRED_FIELD` sur le champ `production_rate` de la gamme.
- `results` vaut `None`.
- Le test vérifie aussi qu'aucun `NaN` ni infini n'apparaît dans un résultat
  `ok`.

**T11 — Boucles sans sortie**

- (a) Surverses A → B → A sans autre sortie : `SINGULAR_BALANCE`.
- (b) Rinçage en appoint régulé, hors de toute gamme, qui reçoit 5 L/h
  pompés depuis un bain et perd 10 L/h par évaporation, sans autre sortie :
  `ACCUMULATION`, avec le rinçage cité et `data.species`, et l'information
  `TANK_NOT_IN_ANY_SEQUENCE`.

**T12 — Vidange périodique**

- Données de T1, avec en plus : R de 500 L, `DUMP` vers N, fréquence de
  52 /an, fraction 1, et 4 000 h/an.
- Attendu :
  - V_a = 26 000 L/an et M_a = 26 000 × 0,495050 = **12 871,3 g/an** ;
  - débit moyen indicatif de 6,5 L/h ;
  - le régime continu est **inchangé** par rapport à T1 ;
  - hypothèse `DUMP_AT_STEADY_STATE`.

**T13 — Évaporation calculée** (§9.8)

- Atelier : 20 °C, φ = 0,5, pas de calage (hypothèse
  `EVAPORATION_UNCALIBRATED`).
- Bain de 2 000 × 1 000 mm, à 60 °C, en `LATERAL_EXHAUST`, sans agitation ni
  couvercle, `a_w` absent :
  - p_sat(60) = 19,8701 kPa ; p_sat(20) = 2,32957 kPa ;
  - Δp = 18,7053 kPa ;
  - E = **7,31234 L/h**.
- Rinçage de 1 000 × 800 mm, température absente (on prend 20 °C, hypothèse
  `ASSUMED_AMBIENT_TEMPERATURE`), en `NONE` : Δp = 1,16478 kPa et
  E = **0,132363 L/h** (comparé à ±5·10⁻⁷, la précision affichée).
- Même bain, avec en plus agitation `AIR` et couvercle :
  E = 7,31234 × 1,5 × 0,1 = **1,09685 L/h**.
- Bain à 15 °C dans un atelier à 20 °C et φ = 0,9 : Δp < 0, donc E = 0 et
  `CONDENSATION_IGNORED`.
- Mode calculé sans `width` : la valeur résolue est `None`, avec
  `missing = ["width"]` ; au calcul, `MISSING_INPUT` et le statut
  `incomplete`.
- `{"mode": "entered", "value": 5}` : E = 5 L/h, quelles que soient les
  dimensions.
- `{"mode": "ignored"}` sur un bain : E = 0, avec l'hypothèse
  `FIELD_IGNORED` et l'avertissement `FIELD_IGNORED` (statut `warning`).
- Ventilation `CUSTOM` sans `air_velocity` : `MISSING_INPUT` avec
  `data.missing = ["air_velocity"]`.
- Cohérence : la valeur résolue est égale au débit du flux `v<bac>` utilisé
  par le bilan. Par l'API (phase 3) : la valeur `computed` renvoyée par
  `GET /projects/{pid}` est égale à ce même débit.
- `EVAPORATION_UNCALIBRATED` n'apparaît qu'une fois, en citant le bain et le
  rinçage.

## 11.3 Propriétés vérifiées sur des lignes générées

Lignes aléatoires à graine fixe : 1 à 8 bacs, cascades valides, gammes
aléatoires. Les propriétés de conservation, le principe du maximum et
l'invariance par permutation de qcore ([qcore 8.2](../../qcore/08-tests-du-noyau.md))
sont vérifiés **sur les résultats du domaine** : une erreur de traduction se
verrait ici, même si les briques sont justes.

- Eau : appoints = évaporation + réseaux + sortie des pièces.
- Chaque espèce : Σ demandes chimiques des bains = Σ flux vers les réseaux +
  flux emporté par les pièces (eau d'appoint propre).
- Sans évaporation, chaque concentration est comprise entre 0 et la plus
  forte consigne de l'espèce.
- L'ordre des nœuds et des liaisons ne change aucune concentration.

## 11.4 Test de bout en bout par l'API

On crée par l'API une étude T2 complète (ligne, bacs, source, réseau,
liaisons, gamme), on lance le calcul et on retrouve les valeurs de T2 dans le
run. C'est la garantie qu'aucune donnée ne se perd entre la base et le moteur
(défaut n° 3, §9.12). Le test vérifie aussi :

- que la valeur d'évaporation affichée par `GET /projects/{pid}` est celle
  du run ;
- que la modification d'un élément de bibliothèque utilisé rend le run
  périmé, et qu'il ne peut plus être supprimé (409) ;
- que la bibliothèque initiale se charge deux fois sans doublon, exclut le
  produit à valider, et sert un calcul (soude à 30 %, 100 mL/L).

## 11.5 Règle

Tout changement de calcul doit faire passer T1 à T13. Une valeur de référence
modifiée exige une justification écrite dans [`decisions.md`](./decisions.md).
