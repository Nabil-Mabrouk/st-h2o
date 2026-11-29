---
title: "Tutoriel : Simuler une Ligne à Rejet Réduit (Récupération d'Évaporation)"
slug: "tuto-simulation-eco-conception"
excerpt: "Cas pratique d'une cascade double avec compensation d'évaporation. Apprenez à quantifier vos économies d'eau et de chimie."
published: true
tags: "Tutoriel, Eco-conception, Simulation, ZLD"
image: "images/default.png"
---

*Étude de cas : Optimisation d'une ligne de Nickel*

Dans ce tutoriel, nous allons modéliser une configuration classique mais optimisée : une cuve de process suivie d'une cascade double de rinçage, où l'évaporation du bain chaud est compensée par le rinçage le plus pollué.

## 1. Les Données d'Entrée

### A. Le Bain de Process (Poste 1)

*   **Chimie :** Contient des chlorures ($Cl^-$) à une concentration de **40 g/L**.
*   **Thermique :** Le bain est chauffé et évapore **10 L/h** ($Q_{evap}$).
*   **Optimisation :** Au lieu de compléter le niveau avec de l'eau neuve, nous configurons QuantumH2O pour puiser ces 10 L/h dans le **Rinçage 1**.

### B. La Gamme de Production

*   **Cadence :** 50 $m^2/h$.
*   **Entraînement (Drag-out) :** 0,3 $L/m^2$.
*   **Calcul du flux polluant ($Q_e$) :** $50 \times 0,3 = \mathbf{15 \text{ L/h}}$. Chaque heure, 15 litres de liquide passent d'un bac au suivant.

### C. Le Système de Rinçage (Postes 2 et 3)

*   **Structure :** Cascade double (Rinçage 2 $\rightarrow$ Rinçage 1).
*   **Appoint d'eau :** Le Rinçage 2 reçoit **200 L/h** d'eau déminéralisée.

---

## 2. Analyse Hydraulique : Où va l'eau ?

Avant de calculer la chimie, QuantumH2O résout le bilan volumique.

1.  **Rinçage 2 (Le plus propre) :**

    *   Entrée : 200 L/h (Eau) + 15 L/h (Pièces) = 215 L/h.
    *   Sortie : 15 L/h (Pièces vers Rinçage 1) + **200 L/h (Surverse vers Rinçage 1)**.

2.  **Rinçage 1 (Le plus sale) :**

    *   Entrée : 200 L/h (Cascade du R2) + 15 L/h (Pièces du Process) = 215 L/h.
    *   Sortie : 15 L/h (Pièces vers R2) + 10 L/h (Pompe de récupération vers Process) + **190 L/h (Surverse vers le réseau)**.

> **Note d'ingénieur :** On remarque que le débit rejeté à la station (190 L/h) est inférieur au débit d'eau propre introduit (200 L/h). Nous avons "sauvé" 10 L/h.

---

## 3. La Résolution Matricielle

Le moteur de calcul construit le système d'équations suivant pour l'ion $Cl^-$ :

$$
\begin{cases}
15 \cdot 40 + 200 \cdot C_2 = (15 + 190 + 10) \cdot C_1 & \text{(Bilan Rinçage 1)} \\
15 \cdot C_1 = (15 + 200) \cdot C_2 & \text{(Bilan Rinçage 2)}
\end{cases}
$$

En résolvant ce système, QuantumH2O obtient les concentrations précises à l'équilibre.

---

## 4. Résultats de la Simulation

Voici ce que vous obtenez dans l'onglet **Analyse & Pollution** :

| Poste | Rôle | Débit de sortie | Concentration $Cl^-$ |
| :--- | :--- | :--- | :--- |
| **Cuve Process** | Source | 0 L/h (Circuit fermé) | **40,0 g/L** |
| **Rinçage 1** | Récupération | 190 L/h (vers réseau) | **2,98 g/L** |
| **Rinçage 2** | Rinçage Final | 200 L/h (vers R1) | **0,21 g/L (208 mg/L)** |

### Bilan Station de Traitement (STEP)
Le réseau collecteur reçoit un flux de **190 L/h** chargé à **2984 mg/L** de Chlorures, soit une masse de **567 g/h**.

---

## 5. Interprétation Technique

### L'intérêt de la récupération
Sans la pompe de récupération (compensation par eau propre), le Rinçage 1 serait monté à **5,45 g/L**. En utilisant l'évaporation comme force motrice pour le recyclage, nous avons réduit la pollution du premier rinçage de **45%** et diminué le volume d'effluent de **5%**.

### Qualité finale
Le dernier rinçage présente une concentration de **208 mg/L**. Si votre cahier des charges impose moins de 100 mg/L pour éviter les auréoles au séchage, QuantumH2O vous suggère deux leviers :
1.  Augmenter légèrement le débit d'eau de rinçage.
2.  Ajouter un troisième bac en cascade pour diviser encore par 10 la pollution finale.

**Prêt à tester ce scénario ?** Configurez votre ligne dans l'onglet Layout et observez l'impact de vos réglages en temps réel !