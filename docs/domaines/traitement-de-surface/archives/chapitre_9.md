# Chapitre 9 : Modélisation Chimique et Inventaire des Ions

Pour calculer un bilan de flux ou une étude de pollution, QuantumH2O doit dépasser la simple saisie textuelle. Un logiciel d'ingénierie doit comprendre la **dissociation chimique** : comment un produit commercial (ex: Acide Sulfurique) se transforme en entités réactives (ions $H^+$ et $SO_4^{2-}$) dans un bain.

### 9.1 Le Modèle de Données : Atomes vs Mélanges

Nous avons implémenté une structure à deux niveaux pour garantir une précision scientifique.

1.  **L'Ion (La brique) :** Définit la masse molaire et la charge électrique.
2.  **Le Produit Chimique (Le mélange) :** Définit la densité, la **pureté** (concentration massique réelle du bidon) et le contenu de sécurité (**FDS en Markdown**).

#### Schéma de la base de données (`schema.prisma`) :
```prisma
model Ion {
  id        String                @id @default(cuid())
  symbol    String                @unique // ex: "Ni++"
  name      String                // ex: "Nickel"
  charge    Int                   // ex: 2
  molarMass Float                 // g/mol
  products  ProductDissociation[]
}

model ChemicalProduct {
  id        String                @id @default(cuid())
  name      String                @unique
  density   Float                 // kg/L
  purity    Float                 @default(100.0) // % massique
  fds       String?               @db.Text        // Markdown
  ions      ProductDissociation[]
}

model ProductDissociation {
  id          String          @id @default(cuid())
  coefficient Int             
  productId   String
  ionId       String
  product     ChemicalProduct @relation(fields: [productId], references: [id], onDelete: Cascade)
  ion         Ion             @relation(fields: [ionId], references: [id])
}
```

### 9.2 Logique Serveur : Importation et "Anti-Doublons"

Pour gérer l'expertise chimique, nous avons créé des Server Actions capables d'importer des fichiers JSON massifs. La logique utilise un **Upsert** : si un ion ou un produit existe déjà (vérification par symbole ou nom), il est mis à jour plutôt que dupliqué.

#### Extrait de `server/library-actions.ts` :
```typescript
export async function importLibraryData(jsonData: string) {
  const data = JSON.parse(jsonData);

  await db.$transaction(async (tx) => {
    // 1. IMPORT DES IONS (Clé : symbol)
    for (const ion of data.ions) {
      await tx.ion.upsert({
        where: { symbol: ion.symbol },
        update: { name: ion.name, charge: ion.charge, molarMass: ion.molarMass },
        create: ion,
      });
    }

    // 2. IMPORT DES PRODUITS (Clé : name)
    for (const prod of data.products) {
      const existing = await tx.chemicalProduct.findFirst({ where: { name: prod.name } });
      const compo = /* ... mapping des symboles vers IDs ... */;

      if (existing) {
        await tx.productDissociation.deleteMany({ where: { productId: existing.id } });
        await tx.chemicalProduct.update({
          where: { id: existing.id },
          data: { density: prod.density, purity: prod.purity, fds: prod.fds, ions: { create: compo } }
        });
      } else {
        await tx.chemicalProduct.create({
          data: { name: prod.name, density: prod.density, purity: prod.purity, fds: prod.fds, ions: { create: compo } }
        });
      }
    }
  });
  revalidatePath("/library");
}
```

### 9.3 L'Interface "Explorer" et Redimensionnement CSS

Pour supporter plus de 100 références, nous utilisons un tableau filtrable. Pour éviter les bugs de Next.js 16 (Turbopack) avec les librairies externes, nous avons opté pour un **redimensionnement natif en CSS**.

#### Structure du `LibraryManager.tsx` :
```tsx
<div className="flex h-full w-full overflow-hidden bg-white">
  {/* ZONE TABLEAU (Redimensionnable via le bord droit) */}
  <section className="w-[70%] min-w-[45%] max-w-[85%] resize-x overflow-hidden border-r group relative">
    <Table>
      {/* Affichage des produits filtrés par useMemo... */}
    </Table>
    {/* Poignée visuelle */}
    <div className="absolute right-0 top-0 bottom-0 w-1 group-hover:bg-blue-500/30 pointer-events-none" />
  </section>

  {/* PANNEAU DE DROITE (Détails & Dico Ions) */}
  <aside className="flex-1 min-w-[320px] overflow-hidden">
    <Tabs defaultValue="product">
      <TabsList>...</TabsList>
      <TabsContent value="product"><ProductDetailsPanel ... /></TabsContent>
      <TabsContent value="ions"><IonManager ... /></TabsContent>
    </Tabs>
  </aside>
</div>
```

### 9.4 Le Dictionnaire des Ions (Filtrable)

Le composant `IonManager` permet de gérer les briques élémentaires. Il intègre sa propre barre de recherche pour filtrer instantanément par symbole (ex: `Ni++`) ou par nom (ex: `Nickel`).

### 9.5 Calcul d'Ingénierie : Le rôle de la Pureté

L'ajout du champ `purity` est fondamental. Dans les calculs de pollution du Chapitre 11, QuantumH2O n'utilisera pas seulement la concentration du bain, mais la densité et la pureté réelle du produit pour déterminer la masse d'ions exacte entraînée :
$$Pollution (g) = Volume_{entrainé} \times Densité \times Pureté \times Coeff_{ionique}$$

### Bilan du Chapitre 9

Vous avez construit un système capable de :
1.  **S'auto-alimenter** via des fichiers JSON d'expertise.
2.  **Garantir l'intégrité** des données sans doublons.
3.  **Documenter la sécurité** via des fiches FDS en Markdown.
4.  **Préparer les calculs complexes** de stœchiométrie pour le moteur de pollution.

Dans le **Chapitre 10**, nous verrons comment ces produits chimiques sont assignés aux bacs de traitement via le Store Zustand pour finaliser la modélisation physique de la ligne.