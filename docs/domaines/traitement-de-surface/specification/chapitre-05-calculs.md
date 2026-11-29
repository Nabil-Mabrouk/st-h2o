# Chapitre 5 — Bilans hydrauliques et matière

## 5.1 Finalité et limites

Le calcul vise à estimer les débits, concentrations et charges transférés dans
une configuration de ligne, pour un ensemble d'entrées et d'hypothèses donné.
Il ne certifie pas à lui seul un dimensionnement d'usine ni une conformité
réglementaire.

Les résultats ne doivent être qualifiés d'état stationnaire que si le modèle
et les données permettent de résoudre un bilan stationnaire cohérent. Un
système non déterminé, incohérent ou numériquement non résolu doit produire un
diagnostic explicite, et non des valeurs inventées.

## 5.2 Débit entraîné par les pièces

Lorsqu'une gamme fournit une cadence surfacique et un entraînement surfacique
compatible, le débit entraîné est leur produit après conversion des unités :

`Q_entraîné = cadence_surfacique × entraînement_par_surface`

Le résultat est un débit volumique. Le calcul doit préciser la période (par
exemple heure ou jour) et l'unité d'entraînement. Si l'entraînement varie
selon l'étape ou le sens du transfert, une valeur par gamme ne suffit pas :
cette variation est à spécifier.

## 5.3 Bilan hydraulique d'un bac

Pour chaque bac, le modèle comptabilise séparément :

- les appoints d'eau ;
- les entrées par entraînement des pièces ;
- les cascades entrantes ;
- les autres pompages ou transferts entrants ;
- les sorties par entraînement ;
- les surverses ;
- les pompages de récupération ;
- l'évaporation et les autres pertes ;
- les vidanges périodiques, séparées des flux continus.

À l'équilibre, la somme des entrées et celle des sorties doivent respecter la
conservation volumique dans le cadre des hypothèses retenues. Le débit de
surverse ne doit pas être calculé en ignorant les autres entrées ou sorties.
Les unités et le traitement des vidanges périodiques doivent être uniformisés
avant toute agrégation.

## 5.4 Bilan de matière par espèce suivie

Pour chaque ion ou polluant modélisé, le moteur comptabilise les apports de
matière apportés par les bains, les pièces, les cascades et les pompages, ainsi
que les sorties vers les autres bacs, les réseaux et les vidanges.

Pour un flux homogène, la charge massique est le produit du débit volumique et
de la concentration, après harmonisation des unités. Le bilan stationnaire
doit conserver la masse pour chaque espèce suivie. Un transfert d'eau sans
espèce et un transfert de matière associé à cette eau ne doivent pas être
confondus.

Les concentrations inconnues des rinçages peuvent dépendre les unes des
autres, notamment dans les cascades et boucles de recyclage. Le modèle doit
résoudre les dépendances définies par la configuration ou signaler qu'il ne
peut pas établir de solution valide.

## 5.5 Cascades et boucles

Le modèle doit représenter les cascades entre bacs et les retours utilisés
pour compenser un bain. Les cycles de transfert doivent être traités comme un
réseau de dépendances, pas comme une séquence arbitraire déterminée par l'ordre
d'affichage des bacs.

La méthode numérique, ses tolérances, son comportement aux débits nuls et le
traitement des systèmes singuliers doivent être définis et testés avant
d'affirmer une précision ou une convergence donnée. Les anciennes archives
mentionnent une résolution matricielle, mais ne constituent pas une
spécification suffisante de l'algorithme.

> **Réalisation** : l'algorithme retenu (résolution linéaire directe,
> d'abord hydraulique puis matière espèce par espèce), ses tolérances et le
> traitement des cas singuliers sont fixés au
> [chapitre 9](../09-moteur-de-calcul.md). Ces choix sont
> provisoires et consignés en D-08 ([journal des décisions](../decisions.md)).

## 5.6 Récupération et évaporation

La compensation d'un bain par une eau de rinçage déplace à la fois un débit
d'eau et les espèces présentes dans cette eau. Le calcul doit :

1. retirer le débit pompé du bilan hydraulique de sa source ;
2. l'ajouter au bilan hydraulique du bain destinataire ;
3. transférer la matière à la concentration calculée de la source ;
4. refléter les effets sur les surverses et les charges envoyées aux réseaux.

Une compensation par eau propre n'apporte pas de matière dissoute sauf si la
composition de cette eau est renseignée. Évaporation, entraînement liquide et
vidange sont des phénomènes distincts et ne doivent pas être agrégés sans
hypothèse explicite.

## 5.7 Vérifications minimales

Avant calcul, vérifier les unités, les signes et les références de chaque flux,
la cohérence des étapes et l'existence des données requises. Après calcul,
vérifier les bilans résiduels d'eau et de matière selon une tolérance
documentée. Toute donnée supposée doit être visible comme telle dans le
résultat.
