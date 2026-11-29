---
title: "Transparence Algorithmique : Comment QuantumH2O résout vos équations de pollution"
slug: "algorithme-resolution-matricielle"
excerpt: "Une plongée dans le code pour comprendre comment nous passons de votre dessin de ligne à une matrice de transport de masse exacte."
published: true
tags: "Algorithme, Ingénierie, Open-Science, Mathématiques"
---

# L'Algorithme de QuantumH2O : Ouvrir la boîte noire

Pour un ingénieur, un résultat n'a de valeur que s'il est vérifiable. C'est pourquoi nous avons choisi de ne pas utiliser de "simulation statistique", mais une **résolution déterministe par algèbre linéaire**. 

Voici les 4 étapes que parcourt le moteur à chaque calcul.

## Étape 1 : La Dissociation Chimique
Avant de calculer les flux, le moteur transforme vos produits commerciaux en **sources d'ions**. Pour chaque bain de process, nous calculons la masse brute de chaque ion ($g/L$) :

$$C_{ion} = \frac{\text{Conc}_{produit} \cdot \text{Densité} \cdot \text{Pureté} \cdot \text{Coeff}_{\text{stœchio}} \cdot \text{MasseMolaire}}{100}$$

Cette étape garantit que si deux produits différents apportent le même ion (ex: Nickel), leur contribution est cumulée.

## Étape 2 : L'Équilibre Hydraulique
Le logiciel résout ensuite le bilan de volume. Contrairement à un simple tableur, QuantumH2O gère les cascades récursives. 
*   Il calcule les entrées (eau neuve + cascades aval + entraînement).
*   Il soustrait les pertes (évaporation + pompage de récupération).
*   Le résultat est le **débit de surverse ($Q_{over}$)** réel de chaque bac.

## Étape 3 : La Construction de la Matrice
Pour chaque ion, le moteur construit une matrice $A$ où chaque ligne représente un bac de rinçage.

*   **La Diagonale ($A_{ii}$)** : Représente la "fuite" de masse totale du bac (ce qui part au réseau, ce qui part au bac suivant par les pièces, et ce qui est pompé pour l'évaporation).
*   **Les coefficients hors-diagonale ($A_{ij}$)** : Représentent les apports venant des autres rinçages (cascades ou retour de pièces).
*   **Le vecteur $B$** : Contient les apports de masse provenant des bains de **Process** (les valeurs connues).

## Étape 4 : Élimination de Gauss-Jordan
Le système $Ax = B$ est résolu à l'aide d'un algorithme d'élimination de Gauss avec pivotage partiel. Cette méthode est préférée car elle reste stable même si vous configurez des débits très faibles (proche de zéro).

### Pourquoi est-ce plus fiable ?
1.  **Instantanéité** : Pas de temps de convergence, le résultat est calculé en une fraction de seconde.
2.  **Précision** : Les erreurs d'arrondis sont minimes par rapport aux méthodes itératives.
3.  **Transparence** : Chaque équation peut être extraite et vérifiée à la main par l'utilisateur.

> **Le saviez-vous ?** QuantumH2O est l'un des rares logiciels capables de résoudre nativement des boucles de rétroaction complexes, comme lorsqu'un rinçage n°3 alimente un rinçage n°1 pour compenser l'évaporation d'un bain intermédiaire. 