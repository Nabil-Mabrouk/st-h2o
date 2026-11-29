---
title: "Évaporation et Recyclage : Vers le Rejet Zéro (ZLD)"
slug: "evaporation-compensation-zld"
excerpt: "Comment utiliser l'évaporation naturelle de vos bains chauds pour recycler vos eaux de rinçage et réduire vos rejets."
published: true
tags: "Ingénierie, ZLD, Évaporation, Recyclage"
image: "images/default.png"
---

*L'Évaporation : Une opportunité pour le recyclage*

Dans un atelier de traitement de surface, la chaleur est souvent vue comme un coût. Pourtant, un bain chaud (ex: Zinc-Nickel à 60°C) qui évapore de l'eau crée un "vide" que nous pouvons exploiter.

QuantumH2O vous permet désormais de choisir la source de compensation de ce volume :

1. **Eau Propre (Défaut) :** On remet de l'eau neuve. Le bilan de pollution reste classique.
2. **Compensation par Rinçage :** On pompe dans le rinçage le plus pollué pour compléter le bain.

## Exemple manuel : Calcul de l'impact du recyclage

### Configuration :

*   **Bain de Nickel (P) :** Température 60°C, Évaporation $Q_{evap} = 30$ L/h. Concentration $C_P = 60$ g/L.
*   **Rinçage (R) :** Débit d'eau propre entrant $Q_w = 100$ L/h. Débit d'entraînement des pièces $Q_e = 10$ L/h.

### Scénario 1 : Compensation par Eau Propre

Le débit sortant du rinçage vers la station ($Q_{over}$) est : $Q_w + Q_e = 110$ L/h.
La concentration à l'équilibre est :

$$C_R = (Q_e \cdot C_P) / (Q_w + Q_e) = (10 \cdot 60) / 110 = \mathbf{5,45 \text{ g/L}}$$

### Scénario 2 : Compensation par le Rinçage R

Le bain de Nickel "aspire" 30 L/h du rinçage R.
Le débit sortant du rinçage vers la station ($Q_{over}$) diminue : $110 - 30 = \mathbf{80 \text{ L/h}}$.

La concentration à l'équilibre devient :

$$C_R = (Q_e \cdot C_P) / (Q_w + Q_e + \mathbf{Q_{evap}}) = 600 / (100 + 10 + \mathbf{30}) = \mathbf{4,28 \text{ g/L}}$$

### Conclusion :

En recyclant l'eau de rinçage pour compenser l'évaporation :

1. On réduit le volume de rejet de **30 L/h** (économie de traitement).
2. On réduit la concentration du rinçage de **21%** (meilleure qualité de pièce).
3. On remet les ions précieux (Nickel) directement dans le bain (économie de produit chimique).

C'est le principe du **Rinçage Mort** ou de la boucle fermée.