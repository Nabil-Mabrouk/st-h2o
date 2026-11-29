---
title: "Tuto #1 : Modéliser un rinçage simple"
slug: "tuto-rincage-simple"
excerpt: "Le b.a.-ba du calcul de pollution : un bain, un rinçage, un débit."
published: true
tags: "Débutant, Calcul, Hydraulique"
---

# Tutoriel 1 : La loi de dilution

Dans ce premier exemple, nous allons valider le calcul le plus simple :
1. **Process :** Un bain de dégraissage à 50 g/L de soude ($OH^-$).
2. **Gamme :** 10 $m^2/h$ avec un entraînement de 0.1 $L/m^2$ ($Q_e = 1$ L/h).
3. **Rinçage :** Alimenté par 100 L/h d'eau propre ($Q_w$).

### Prédiction Mathématique
Le facteur de dilution est $F_d = 100 / 1 = 100$.
La concentration théorique est $C_{rinçage} = 50 / (1 + 100) = \mathbf{0.495 \text{ g/L}}$ (soit 495 mg/L).

**Action :** Créez cette ligne dans QuantumH2O et vérifiez que l'onglet Analyse affiche bien 495 mg/L d'ions $OH^-$.