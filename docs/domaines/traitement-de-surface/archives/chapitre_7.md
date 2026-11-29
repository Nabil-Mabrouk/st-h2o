# Édition de Détail et Persistance des Données

Pour l'instant, notre configurateur fonctionne visuellement, mais il est "amnésique". Si vous rafraîchissez la page, tous vos bacs disparaissent. De plus, un bac n'est pas juste un rectangle : il a une température, des dimensions et un volume précis.

Dans ce chapitre, nous allons :

1.  Enrichir notre modèle de données (Store et Base de données).
2.  Créer un panneau de propriétés pour éditer chaque bac.
3.  Connecter le tout pour sauvegarder et charger la configuration.

## Mise à jour du Store (Zustand)

Nous devons savoir quel bac est actuellement sélectionné pour afficher ses détails. De plus, nous devons stocker ses dimensions physiques.

Ouvrez `src/store/line-store.ts` et mettez à jour le code :

```typescript
import { create } from 'zustand';
import { v4 as uuidv4 } from 'uuid';

// 1. Enrichissement du type TankUI
export type TankUI = {
  id: string;
  name: string;
  volume: number;
  position: number;
  // Nouveaux champs physiques
  temp: number;
  length: number;
  width: number;
};

interface LineState {
  tanks: TankUI[];
  selectedId: string | null; // NOUVEAU : ID du bac sélectionné
  selectTank: (id: string | null) => void;
  
  addTank: () => void;
  removeTank: (id: string) => void;
  updateTank: (id: string, data: Partial<TankUI>) => void;
  setTanks: (tanks: TankUI[]) => void;
  moveTank: (oldIndex: number, newIndex: number) => void;
}

export const useLineStore = create<LineState>((set) => ({
  tanks: [],
  selectedId: null,

  selectTank: (id) => set({ selectedId: id }),

  addTank: () => set((state) => {
    const position = state.tanks.length + 1;
    return {
      tanks: [
        ...state.tanks, 
        { 
          id: uuidv4(), 
          name: `Bac ${position}`, 
          volume: 1000, 
          position,
          // Valeurs par défaut
          temp: 20,
          length: 1000,
          width: 800
        }
      ]
    };
  }),

  removeTank: (id) => set((state) => ({
    tanks: state.tanks.filter((t) => t.id !== id)
  })),

  updateTank: (id, data) => set((state) => ({
    tanks: state.tanks.map((t) => (t.id === id ? { ...t, ...data } : t))
  })),

  setTanks: (tanks) => set({ tanks }),
  
  moveTank: (oldIndex, newIndex) => set((state) => {
    const newTanks = [...state.tanks];
    const [movedItem] = newTanks.splice(oldIndex, 1);
    newTanks.splice(newIndex, 0, movedItem);
    return { 
      tanks: newTanks.map((t, index) => ({ ...t, position: index + 1 })) 
    };
  }),
}));
```

Ensuite, mettez à jour `src/components/editor/tank-card.tsx` pour gérer le clic et l'affichage de la sélection :

```tsx
'use client';

import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { GripVertical, Trash2 } from "lucide-react";
import { TankUI, useLineStore } from "@/store/line-store";
import { Button } from "@/components/ui/button";

interface Props {
  tank: TankUI;
}

export function TankCard({ tank }: Props) {
  const { removeTank, selectTank, selectedId } = useLineStore();
  
  // Est-ce que ce bac est celui sélectionné ?
  const isSelected = selectedId === tank.id;

  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
  } = useSortable({ id: tank.id });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  return (
    <div 
      ref={setNodeRef} 
      style={style} 
      className="mb-4 cursor-pointer"
      onClick={() => selectTank(tank.id)} 
    >
      <Card 
        className={`relative group transition-all ${
          isSelected 
            ? 'border-2 border-blue-600 shadow-md' // Style actif
            : 'hover:border-blue-500'              // Style survol
        }`}
      >
        <CardHeader className="p-4 flex flex-row items-center space-y-0">
          <div {...attributes} {...listeners} className="cursor-grab mr-3 text-slate-400 hover:text-slate-700">
            <GripVertical className="h-5 w-5" />
          </div>
          
          <div className="flex-1">
            <CardTitle className="text-sm font-medium">
              #{tank.position} - {tank.name}
            </CardTitle>
            <div className="text-xs text-slate-500">{tank.volume} Litres</div>
          </div>

          <Button 
            variant="ghost" 
            size="icon" 
            className="text-red-400 opacity-0 group-hover:opacity-100 transition-opacity"
            onClick={(e) => {
              e.stopPropagation(); // Empêche de sélectionner le bac en supprimant
              removeTank(tank.id);
            }}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </CardHeader>
      </Card>
    </div>
  );
}
```

### 7.2 Mise à jour du Schéma de Données (Prisma)

C'est une étape critique souvent oubliée. Nous avons ajouté `length`, `width` et `temp` dans le code Frontend, mais **la base de données ne connait pas encore ces colonnes**. Si on essaie de sauvegarder, cela plantera.

Ouvrez `prisma/schema.prisma` et mettez à jour le modèle `Tank` :

```prisma
model Tank {
  id          String   @id @default(cuid())
  position    Int
  name        String
  volume      Float
  
  // --- NOUVEAUX CHAMPS ---
  temperature Float    @default(20.0)
  length      Float?   // Optionnel car d'anciens bacs n'ont peut-être pas cette info
  width       Float?
  
  // Ce champ sera utilisé au Chapitre 8, ajoutons-le maintenant pour éviter des erreurs futures
  freshWaterFlow Float @default(0) 
  // ---------------------

  lineId      String
  line        TreatmentLine @relation(fields: [lineId], references: [id], onDelete: Cascade)
  
  // ... le reste du modèle (chemicalId, relations réseaux...)
}
```

**Appliquez ces changements immédiatement** en lançant cette commande dans votre terminal :

```bash
npx prisma db push
```

### 7.3 Le Panneau de Propriétés

Créez `src/components/editor/properties-panel.tsx`. Ce composant affiche un formulaire lié au bac sélectionné.

```tsx
'use client';

import { useLineStore } from "@/store/line-store";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";

export function PropertiesPanel() {
  const { tanks, selectedId, updateTank } = useLineStore();
  
  // Trouver le bac sélectionné
  const selectedTank = tanks.find(t => t.id === selectedId);

  if (!selectedTank) {
    return (
      <div className="p-6 text-center text-slate-400 mt-10">
        <p>Sélectionnez un bac pour éditer ses propriétés.</p>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      <h2 className="font-bold text-lg border-b pb-2">Propriétés</h2>
      
      <div className="space-y-2">
        <Label>Nom du Bac</Label>
        <Input 
          value={selectedTank.name} 
          onChange={(e) => updateTank(selectedTank.id, { name: e.target.value })} 
        />
      </div>

      <div className="space-y-2">
        <Label>Volume (Litres)</Label>
        <Input 
          type="number" 
          value={selectedTank.volume} 
          onChange={(e) => updateTank(selectedTank.id, { volume: Number(e.target.value) })} 
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label>Longueur (mm)</Label>
          <Input 
            type="number" 
            value={selectedTank.length} 
            onChange={(e) => updateTank(selectedTank.id, { length: Number(e.target.value) })} 
          />
        </div>
        <div className="space-y-2">
          <Label>Largeur (mm)</Label>
          <Input 
            type="number" 
            value={selectedTank.width} 
            onChange={(e) => updateTank(selectedTank.id, { width: Number(e.target.value) })} 
          />
        </div>
      </div>

      <div className="space-y-2">
        <Label>Température (°C)</Label>
        <Input 
          type="number" 
          value={selectedTank.temp} 
          onChange={(e) => updateTank(selectedTank.id, { temp: Number(e.target.value) })} 
        />
      </div>
      
      <div className="pt-4 text-xs text-slate-400">
        Surface d'évaporation : {((selectedTank.length * selectedTank.width) / 1000000).toFixed(2)} m²
      </div>
    </div>
  );
}
```

### 7.4 Sauvegarde en Base de Données (Server Action)

Dans `src/server/actions.ts`, nous ajoutons la fonction `saveLineConfiguration`.
Elle utilise une **Transaction** : on supprime tous les anciens bacs de la ligne et on insère les nouveaux. C'est la méthode la plus fiable pour gérer les changements d'ordre sans algorithme complexe.

```typescript
'use server';

import { db } from "@/lib/db";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

// ... (laissez createProject ici) ...

// Type aligné avec le store Zustand
type TankInput = {
  id: string;
  name: string;
  volume: number;
  position: number;
  temp: number;
  length: number;
  width: number;
};

export async function saveLineConfiguration(projectId: string, tanks: TankInput[]) {
  // A. Vérifier ou créer une Ligne
  let line = await db.treatmentLine.findFirst({ 
    where: { projectId } 
  });
  
  if (!line) {
    line = await db.treatmentLine.create({
      data: { name: "Ligne Principale", projectId }
    });
  }

  const lineId = line.id;

  // B. Transaction (Nettoyage + Réécriture)
  await db.$transaction([
    // 1. Supprimer les anciens
    db.tank.deleteMany({ 
      where: { lineId: lineId } 
    }),

    // 2. Insérer les nouveaux
    db.tank.createMany({
      data: tanks.map((t) => ({
        id: t.id,
        position: t.position,
        name: t.name,
        volume: t.volume,
        // Mapping important : UI 'temp' -> DB 'temperature'
        temperature: t.temp, 
        length: t.length,
        width: t.width,
        lineId: lineId,
        freshWaterFlow: 0, // Requis par le schéma
      }))
    })
  ]);

  // C. Rafraîchir l'interface
  revalidatePath(`/project/${projectId}`);
  return { success: true };
}
```

### 7.5 Le Bouton Sauvegarder

Mettez à jour `src/components/editor/line-canvas.tsx` pour inclure le bouton de sauvegarde.

```tsx
'use client';

import { useState } from "react";
import { useLineStore } from "@/store/line-store";
import { DndContext, closestCenter, DragEndEvent } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { TankCard } from "./tank-card";
import { Button } from "@/components/ui/button";
import { Plus, Save, Loader2 } from "lucide-react";
import { saveLineConfiguration } from "@/server/actions";

interface Props {
  projectId: string; // Reçu depuis la page
}

export function LineCanvas({ projectId }: Props) {
  const { tanks, addTank, moveTank } = useLineStore();
  const [isSaving, setIsSaving] = useState(false);

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (over && active.id !== over.id) {
      const oldIndex = tanks.findIndex((t) => t.id === active.id);
      const newIndex = tanks.findIndex((t) => t.id === over.id);
      moveTank(oldIndex, newIndex);
    }
  };

  const handleSave = async () => {
    setIsSaving(true);
    try {
      await saveLineConfiguration(projectId, tanks);
      alert("Sauvegardé !");
    } catch (e) {
      console.error(e);
      alert("Erreur lors de la sauvegarde");
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto p-8">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold">Ligne de Traitement</h2>
        <div className="flex gap-2">
          <Button variant="outline" onClick={handleSave} disabled={isSaving}>
            {isSaving ? <Loader2 className="animate-spin h-4 w-4" /> : <Save className="h-4 w-4 mr-2" />}
            Sauvegarder
          </Button>
          <Button onClick={addTank} disabled={isSaving}>
            <Plus className="mr-2 h-4 w-4" /> Ajouter un Bac
          </Button>
        </div>
      </div>

      <DndContext collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
        <SortableContext items={tanks} strategy={verticalListSortingStrategy}>
          <div className="space-y-2">
            {tanks.map((tank) => <TankCard key={tank.id} tank={tank} />)}
          </div>
        </SortableContext>
      </DndContext>
      
      {tanks.length === 0 && (
        <div className="p-12 text-center text-slate-400 border-2 border-dashed rounded">Ligne vide</div>
      )}
    </div>
  );
}
```

### 7.6 Chargement des Données (La Page Principale)

Enfin, nous assemblons le tout dans `src/app/(dashboard)/project/[id]/page.tsx`.
Ce fichier gère l'initialisation des données au chargement de la page.

**Note sur Next.js 16 :** Les paramètres `params` sont maintenant asynchrones, il faut les attendre avec `await`.

D'abord, créez `src/components/editor/store-initializer.tsx` :
```tsx
'use client';
import { useRef } from 'react';
import { useLineStore, TankUI } from '@/store/line-store';

export function StoreInitializer({ initialTanks }: { initialTanks: TankUI[] }) {
  const initialized = useRef(false);
  if (!initialized.current) {
    useLineStore.setState({ tanks: initialTanks });
    initialized.current = true;
  }
  return null;
}
```

Puis la page :

```tsx
import { LineCanvas } from "@/components/editor/line-canvas";
import { PropertiesPanel } from "@/components/editor/properties-panel";
import { StoreInitializer } from "@/components/editor/store-initializer";
import { db } from "@/lib/db";
import { notFound } from "next/navigation";

interface PageProps {
  params: Promise<{ id: string }>;
}

export default async function ProjectPage(props: PageProps) {
  // 1. Attendre les paramètres (Spécifique Next.js 15/16)
  const params = await props.params;

  // 2. Récupérer le projet, la ligne et les bacs
  const project = await db.project.findUnique({
    where: { id: params.id },
    include: { 
      lines: { 
        include: { 
          tanks: { orderBy: { position: 'asc' } } // Important : garder l'ordre
        } 
      } 
    }
  });

  if (!project) return notFound();

  // 3. Mapping DB -> UI
  // On adapte les noms de colonnes DB vers le format attendu par le Store
  const line = project.lines[0]; 
  const initialTanks = line ? line.tanks.map(t => ({
    id: t.id,
    name: t.name,
    volume: t.volume,
    position: t.position,
    temp: t.temperature,      // DB: temperature -> Store: temp
    length: t.length || 1000, // Gestion des valeurs nulles
    width: t.width || 800
  })) : [];

  return (
    <div className="flex h-full">
      {/* Composant invisible pour charger les données dans Zustand */}
      <StoreInitializer initialTanks={initialTanks} />

      <div className="flex-1 bg-slate-50 overflow-auto">
        <div className="border-b bg-white px-8 py-4">
          <h1 className="text-xl font-bold">{project.name}</h1>
          <p className="text-sm text-slate-500">Configurateur de ligne</p>
        </div>
        
        {/* On passe l'ID pour la sauvegarde */}
        <LineCanvas projectId={project.id} />
      </div>

      <div className="w-80 border-l bg-white">
        <PropertiesPanel />
      </div>
    </div>
  );
}
```

### Bilan du Chapitre 7

Vous disposez maintenant d'un éditeur **persistant et robuste**. Toutes les modifications sont stockées en base de données, les types sont cohérents, et l'application gère correctement les nouvelles contraintes de Next.js 16.