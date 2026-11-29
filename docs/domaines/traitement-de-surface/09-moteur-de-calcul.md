# Chapitre 9 — Moteur de calcul

Le solveur `surface_treatment.solver.solve(model) -> RunResult` reçoit un
`ProjectModel` dont les champs calculés sont résolus ; il est lancé par
`qcore.execution.execute` ([qcore 6.4](../../qcore/06-execution-resultats-api.md)),
qui a déjà signalé ensemble les champs requis manquants et les évaporations
incalculables. Il traduit l'étude vers les briques de qcore ([qcore 5](../../qcore/05-briques-de-calcul.md)),
puis interprète leurs résultats. Ce chapitre précise les chapitres 4 et 5 et
donne une réponse provisoire au chapitre 7.4.

## 9.0 Enchaînement

| Étape | Module | Brique qcore | Arrêt si |
|---|---|---|---|
| 1. Exigences du domaine (§9.10) | `solver.py` | — | `incomplete` ou `inconsistent` ; toutes les erreurs de l'étape sont collectées |
| 2. Chimie des bains (§9.1) | `chemistry.py` | — | données de conversion manquantes |
| 3. Évaporation (§9.8) | `evaporation.py` | `computed` (valeurs déjà résolues dans le `ProjectModel` ; avertissements et hypothèses par `resolved_notes`) | `MISSING_INPUT`, signalé au lancement |
| 4. Flux (§9.2) | `compile.py` | — | `LEVEL_CONTROL_MISMATCH` |
| 5. Bilan hydraulique (§9.3) | `hydraulics.py` | `balance` | fermeture absente, débit négatif, système singulier |
| 6. Bilan matière par espèce (§9.4) | `mass_balance.py` | `transport` | accumulation, mauvais conditionnement |
| 7. Interprétation (§9.5 à §9.7, §9.9) | `solver.py` | — | — |

Unités internes : L, h, g, m², mol. Débits en L/h, concentrations en g/L,
flux de matière en g/h. Les flux continus sont rapportés à l'heure de
production **[D-09]**.

## 9.1 Chimie : des consignes aux concentrations par espèce

| Base | Matière active `m` (g/L) | Contribution à l'espèce `s` (g/L) |
|---|---|---|
| `G_PER_L_ION` | — | `c_s = value` |
| `G_PER_L_PRODUCT` | `m = value × purity` | `c_s = m / M_p × ν_s × M_s` |
| `ML_PER_L_PRODUCT` | `m = value × density × purity` | idem |

Si `M_p` est absent, `M_p = Σ ν_i M_i`, avec l'hypothèse
`PRODUCT_MOLAR_MASS_FROM_IONS`. C'est la division par `M_p` qui manquait dans
la formule de l'archive (chapitre 9 de l'archive). Les contributions de
plusieurs lignes à une même espèce s'additionnent.

Exemple : soude caustique (ρ = 1,33 kg/L, pureté 0,30), 100 mL/L.
`m` = 39,9 g/L, et Na⁺ = 39,9 / 39,997 × 22,99 = **22,934 g/L**. OH⁻, qui
n'est pas conservatif, est exclu.

**Dirichlet par espèce [D-07]** : un bain impose la concentration des seules
espèces de sa composition. Les autres espèces y sont inconnues, ce qui permet
de calculer la pollution d'un bain par le précédent.

## 9.2 Flux

Le réseau est une liste de flux. Plusieurs flux peuvent relier les deux mêmes
bacs.

1. **Entraînement par les pièces** (candidat à la généralisation,
   [qcore 1.5](../../qcore/01-classe-de-problemes.md)). Pour chaque gamme
   d'étapes `t₁ … tₙ` :
   - si `k < n`, un flux `t_k → t_{k+1}` de débit `production_rate ×
     drag_k`, où `drag_k = drag_out_override` de l'étape `k` s'il est
     renseigné, et `drag_out` de la gamme sinon ;
   - si `k = n`, un flux `tₙ → PIECES_OUT`, qui est une frontière ;
   - les pièces entrent **sèches** dans `t₁` (hypothèse
     `ASSUMED_DRY_PARTS_IN`, **[D-01]**) ;
   - si `t_k = t_{k+1}`, aucun flux n'est créé et l'information
     `CONSECUTIVE_SAME_TANK` est émise.

   Chaque étape crée ses propres flux, même si le bac se répète. Leur
   origine `{sequence_id, step_index}` est conservée.
2. **Liaisons** :
   - `MAKEUP` et `TRANSFER` en `FIXED` donnent un débit connu ;
   - en `AUTO`, un débit inconnu, flux de fermeture du bac destinataire ;
   - `OVERFLOW` donne un débit inconnu, flux de fermeture du bac source.
3. **Évaporation** : un flux `bac → ATMOSPHERE` (frontière), de débit
   `model.resolved(bac, "evaporation")`, qui **ne porte pas** les espèces
   (`carries = False`) **[D-06]**.
4. Les **sources d'eau** et les **réseaux** sont des frontières. Les vidanges
   sont traitées à part (§9.6).

## 9.3 Bilan hydraulique → `balance`

- `nodes` = tous les bacs (`PROCESS_BATH`, `RINSE`).
- Flux de fermeture, selon `level_control` :
  - `OVERFLOW` : l'unique liaison `OVERFLOW` sortante (`closure_of` = le bac) ;
  - `MAKEUP_AUTO` : l'unique liaison `AUTO` entrante (`closure_of` = le bac).
- Avant l'appel, `LEVEL_CONTROL_MISMATCH` est émis si :
  - une liaison `AUTO` entre dans un bac en `OVERFLOW` ;
  - ou une liaison `OVERFLOW` sort d'un bac en `MAKEUP_AUTO`.
- Un bac sans flux de fermeture, ou avec plusieurs, est signalé par la
  brique (`CLOSURE_MISSING`, `CLOSURE_DUPLICATE`).

Diagnostics de la brique, avec leurs messages dans le vocabulaire du domaine :

| Code qcore | Message |
|---|---|
| `NEGATIVE_CLOSURE`, `deficit` | « Le bac *X* perd *Y* L/h de plus qu'il ne reçoit : augmentez l'appoint ou passez-le en appoint régulé. » |
| `NEGATIVE_CLOSURE`, `excess` | « Le bac *X* reçoit *Y* L/h de plus qu'il ne perd : il déborderait. » |
| `SINGULAR_BALANCE` | « Les bacs *X, Y* forment une boucle de surverses sans sortie. » |
| `CLOSURE_MISSING` | « Le bac *X* est régulé par surverse mais n'a aucune surverse. » ou « Le bac *X* est en appoint régulé mais aucune arrivée AUTO ne l'alimente. » |
| `CLOSURE_DUPLICATE` | « Le bac *X* a plusieurs arrivées régulées (AUTO) ; une seule est permise. » |

Tolérance : `rel_tol = 1e-9` **[D-08]**.

## 9.4 Bilan matière par espèce → `transport`

Pour chaque espèce suivie `s` :

- `nodes` = tous les bacs ;
- `fixed` contient :
  - les bains de Dirichlet en `s`, à leur consigne (§9.1) ;
  - les sources d'eau, à la valeur de `quality`, ou explicitement 0 avec
    l'hypothèse `ASSUMED_CLEAN_WATER` ;
- les flux sont ceux du §9.2, avec les débits issus de `balance`.
  L'évaporation a `carries = False`.

| Code qcore | Message |
|---|---|
| `ACCUMULATION` | « L'espèce *s* s'accumule dans *X* : aucune sortie liquide ne l'évacue (rejet zéro sans purge). » |
| `ILL_CONDITIONED` | « Le calcul de *s* est numériquement instable. » |
| `UNDETERMINED_VALUE` | « La concentration en *s* de *X* est indéterminée : le bac n'échange aucun liquide porteur. » |

Le code et `data` de la brique sont conservés ; `data.species` est ajouté.
Les contrôles de chaque espèce sont préfixés par sa clé (`Cl-:transport:global`).

Exemple contrôlé (T2, §11.2) :

```
R2 : 215·C2 = 15·C1
R1 : 215·C1 = 15·40 + 200·C2   →   C1 = 600 / (215 − 200·15/215) = 2,98438 g/L ;  C2 = 0,208213 g/L
```

## 9.5 Demande chimique des bains

Pour un bain de Dirichlet en `s`, la demande chimique est
`W_bs = imbalance[bain]` de `transport` (g/h) :

- `W_bs > 0` : apport nécessaire pour maintenir la consigne. Une
  récupération le réduit.
- `W_bs < 0` : avertissement `BATH_ENRICHMENT`. Le bain se concentrerait
  au-delà de la consigne sans purge ni traitement.
- Si une seule ligne de composition fournit `s` à partir d'un produit (et
  aucune ligne en g/L d'espèce), on calcule aussi la consommation de produit
  commercial : `W_bs × M_p / (ν_s × M_s) / purity` (g/h).
- `|W_bs| ≤ 1e-9 × max(1, Σ |flux de s|)` est ramené à 0.

## 9.6 Vidanges périodiques [D-04]

Les vidanges sont hors régime continu. C'est un candidat à la
généralisation ([qcore 1.5](../../qcore/01-classe-de-problemes.md)). Pour
chaque `DUMP` :

- volume annuel : `V_a = volume × volume_fraction × frequency` (L/an) ;
- masse annuelle : `M_as = V_a × C_s`, à la concentration stationnaire
  (hypothèse `DUMP_AT_STEADY_STATE`) ;
- débit moyen : `V_a / operating_hours_per_year`, à titre indicatif.

Ces valeurs sont présentées à part, par réseau.

## 9.7 Agrégations

- **Par bac** : entrées et sorties par type, concentrations
  (`fixed` ou `computed`).
- **Par réseau** :
  - débit ;
  - flux de matière par espèce ;
  - concentration moyenne (si le débit est non nul) ;
  - équivalents (§9.9) ;
  - regroupement par `category`.
- **Sortie des pièces** : débit et flux emportés.
- **Valeurs annuelles** : flux × `operating_hours_per_year`. L'évaporation
  d'une cuve est multipliée par `heated_hours_per_year` s'il est renseigné.
  L'eau évaporée hors production est compensée par de l'eau propre : elle
  compte dans la consommation annuelle d'eau, mais elle n'a aucun effet sur
  les concentrations **[D-09]**.

## 9.8 Modèle d'évaporation [D-10]

C'est la fonction `evaporation(ctx) -> ComputedResult` de
`surface_treatment/evaporation.py`, déclarée dans
`DomainDefinition.computed`. Elle est résolue par qcore
([qcore 4.6](../../qcore/04-manifeste-et-validation.md)), et la même valeur
sert l'inspecteur et le run.

Elle utilise la corrélation de Carrier, retenue par l'ASHRAE pour les plans
d'eau libres :

```
E = 3600 · A · Δp · (0,089 + 0,0782 · v) / Y(T_b) · f_agit · f_couv · k_cal      (L/h)

A      = length × width / 10⁶                                   (m²)
Δp     = a_w · p_sat(T_b) − φ · p_sat(T_a)                      (kPa)
p_sat  = 0,133322 · 10^(8,07131 − 1730,63 / (233,426 + T))      Antoine, eau, 1 à 100 °C (kPa)
Y(T)   = 2501 − 2,361 · T                                       (kJ/kg)
ρ      = 1 kg/L
```

Si `Δp ≤ 0`, alors `E = 0`, avec l'information `CONDENSATION_IGNORED`.

Paramètres provisoires, à caler en phase 4. Ce sont des constantes nommées,
reportées dans `inputs` :

| Ventilation | `v` (m/s) | | Facteur | Valeur |
|---|---|---|---|---|
| `NONE` | 0,1 | | `f_agit` pour `AIR` | 1,5 (Quantum Core) |
| `LATERAL_EXHAUST` | 0,5 | | `f_agit` pour `MECHANICAL` | 1,0 (aucune donnée) |
| `PUSH_PULL` | 1,0 | | `f_couv` avec couvercle | 0,1 (Quantum Core) |
| `CUSTOM` | `air_velocity` | | | |

Ordres de grandeur, pour une ambiance à 20 °C et 50 % d'humidité, avec
`a_w = 1` et `k_cal = 1` :

| T bain (°C) | 20 | 40 | 60 | 80 |
|---|---|---|---|---|
| `NONE` (L/h·m²) | 0,17 | 0,90 | 2,76 | 6,95 |
| `LATERAL_EXHAUST` (L/h·m²) | 0,22 | 1,19 | 3,66 | 9,20 |

**Calage** : la corrélation a été établie pour des piscines, vers 25–30 °C.
Pour des bains chauds et ventilés, elle ne donne qu'un ordre de grandeur. La
procédure est la suivante :

1. relever l'appoint réel de bains dont les seules sorties d'eau sont
   l'évaporation et l'entraînement ;
2. saisir `evaporation_calibration = mesuré / calculé`.

Une mesure disponible pour une cuve passe en mode saisi pour cette cuve.

**Ce que le modèle ne couvre pas** : le bilan thermique (la température est
une donnée), la condensation, la pulvérisation, les ultrasons. Hors de la
plage 1 à 99 °C, la valeur est calculée avec l'avertissement
`EVAPORATION_OUT_OF_RANGE`.

## 9.9 Équivalents

`eq/h = flux / M_s × |z_s|`, sommés séparément pour les cations et les anions
de chaque réseau. C'est une donnée pour un futur pré-dimensionnement de
résines (§4.5), hors V1.

## 9.10 Diagnostics propres au domaine

En plus des codes de qcore ([qcore 5.5](../../qcore/05-briques-de-calcul.md)) :

| Code | Gravité | Statut | Condition |
|---|---|---|---|
| `NO_SEQUENCE` | error | incomplete | Aucune gamme avec au moins une étape |
| `NO_TRACKED_SPECIES` | error | incomplete | Aucune espèce conservative à calculer |
| `INVALID_COMPONENT` | error | incomplete | Ligne de composition incohérente avec sa base |
| `MISSING_REQUIRED_FIELD` (code qcore) | error | incomplete | Exigence conditionnelle : volume si vidange, densité si base mL/L, `operating_hours_per_year` si vidange, débit d'une liaison `FIXED` |
| `MISSING_INPUT` (code qcore) | error | incomplete | Évaporation incalculable : dimension, température ou ambiance absente ; `air_velocity` absente en `CUSTOM` (renvoyée par la fonction dans `missing`) |
| `LEVEL_CONTROL_MISMATCH` | error | inconsistent | §9.3 |
| `BATH_ENRICHMENT` | warning | warning | §9.5 |
| `NON_CONSERVATIVE_SPECIES_SKIPPED` | warning | warning | §8.7 |
| `EVAPORATION_OUT_OF_RANGE` | warning | warning | §9.8 |
| `FIELD_IGNORED` (code qcore) | warning | warning | Évaporation d'un **bain** ignorée ; pour un rinçage, hypothèse seulement |
| `ASSUMED_DRY_PARTS_IN`, `ASSUMED_CLEAN_WATER`, `PRODUCT_MOLAR_MASS_FROM_IONS`, `DUMP_AT_STEADY_STATE`, `DEFAULT_TRACKED_SPECIES`, `ASSUMED_AMBIENT_TEMPERATURE`, `ASSUMED_WATER_ACTIVITY`, `ASSUMED_DEFAULT_VENTILATION`, `EVAPORATION_UNCALIBRATED` | info | hypothèses | Hypothèse appliquée. Une hypothèse de même code et même message n'apparaît qu'une fois, avec tous les objets concernés dans `refs` |
| `CONDENSATION_IGNORED`, `CONSECUTIVE_SAME_TANK`, `TANK_NOT_IN_ANY_SEQUENCE`, `UNUSED_NODE` | info | — | Signalement |

## 9.11 Forme de `results`

Exemple abrégé, sur T2 (les identifiants sont ceux de l'étude). `source` et
`target` désignent un nœud (`{"kind": "node", "id": …}`) ou une frontière
(`{"kind": "boundary", "id": "PIECES_OUT" | "ATMOSPHERE"}`). Identifiants de
flux : `e<liaison>`, `d<gamme>.<étape>` (entraînement), `v<bac>` (évaporation).

```json
{
  "units": {"flow": "L/h", "concentration": "g/L", "mass_flux": "g/h", "annual_volume": "L/an",
            "annual_mass": "g/an", "equivalents": "eq/h"},
  "species": [{"id": 12, "key": "Cl-", "charge": -1, "molar_mass": 35.45}],
  "tanks": [{"node_id": 3, "name": "P", "type": "PROCESS_BATH",
             "inflows": [{"id": "e7", "kind": "MAKEUP", "source": {"kind": "node", "id": 1}, "flow": 15.0}],
             "outflows": [{"id": "d11.0", "kind": "DRAG_OUT", "target": {"kind": "node", "id": 4}, "flow": 15.0}],
             "evaporation": {"value": 10.0, "origin": "entered"},
             "concentrations": {"Cl-": {"value": 40.0, "origin": "fixed"}}}],
  "flows": [{"id": "d11.0", "kind": "DRAG_OUT", "source": {"kind": "node", "id": 3},
             "target": {"kind": "node", "id": 4}, "flow": 15.0, "mass_flux": {"Cl-": 600.0},
             "origin": {"sequence_id": 11, "step_index": 0}}],
  "baths": [{"node_id": 3, "name": "P", "chemical_demand": {"Cl-": 570.156}, "product_demand": {}}],
  "networks": [{"node_id": 2, "name": "Réseau", "category": "PHYSICO_CHEMICAL", "flow": 190.0,
                "mass_flux": {"Cl-": 567.033}, "mean_concentration": {"Cl-": 2.984384},
                "equivalents": {"cations": 0.0, "anions": 15.995}}],
  "pieces_out": {"flow": 15.0, "mass_flux": {"Cl-": 3.12319}},
  "dumps": [{"edge_id": 20, "source": 4, "network": 2, "annual_volume": 26000.0, "mean_flow": 6.5,
             "annual_mass": {"Cl-": 77594.0}}],
  "totals": {"makeup": 215.0, "evaporation": 10.0, "to_networks": 190.0, "pieces_out": 15.0,
             "annual": {"makeup": 860000.0, "evaporation": 40000.0, "to_networks": 786000.0,
                        "pieces_out": 60000.0}}
}
```

- `concentrations[s].origin` : `fixed` (consigne ou eau), `computed`, ou
  `undetermined` (valeur `null`, avec `UNDETERMINED_VALUE`).
- `mass_flux` n'est donné que pour les flux qui portent les espèces :
  l'évaporation n'en a pas.
- `product_demand[s]` = `{"product_id", "product_key", "value"}` (g/h), quand
  la règle du §9.5 s'applique.
- `totals.annual` n'existe que si `operating_hours_per_year` est renseigné
  (§9.7). `totals.annual.to_networks` inclut le volume des vidanges.

Ce schéma est versionné par `engine_version`. Toute modification incrémente
cette version et doit s'accompagner de la mise à jour de `ResultsReport`
(§10.2).

## 9.12 Corrections par rapport aux projets antérieurs

| # | Défaut constaté | Où | Correction | Test |
|---|---|---|---|---|
| 1 | Entraînement compté deux fois dans la diagonale | quantum-st `matrix_builder.py` | Un seul terme de sortie par bac (`transport`) | T2 |
| 2 | Un seul flux par couple de bacs (`nx.DiGraph`) : les flux s'écrasent | quantum-st `workshop.py` | Liste de flux (§9.2, qcore A-06) | T7 |
| 3 | Adaptateur incompatible : tous les nœuds deviennent `STORAGE`, sans flux | quantum-core `adapter_quantum_st.py` | Solveur sur un `ProjectModel` typé | §11.4 |
| 4 | Un bac répété dans une gamme n'est compté qu'une fois | quantum-h2o `calculator.ts` | Chaque étape crée ses flux | T6 |
| 5 | Évaporation annuelle `NaN` | quantum-h2o `calculator.ts` | Totaux calculés à partir des flux ; test de finitude | T10 |
| 6 | Formules d'évaporation sans base physique (`S·ΔT·0,05` ; `k·A·(T−50)/10`, nulle sous 50 °C) ; ventilation ignorée | quantum-h2o, quantum-st | Corrélation par pression de vapeur et vitesse d'air, avec calage (§9.8) | T13 |
| 7 | Conversion produit → ion sans division par la masse molaire | archive, ch. 9 | §9.1 | T8 |
| 8 | H⁺ et OH⁻ conservatifs ; acide borique mal décomposé | `chemical_database.json` | **[D-06]**, §8.7 | T9 |
| 9 | Hydraulique par point fixe en 20 itérations | quantum-h2o | Résolution directe (`balance`) | T5 |
| 10 | Repli silencieux en cas de cycle | quantum-core `orchestrator.py` | Diagnostic explicite | T11 |
| 11 | Retour pompé vers un bain non modélisé | archive, blog | Liaison `TRANSFER` | T2 |
| 12 | Vidanges mêlées aux flux continus | quantum-h2o | Traitement séparé **[D-04]** | T12 |
| 13 | Affirmations du blog fausses (« −45 % », 5,45 → 4,28 g/L) | `archives/blog/` | Cas recalculés | T3 |
