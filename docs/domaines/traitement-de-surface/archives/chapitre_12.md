Thinking Process:

1.  **Analyze the Request:**
    *   **Goal:** Write Chapter 11 of "QuantumH2O".
    *   **Context:**
        *   All data is available: Physical Line (Tanks), Chemistry, Networks, Logical Process (Gammas).
        *   Missing: The **Calculation Engine**. We need to turn this data into results (Flow rates, Pollution loads).
    *   **Subject:** "Le Moteur de Calcul (L'Algorithme)".
    *   **Key Concepts:**
        *   Structure of the engine (Pure TypeScript functions).
        *   Step 1: Calculate "Drag-out" flow (Entraînement) for each step of each gamma.
        *   Step 2: Propagate pollution concentration.
        *   Step 3: Aggregate results by Tank and by Network.
        *   Tests: Writing a unit test to verify the logic.

2.  **Determine Structure of Chapter 11:**
    *   **Introduction:** The "Black Box". Inputs -> Math -> Outputs.
    *   **Section 1: Data Structures for Calculation:**
        *   We need formatted input types (don't rely strictly on Prisma types, define pure Calculation interfaces).
    *   **Section 2: The Algorithm (Step-by-Step):**
        *   *Concept:* Iterative calculation or Matrix calculation?
        *   *Simplification for Tutorial:* Iterative.
        *   Logic:
            1.  For each Gamma, iterate through steps.
            2.  Step N (Tank A) -> Step N+1 (Tank B).
            3.  Flux = Surface (m²/h) * DragOut (L/m²) = Volume (L/h).
            4.  Pollution Load = Flux (L/h) * Concentration of Tank A (g/L).
            5.  Add this load to Tank B's input.
    *   **Section 3: Coding the Engine (`src/lib/engine.ts`):**
        *   `calculatePollution(line, gammas)`.
        *   Return: A map of `tankId -> { flowIn, pollutionIn }`.
    *   **Section 4: Aggregating by Network:**
        *   Summing up flows for "Acid Network", "Alkaline Network".
    *   **Section 5: Testing (Vitest):**
        *   Crucial for engineering software. Write a test case.

3.  **Refining the Logic (The Math):**
    *   *Input:* `Gamma` has `surfacePerDay`. `Step` connects `Tank A` -> `Tank B`.
    *   *Source of Pollution:* The Active Bath.
    *   *Scenario:*
        *   Step 1: Degreasing (Active Bath, Conc 10%).
        *   Step 2: Rinse 1.
    *   *Calculation:*
        *   Flux from 1 to 2 = Surface * DragOut.
        *   Pollutant Mass from 1 to 2 = Flux * Conc(Tank 1).
        *   Tank 2 (Rinse) receives this mass.
        *   If Tank 2 overflows to Tank 1 (Counter-flow), this is hydraulic, handled separately.
    *   *Wait:* The user asked for "Zero Discharge" dimensioning.
    *   We need to calculate **What ends up in the Networks**.
    *   *Network Inputs:*
        1.  **Dumping (Vidange):** Volume Tank * Frequency (maintenance). (Let's ignore frequency for now, focusing on Rinsing/Flow).
        2.  **Rinsing Overflow:** The water entering the rinse *leaves* the rinse towards the network (or next tank).
    *   *Hydraulic Balance:*
        *   Tank Input = Fresh Water + Compensation + Cascade In + Drag-in.
        *   Tank Output = Drag-out + Evaporation + Cascade Out + Network Out.
        *   At steady state: Input = Output.
        *   So: Network Out = Fresh + Cascade In + Drag In - Evap - Drag Out - Cascade Out.

4.  **Drafting Content - Section by Section:**

    *   *Title:* Chapitre 11 : Le Moteur de Calcul (Algorithmes et Bilan).
    *   *Intro:* Turning data into engineering values.

    *   *Step 1: The Engine File (`src/lib/engine/calculator.ts`):*
        *   Define `InputData` interface.
        *   Define `ResultData` interface.

    *   *Step 2: The Core Logic (Hydraulic Balance):*
        *   We need to solve the balance for each tank.
        *   Since it can be circular (loops), iterative solver is best, but for standard lines, a topological sort or simple pass works.
        *   *Simplified Logic for Tutorial:*
            1.  Calculate **Drag-in** for every tank (Sum of all gammas passing through).
            2.  Calculate **Water Balance** (Fresh + Drag-in = Total In).
            3.  Calculate **Pollution Balance**.

    *   *Step 3: The Code:*
        *   Function `calculateProjectBalance`.
        *   Iterate gammas to find drag-out flows.
        *   Assign loads to tanks.
        *   Sum up by Network.

    *   *Step 4: Unit Testing:*
        *   Briefly mention creating a test file.

5.  **Refining the "Pollution" Logic:**
    *   If Tank A is 100g/L. Drag-out is 1 L/h.
    *   Tank B (Rinse) receives 100g/h of pollutant.
    *   Tank B has fresh water flow of 100 L/h.
    *   Concentration Tank B = 100g / 100L = 1g/L.
    *   This concentration is then dragged out to Tank C.
    *   *Complexity:* This requires solving linear equations if there are loops.
    *   *Decision:* For Chapter 11, we will implement the **Mass Balance of the first transfer** (Active -> Rinse 1). Recursive calculation (Rinse 1 -> Rinse 2) is advanced but I will hint at it. We will focus on calculating the **Total Pollution sent to the Station**.

6.  **Writing the content (French):**
    *   Clear separation between "Flow" (Hydraulics) and "Load" (Pollution).

7.  **Self-Correction:**
    *   The user wants "Dimensioning". The most important output is: **Total Flow per Network** and **Total Load per Network**.
    *   I will structure the output object to match this: `networks: { [id]: { flow: number, load: number } }`.

8.  **Final Polish:** Code comments explaining the math.

---

Voici le **Chapitre 11**. C'est le cerveau de l'application.

L'interface graphique est terminée. Nous allons maintenant écrire le code TypeScript pur qui prend toutes les données (Bacs, Gammes, Chimie) et calcule ce qui nous intéresse : **Quelle quantité d'eau et de pollution arrive à la station ?**

---

# Chapitre 11 : Le Moteur de Calcul (Algorithmes et Bilan)

Le moteur de calcul doit être indépendant de l'interface utilisateur. C'est une fonction pure : elle prend des données en entrée (JSON) et renvoie des résultats en sortie (JSON). Cela permet de le tester facilement sans lancer le navigateur.

Nous allons calculer deux choses :
1.  **Le Bilan Hydraulique :** Combien d'eau circule ?
2.  **Le Bilan Matière (Pollution) :** Quelle masse de polluant est transférée ?

### 11.1 Structure du Moteur

Créez un dossier `src/lib/engine/` et un fichier `types.ts` :

```typescript
// src/lib/engine/types.ts

// Représentation simplifiée d'un Bac pour le calcul
export interface EngineTank {
  id: string;
  volume: number;
  // Hydraulique
  freshWaterFlow: number; // L/h
  rinsingNetworkId: string | null;
  // Chimie
  bathConcentration: number; // % (0 si eau pure)
  chemicalId: string | null;
}

export interface EngineGamma {
  id: string;
  surfacePerDay: number; // m²/jour
  dragOut: number; // L/m² (Entraînement)
  steps: { tankId: string; order: number }[];
}

export interface EngineNetworkResult {
  networkId: string;
  totalFlow: number; // L/h
  pollutionLoad: number; // Unité arbitraire de pollution (ex: g/h équivalent produit)
}
```

### 11.2 L'Algorithme de Calcul

Créez le fichier `src/lib/engine/calculator.ts`.

L'algorithme fonctionne en 3 étapes :
1.  **Calcul des Flux d'Entraînement (Drag-out) :** On parcourt chaque gamme pas à pas. Si une pièce passe du Bac A au Bac B, elle transporte du liquide.
2.  **Calcul de la Pollution :** Si le Bac A est un bain actif (ex: concentration 100%), alors ce liquide transporte de la pollution vers le Bac B (Rinçage).
3.  **Aggrégation par Réseau :** On regarde où se vidangent les bacs qui reçoivent cette pollution.

*(Note : Cet algorithme est une version simplifiée "Premier ordre". Une simulation parfaite nécessiterait de résoudre des équations itératives pour la concentration des rinçages successifs, mais cela suffit pour le dimensionnement hydraulique global).*

```typescript
// src/lib/engine/calculator.ts
import { EngineTank, EngineGamma, EngineNetworkResult } from "./types";

export function calculateNetworkBalance(
  tanks: EngineTank[],
  gammas: EngineGamma[],
  hoursPerDay: number = 8 // Standard
): Record<string, EngineNetworkResult> {
  
  // 1. Initialiser les résultats par réseau
  // Map<NetworkID, Result>
  const results: Record<string, EngineNetworkResult> = {};

  const getResult = (netId: string) => {
    if (!results[netId]) {
      results[netId] = { networkId: netId, totalFlow: 0, pollutionLoad: 0 };
    }
    return results[netId];
  };

  // 2. Calculer les débits hydrauliques directs (Eau Neuve)
  // Si un bac de rinçage déborde dans un réseau, ce débit s'ajoute au réseau.
  tanks.forEach(tank => {
    if (tank.rinsingNetworkId && tank.freshWaterFlow > 0) {
      const res = getResult(tank.rinsingNetworkId);
      res.totalFlow += tank.freshWaterFlow;
    }
  });

  // 3. Calculer les transferts de pollution (Gammes)
  gammas.forEach(gamma => {
    const surfacePerHour = gamma.surfacePerDay / hoursPerDay;
    const dragOutVolumePerHour = surfacePerHour * gamma.dragOut; // L/h transportés

    // Parcourir les étapes de la gamme
    // On regarde le transfert de l'étape N vers N+1
    for (let i = 0; i < gamma.steps.length - 1; i++) {
      const currentStep = gamma.steps[i];
      const nextStep = gamma.steps[i+1];

      const sourceTank = tanks.find(t => t.id === currentStep.tankId);
      const targetTank = tanks.find(t => t.id === nextStep.tankId);

      if (sourceTank && targetTank) {
        // Est-ce que le bac source est polluant ? (Bain actif)
        if (sourceTank.bathConcentration > 0) {
          // Calcul de la charge polluante transférée
          // Charge = Volume Entraîné * Concentration
          const loadTransferred = dragOutVolumePerHour * sourceTank.bathConcentration;

          // Où va cette pollution ? Dans le bac cible (targetTank).
          // Et où déborde le bac cible ?
          if (targetTank.rinsingNetworkId) {
            const res = getResult(targetTank.rinsingNetworkId);
            
            // On considère (scénario pire cas) que toute la pollution qui entre 
            // dans le rinçage finit par ressortir vers le réseau.
            res.pollutionLoad += loadTransferred;
          }
        }
      }
    }
  });

  return results;
}
```

### 11.3 Test Unitaire (Vitest)

Comment savoir si nos calculs sont justes ? En écrivant un test.
Installez Vitest :
```bash
npm install -D vitest
```

Créez `src/lib/engine/calculator.test.ts` :

```typescript
import { expect, test } from 'vitest';
import { calculateNetworkBalance } from './calculator';
import { EngineTank, EngineGamma } from './types';

test('Calcul simple: Bain Actif -> Rinçage', () => {
  // CONFIGURATION
  const tankActive: EngineTank = {
    id: 't1', volume: 1000, freshWaterFlow: 0, rinsingNetworkId: null,
    bathConcentration: 100, // 100% concentré
    chemicalId: 'chem1'
  };

  const tankRinse: EngineTank = {
    id: 't2', volume: 1000, freshWaterFlow: 200, rinsingNetworkId: 'net_acid',
    bathConcentration: 0, // Eau claire
    chemicalId: null
  };

  const gamma: EngineGamma = {
    id: 'g1', surfacePerDay: 80, dragOut: 0.1, // 0.1 L/m²
    steps: [
      { tankId: 't1', order: 1 }, // Actif
      { tankId: 't2', order: 2 }  // Rinçage
    ]
  };

  // EXÉCUTION (8h par jour)
  // Surface/h = 10 m²/h
  // DragOut/h = 10 * 0.1 = 1 L/h
  // Pollution = 1 L/h * 100% = 100 unités/h
  const results = calculateNetworkBalance([tankActive, tankRinse], [gamma], 8);

  // VÉRIFICATION
  const netResult = results['net_acid'];
  
  expect(netResult).toBeDefined();
  expect(netResult.totalFlow).toBe(200); // Eau du rinçage
  expect(netResult.pollutionLoad).toBe(100); // Charge transférée
});
```

Lancez le test :
```bash
npx vitest run
```
Si c'est vert, votre logique est validée.

### 11.4 Affichage des Résultats (Server Action)

Pour finir, nous devons appeler ce moteur depuis notre application Next.js pour afficher les résultats à l'utilisateur.

Dans `src/app/(dashboard)/project/[id]/page.tsx` (ou un nouvel onglet "Résultats"), nous pouvons récupérer les données, les convertir au format `EngineTank`, et appeler la fonction.

```tsx
// Exemple conceptuel dans le composant Page
import { calculateNetworkBalance } from "@/lib/engine/calculator";

// ... après avoir fetché project, lines, gammas ...

// Mapper Prisma -> Engine Types
const engineTanks = line.tanks.map(t => ({
  id: t.id,
  volume: t.volume,
  freshWaterFlow: t.freshWaterFlow,
  rinsingNetworkId: t.rinsingNetworkId,
  bathConcentration: t.bathConcentration || 0,
  chemicalId: t.chemicalId
}));

const engineGammas = gammas.map(g => ({
  id: g.id,
  surfacePerDay: g.surfacePerDay,
  dragOut: g.dragOut,
  steps: g.steps
}));

// Exécuter le calcul
const results = calculateNetworkBalance(engineTanks, engineGammas);

// Afficher (Simplement pour l'instant)
console.log(results);
```

### Bilan du Chapitre 11

Nous avons transformé la configuration visuelle en données d'ingénierie concrètes.
*   Nous savons que le **Réseau Acide** va recevoir **200 L/h** d'eau et **100 unités** de charge polluante.
*   Ces chiffres sont la clé pour dimensionner la station d'épuration (choisir les pompes, la taille de l'évaporateur, etc.).

Dans le **Chapitre 12** (le dernier), nous allons emballer tout cela : préparer le déploiement Docker final pour la production sur votre serveur Ubuntu.