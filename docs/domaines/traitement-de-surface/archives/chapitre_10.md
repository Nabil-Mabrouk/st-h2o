# Modélisation Avancée : De la Chimie aux Ions

Jusqu'à présent, nous considérions un produit chimique comme une "boîte noire" contenant une pollution générique. C'est insuffisant pour un ingénieur procédés.

## La Problématique : Dimensionner les Résines

Pour dimensionner une station "Zéro Rejet" utilisant des résines échangeuses d'ions, nous ne raisonnons pas en masse ($kg$), mais en **charges électriques** (Équivalents).

Prenons l'exemple d'un bain de **Dégraissage Acide** typique. Il ne contient pas un seul produit, mais un mélange (un cocktail) :

1.  **Eau** (Solvant)
2.  **Acide Sulfurique ($H_2SO_4$)** à 10%
3.  **Acide Phosphorique ($H_3PO_4$)** à 5%

Lorsqu'on rince ce bain, l'eau de rinçage ne contient pas des molécules d'acide, mais des **Ions** dissociés :

*   $H_2SO_4 \rightarrow 2H^+ + SO_4^{2-}$
*   $H_3PO_4 \rightarrow 3H^+ + PO_4^{3-}$

**L'impact sur la station :**

*   Les résines **Cationiques** devront capter les ions positifs ($H^+$).
*   Les résines **Anioniques** devront capter les ions négatifs ($SO_4^{2-}$, $PO_4^{3-}$).
*   La capacité d'une résine s'exprime en $eq/L$ (Équivalents par Litre).
    *   1 mole de $H^+$ (charge +1) = 1 Équivalent.
    *   1 mole de $SO_4^{2-}$ (charge -2) = 2 Équivalents.

Notre logiciel doit donc être capable de :

1.  Définir des **Ions** (Masse molaire, Charge).
2.  Définir des **Produits** comme des recettes d'ions.
3.  Définir des **Bains** comme des mélanges de produits.

## Refonte du Schéma de Données (Prisma)

Nous allons modifier profondément notre base de données. C'est un "Breaking Change".

Ouvrez `prisma/schema.prisma` et effectuez les modifications suivantes :

1.  **Supprimez** le modèle `ChemicalProduct` existant (celui avec le JSON `pollutants`).
2.  **Modifiez** le modèle `Tank` pour retirer la liaison simple `chemicalId`.
3.  **Ajoutez** les nouveaux modèles relationnels.

```prisma
// --- CHIMIE ANALYTIQUE ---

// 1. La brique élémentaire : L'Ion
model Ion {
  id        String  @id @default(cuid())
  symbol    String  @unique // ex: "SO4--", "Na+"
  name      String  // ex: "Sulfate"
  charge    Int     // ex: -2, +1
  molarMass Float   // g/mol (ex: 96.06 pour SO4)
  
  // Relations inverses
  partOfProducts ProductDissociation[]
}

// 2. Le Produit Commercial (ex: Acide Sulfurique 98%)
model ChemicalProduct {
  id            String  @id @default(cuid())
  name          String
  density       Float   // kg/L
  
  // Recette ionique du produit (Sa dissociation)
  ions          ProductDissociation[]
  
  // Utilisation dans les bains
  usedInTanks   BathComponent[]
}

// 3. Table de liaison : Combien d'ions dans un produit ?
model ProductDissociation {
  id          String          @id @default(cuid())
  coefficient Int             // Stœchiométrie (ex: 2 pour H+ dans H2SO4)
  
  productId   String
  product     ChemicalProduct @relation(fields: [productId], references: [id], onDelete: Cascade)
  
  ionId       String
  ion         Ion             @relation(fields: [ionId], references: [id])
}

// 4. Composition d'un Bain (Le Cocktail)
model BathComponent {
  id            String          @id @default(cuid())
  concentration Float           // % volumique ou g/L
  
  tankId        String
  tank          Tank            @relation(fields: [tankId], references: [id], onDelete: Cascade)
  
  productId     String
  product       ChemicalProduct @relation(fields: [productId], references: [id])
}

// --- MISE À JOUR DU TANK ---
model Tank {
  // ... champs existants (id, name, volume, temp, dimensions, freshWaterFlow...) ...
  
  // SUPPRIMEZ : chemicalId, chemical, bathConcentration
  // AJOUTEZ :
  components BathComponent[]

  lineId String
  line   TreatmentLine @relation(fields: [lineId], references: [id], onDelete: Cascade)
  
  // ... relations réseaux ...
}
```

Appliquez ces changements radicaux (Attention, cela effacera les données chimiques existantes) :
```bash
npx prisma db push
```

## Initialisation des Ions (Seeding)

Nous ne voulons pas créer les ions à la main à chaque fois. Créons un script pour peupler la base avec les ions communs.

1.  Créez un fichier `prisma/seed.ts` :

```typescript
import { PrismaClient } from '@prisma/client'
const prisma = new PrismaClient()

async function main() {
  const ions = [
    { symbol: "H+", name: "Proton", charge: 1, molarMass: 1.008 },
    { symbol: "OH-", name: "Hydroxyde", charge: -1, molarMass: 17.007 },
    { symbol: "Na+", name: "Sodium", charge: 1, molarMass: 22.99 },
    { symbol: "Ca++", name: "Calcium", charge: 2, molarMass: 40.078 },
    { symbol: "Cl-", name: "Chlorure", charge: -1, molarMass: 35.45 },
    { symbol: "SO4--", name: "Sulfate", charge: -2, molarMass: 96.06 },
    { symbol: "PO4---", name: "Phosphate", charge: -3, molarMass: 94.97 },
    { symbol: "Ni++", name: "Nickel", charge: 2, molarMass: 58.69 },
  ]

  for (const ion of ions) {
    await prisma.ion.upsert({
      where: { symbol: ion.symbol },
      update: {},
      create: ion,
    })
  }
  console.log('Ions injectés !')
}

main()
  .then(async () => { await prisma.$disconnect() })
  .catch(async (e) => { console.error(e); await prisma.$disconnect(); process.exit(1) })
```

2.  Installez `ts-node` pour exécuter le script :
    ```bash
    npm install -D ts-node
    ```

3.  Lancez le seed :
    ```bash
    npx prisma db seed
    ```
    *(Si cela ne marche pas, ajoutez `"prisma": { "seed": "ts-node prisma/seed.ts" }` dans votre `package.json`).*

## Mise à jour de l'UI "Bibliothèque"

Nous devons maintenant créer des produits composés d'ions. C'est plus complexe qu'avant.

Mettez à jour `src/server/library-actions.ts` :

```typescript
'use server';

import { db } from "@/lib/db";
import { revalidatePath } from "next/cache";

// On reçoit un tableau d'ions (ex: [{symbol: 'H+', coeff: 2}, {symbol: 'SO4--', coeff: 1}])
export async function createComplexProduct(name: string, density: number, ionsComposition: { ionId: string, coeff: number }[]) {
  await db.chemicalProduct.create({
    data: {
      name,
      density,
      ions: {
        create: ionsComposition.map(comp => ({
          coefficient: comp.coeff,
          ionId: comp.ionId
        }))
      }
    }
  });
  revalidatePath("/library");
}
```

*Note : L'interface UI de la bibliothèque (`src/app/(dashboard)/library/page.tsx`) devra être mise à jour pour permettre de sélectionner plusieurs ions. Pour ce chapitre, concentrons-nous sur la logique Tank.*

## Mise à jour du Store (`line-store.ts`)

Le Tank ne contient plus un produit unique, mais une liste.

```typescript
// src/store/line-store.ts

export type BathComponentUI = {
  productId: string;
  concentration: number; // %
};

export type TankUI = {
  // ... champs physiques (id, volume, temp...) ...
  
  // REMPLACE chemicalId/conc PAR :
  components: BathComponentUI[]; 
  
  // ... champs réseaux ...
};

// ... dans addTank ...
// components: [] (vide par défaut)
```

## Mise à jour du Panneau Propriétés (Le Mixeur)

C'est ici que l'utilisateur va créer son bain.

Dans `src/components/editor/properties-panel.tsx`, remplacez la section "Chimie" par une liste dynamique.

```tsx
// ... imports
import { Plus, X } from "lucide-react";
import { Button } from "@/components/ui/button";

// ... dans le composant ...
// Fonction helper pour ajouter un produit au bain
const addComponent = () => {
  const newComponents = [...(selectedTank.components || []), { productId: "", concentration: 0 }];
  updateTank(selectedTank.id, { components: newComponents });
};

const updateComponent = (index: number, field: string, value: any) => {
  const newComponents = [...(selectedTank.components || [])];
  newComponents[index] = { ...newComponents[index], [field]: value };
  updateTank(selectedTank.id, { components: newComponents });
};

// ... dans le JSX (Section Chimie) ...
<div className="border-t pt-4">
  <div className="flex justify-between items-center mb-2">
    <h3 className="font-bold text-sm text-purple-600">Composition du Bain</h3>
    <Button size="sm" variant="ghost" onClick={addComponent}><Plus className="h-4 w-4" /></Button>
  </div>

  <div className="space-y-3">
    {(selectedTank.components || []).map((comp, index) => (
      <div key={index} className="flex gap-2 items-end border p-2 rounded bg-slate-50">
        <div className="flex-1">
          <label className="text-[10px] font-bold">Produit</label>
          <Select 
            value={comp.productId} 
            onValueChange={(val) => updateComponent(index, 'productId', val)}
          >
            <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Choisir..." /></SelectTrigger>
            <SelectContent>
              {chemicals.map(c => <SelectItem key={c.id} value={c.id}>{c.name}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        
        <div className="w-20">
          <label className="text-[10px] font-bold">Conc. (%)</label>
          <Input 
            type="number" className="h-8 text-xs"
            value={comp.concentration}
            onChange={(e) => updateComponent(index, 'concentration', Number(e.target.value))}
          />
        </div>

        <Button 
          size="icon" variant="ghost" className="h-8 w-8 text-red-400"
          onClick={() => {
             const newComponents = selectedTank.components.filter((_, i) => i !== index);
             updateTank(selectedTank.id, { components: newComponents });
          }}
        >
          <X className="h-3 w-3" />
        </Button>
      </div>
    ))}
    
    {(!selectedTank.components || selectedTank.components.length === 0) && (
      <div className="text-xs text-slate-400 italic">Ce bain ne contient que de l'eau.</div>
    )}
  </div>
</div>
```

## Mise à jour de la Sauvegarde (`actions.ts`)

Enfin, mettons à jour la fonction `saveLineConfiguration` pour gérer cette relation 1-to-Many.

```typescript
// src/server/actions.ts

// ... Update TankInput type ...
type TankInput = {
  // ...
  components: { productId: string, concentration: number }[]; // Nouveau format
};

export async function saveLineConfiguration(projectId: string, tanks: TankInput[]) {
  // ... setup line ...

  await db.$transaction(async (tx) => {
    // 1. Supprimer anciens bacs
    await tx.tank.deleteMany({ where: { lineId } });

    // 2. Créer nouveaux bacs avec composants
    for (const t of tanks) {
      await tx.tank.create({
        data: {
          id: t.id,
          position: t.position,
          name: t.name,
          volume: t.volume,
          temperature: t.temp,
          length: t.length,
          width: t.width,
          lineId: lineId,
          freshWaterFlow: t.freshWaterFlow || 0,
          rinsingNetworkId: t.rinsingNetworkId,
          dumpingNetworkId: t.dumpingNetworkId,
          
          // CRÉATION DES RELATIONS IMBRIQUÉES (Nested Write)
          components: {
            create: t.components
              .filter(c => c.productId && c.concentration > 0) // Filtrer les vides
              .map(c => ({
                productId: c.productId,
                concentration: c.concentration
              }))
          }
        }
      });
    }
  });

  revalidatePath(`/project/${projectId}`);
  return { success: true };
}
```

## Bilan du Chapitre 10

Nous avons effectué une transformation majeure.
*   **Avant :** Bac = Eau + 1 Produit.
*   **Après :** Bac = Eau + Mélange complexe ($H_2SO_4$, $H_3PO_4$...).
*   **Sous le capot :** Chaque produit est relié à des **Ions** ($H^+$, $SO_4^{2-}$).

C'est cette structure de données qui permettra au Moteur de Calcul (Chapitre 11, ex-Chapitre 10 renuméroté) de sortir des bilans ioniques précis pour les résines.