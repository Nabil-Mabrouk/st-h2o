# qcore 1 — Classe de problèmes

qcore est un noyau qui sert à construire des applications d'ingénierie
destinées à remplacer des classeurs Excel. Ce chapitre dit quels problèmes il
sait représenter et résoudre, quels problèmes il laisse de côté, et comment
on décide qu'un concept a sa place dans le noyau.

## 1.1 Problèmes visés

Les études visées ont une forme commune, que les tableurs traitent mal (copies
de formules, références de cellules fragiles, hypothèses invisibles) :

1. **Un réseau d'équipements.** Des éléments typés portent des propriétés
   (dimensions, consignes, températures…). Ils sont regroupés en systèmes
   ordonnés.
2. **Des liaisons orientées** entre ces éléments. Chacune transporte un flux,
   connu ou à calculer.
3. **Des séquences.** Ce sont des parcours ordonnés d'objets (charges,
   produits, lots) à travers les équipements, avec une cadence.
4. **Une bibliothèque de référence.** Ce sont des données réutilisables d'une
   étude à l'autre (matériaux, fluides, produits, catalogues), éventuellement
   composées les unes des autres.
5. **Des grandeurs dérivées.** Elles se déduisent des propriétés par une
   corrélation (pertes, débits de fuite, surfaces…), mais une mesure doit
   pouvoir les remplacer.
6. **Des bilans en régime stationnaire** :
   - conservation d'une grandeur sur le réseau (débit, masse, énergie) ;
   - transport d'une grandeur portée par les flux (teneur, température,
     humidité), avec des valeurs imposées en certains nœuds.
7. **Des résultats traçables.** Chaque résultat est rattaché aux entrées,
   aux hypothèses et à la version du moteur qui l'ont produit. Il est
   signalé comme périmé dès que les entrées changent.

## 1.2 Forme mathématique

Une étude se ramène à un graphe orienté `G = (N, E)`, avec plusieurs flux
possibles entre deux mêmes nœuds. Pour une grandeur conservée, chaque nœud
interne vérifie :

```
Σ flux entrants − Σ flux sortants = 0
```

Un seul flux par nœud est inconnu : c'est le **flux de fermeture**, choisi par
le domaine. Pour une grandeur transportée, chaque nœud est parfaitement
mélangé. Sa valeur est soit imposée, soit inconnue, et ses sorties la portent.
Dans les deux cas, on obtient des systèmes linéaires (qcore 5).

Un domaine peut ajouter ses propres calculs, y compris non linéaires, dans
son solveur. Les briques de qcore couvrent le cas linéaire et stationnaire, le
plus fréquent.

## 1.3 Hors du champ de qcore

- La simulation dynamique (évolution dans le temps, régimes transitoires).
- La mécanique des fluides numérique et les éléments finis.
- L'optimisation automatique et le dimensionnement par recherche.
- Le calcul stochastique ou probabiliste.
- La conformité réglementaire et la certification de résultats.

Un domaine peut traiter ces sujets lui-même. qcore ne les rend pas plus
faciles, et ne doit pas les rendre plus difficiles.

## 1.4 Domaines témoins

Avec un seul domaine réel, on ne peut pas prouver qu'un concept est générique.
On le teste donc sur **deux domaines témoins**, décrits sur papier et non
implémentés. Si un concept ne s'exprime pas naturellement dans les deux, il ne
monte pas dans le noyau.

| Concept qcore | Témoin A — énergie thermique d'atelier | Témoin B — air comprimé |
|---|---|---|
| Système | Zone de production | Réseau d'une usine |
| Nœud | Four, étuve, échangeur, chaudière | Compresseur, sécheur, réservoir, poste consommateur |
| Liaison | Conduite de fluide caloporteur, gaine d'air | Tronçon de tuyauterie |
| Séquence, étape | Parcours d'une charge à travers les fours | Peu pertinent : la séquence est **facultative** |
| Bibliothèque, composition | Matériaux, fluides ; mélange eau-glycol | Catalogue de compresseurs et d'outils ; équipement d'un poste |
| Champ calculé surchargeable | Pertes par les parois `U·S·ΔT` | Débit de fuite selon diamètre et pression |
| Bilan conservatif, flux de fermeture | Débit de fluide ; débit de bouclage de la pompe | Débit d'air ; production du compresseur de régulation |
| Transport | Température de mélange (enthalpie) | Humidité de l'air (point de rosée) |
| Valeur imposée | Consigne de température d'une étuve | Humidité en sortie de sécheur |
| Déséquilibre d'un nœud imposé | Puissance de chauffe nécessaire | Eau à extraire par le sécheur |
| Vues | Synoptique par zone, tableau des équipements | Synoptique du réseau, tableau des consommateurs |

## 1.5 Règle de promotion dans le noyau

Un concept entre dans qcore si et seulement si :

1. il s'exprime dans les deux domaines témoins (§1.4) ;
2. il se décrit sans aucun terme métier (§1.6) ;
3. il est utilisé par au moins un domaine réel.

Un concept qui ne remplit pas les deux premières conditions reste dans son
domaine, avec la mention « **candidat à la généralisation** » dans la
documentation du domaine. Il est réexaminé à l'arrivée de chaque nouveau
domaine réel.

Candidats actuellement recensés :

| Candidat | Raison de l'attente |
|---|---|
| Flux induits par une séquence (un objet qui passe d'un nœud à l'autre emporte une part de la grandeur suivie) | Plausible pour le témoin A (des charges chaudes emportent de la chaleur), mais pas pour le témoin B. |
| Opérations périodiques hors régime continu (purges, renouvellements, cycles) | Leur traitement correct est un problème dynamique (§1.3) ; la forme simplifiée retenue par un domaine n'est pas encore générale. |

## 1.6 Règle de vocabulaire

- Ni le code ni la documentation de qcore n'emploient de terme propre à un
  domaine.
- Chaque domaine déclare son **lexique**, la liste de ses termes métier, dans
  son code (`<domaine>/lexicon.py`) et dans sa documentation.
- Un test fait échouer la suite si un terme d'un lexique apparaît dans
  `app/domain/qcore/`, `frontend/src/domain/qcore/` ou `docs/qcore/`
  (qcore 8).
- Les exemples de la documentation de qcore sont pris dans les domaines
  témoins ou sont abstraits.

## 1.7 État de la généricité

Les briques de qcore ont été dessinées en même temps que le premier domaine
réel. Les points suivants doivent être confirmés par le deuxième domaine
réel :

- l'unicité du flux de fermeture par nœud, qui pourrait devoir s'étendre à
  plusieurs grandeurs conservées couplées ;
- le comportement par défaut d'un champ calculé (calcul automatique si aucun
  mode n'est choisi, qcore 4.6) ;
- la portée des vues génériques (synoptique ordonné, tableau de série).
