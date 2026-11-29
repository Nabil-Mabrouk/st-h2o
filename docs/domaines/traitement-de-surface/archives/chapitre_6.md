# Le Configurateur de Ligne (Interactivité et Drag & Drop)

Nous entrons dans le cœur du logiciel : l'interface où l'ingénieur va dessiner son usine.

C'est un défi technique car :

1.  L'utilisateur manipule des objets complexes (Bacs) en temps réel.
2.  L'ordre des bacs est crucial (physiquement, le bac 2 est après le bac 1).
3.  Nous ne voulons pas faire une requête au serveur à chaque fois qu'on déplace un bac d'un millimètre.

Pour résoudre cela, nous allons utiliser deux outils puissants : **Zustand** (pour gérer la mémoire de l'application) et **dnd-kit** (pour le glisser-déposer).

## Installation des Dépendances

Nous avons besoin de la librairie de gestion d'état et du kit de Drag & Drop.

```bash
npm install zustand @dnd-kit/core @dnd-kit/sortable @dnd-kit/utilities
```

## Le "Cerveau" du Configurateur (Zustand)

Contrairement à Redux qui est lourd, Zustand est ultra-léger. Nous allons créer un "Store" qui contiendra la liste des bacs en cours d'édition.

Créez le fichier `src/store/line-store.ts` :

```typescript
import { create } from 'zustand';
import { v4 as uuidv4 } from 'uuid'; // Installez uuid: npm install uuid @types/uuid

// Type local pour l'UI (similaire au Prisma Model mais côté client)
export type TankUI = {
  id: string;
  name: string;
  volume: number;
  position: number;
};

interface LineState {
  tanks: TankUI[];
  addTank: () => void;
  removeTank: (id: string) => void;
  updateTank: (id: string, data: Partial<TankUI>) => void;
  setTanks: (tanks: TankUI[]) => void; // Pour charger depuis la DB
  moveTank: (oldIndex: number, newIndex: number) => void;
}

export const useLineStore = create<LineState>((set) => ({
  tanks: [],

  addTank: () => set((state) => {
    const position = state.tanks.length + 1;
    return {
      tanks: [
        ...state.tanks, 
        { 
          id: uuidv4(), // ID temporaire avant sauvegarde DB
          name: `Bac ${position}`, 
          volume: 1000, 
          position 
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
    
    // Recalcul des positions (1, 2, 3...)
    return { 
      tanks: newTanks.map((t, index) => ({ ...t, position: index + 1 })) 
    };
  }),
}));
```

### 6.3 Le Composant "Bac" (Draggable)

Nous allons créer la représentation visuelle d'un bac. Ce composant doit être "attrapable" (sortable).

Créez `src/components/editor/tank-card.tsx` :

```tsx
'use client';

import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { GripVertical, Trash2 } from "lucide-react";
import { TankUI, useLineStore } from "@/store/line-store";
import { Button } from "@/components/ui/button";

interface Props {
  tank: TankUI;
}

export function TankCard({ tank }: Props) {
  const removeTank = useLineStore((state) => state.removeTank);

  // Hook magique de dnd-kit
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
    <div ref={setNodeRef} style={style} className="mb-4">
      <Card className="relative group hover:border-blue-500 transition-colors">
        <CardHeader className="p-4 flex flex-row items-center space-y-0">
          {/* Poignée de déplacement */}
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
            onClick={() => removeTank(tank.id)}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </CardHeader>
      </Card>
    </div>
  );
}
```

### 6.4 Le Canvas (Zone de Dessin)

Voici le conteneur principal qui gère la logique de réorganisation.

Créez `src/components/editor/line-canvas.tsx` :

```tsx
'use client';

import { useLineStore } from "@/store/line-store";
import { DndContext, closestCenter, DragEndEvent } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { TankCard } from "./tank-card";
import { Button } from "@/components/ui/button";
import { Plus } from "lucide-react";

export function LineCanvas() {
  const { tanks, addTank, moveTank } = useLineStore();

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    
    if (over && active.id !== over.id) {
      const oldIndex = tanks.findIndex((t) => t.id === active.id);
      const newIndex = tanks.findIndex((t) => t.id === over.id);
      moveTank(oldIndex, newIndex);
    }
  };

  return (
    <div className="max-w-3xl mx-auto p-8">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold">Ligne de Traitement</h2>
        <Button onClick={addTank}>
          <Plus className="mr-2 h-4 w-4" /> Ajouter un Bac
        </Button>
      </div>

      <DndContext collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
        <SortableContext items={tanks} strategy={verticalListSortingStrategy}>
          <div className="space-y-2">
            {tanks.map((tank) => (
              <TankCard key={tank.id} tank={tank} />
            ))}
          </div>
        </SortableContext>
      </DndContext>
      
      {tanks.length === 0 && (
        <div className="border-2 border-dashed rounded-lg p-12 text-center text-slate-400">
          La ligne est vide. Cliquez sur "Ajouter un Bac" pour commencer.
        </div>
      )}
    </div>
  );
}
```

### 6.5 Intégration dans la Page Projet

Enfin, nous devons afficher ce canvas quand on clique sur un projet.

Créez la page `src/app/(dashboard)/project/[id]/page.tsx` :

```tsx
import { LineCanvas } from "@/components/editor/line-canvas";
import { db } from "@/lib/db";
import { notFound } from "next/navigation";

interface PageProps {
  // Attention : params est maintenant une Promise !
  params: Promise<{ id: string }>;
}

export default async function ProjectPage(props: PageProps) {
  // 1. On attend que les paramètres soient chargés
  const params = await props.params;

  // 2. Maintenant on peut utiliser params.id
  const project = await db.project.findUnique({
    where: { id: params.id },
    include: { lines: true }
  });

  if (!project) return notFound();

  // (Le reste du code reste identique)
  return (
    <div className="flex h-full">
      <div className="flex-1 bg-slate-50 overflow-auto">
        <div className="border-b bg-white px-8 py-4">
          <h1 className="text-xl font-bold">{project.name}</h1>
          <p className="text-sm text-slate-500">Configurateur de ligne</p>
        </div>
        
        {/* On peut passer l'ID si besoin */}
        <LineCanvas />
      </div>

      <div className="w-80 border-l bg-white p-4">
        <h3 className="font-semibold text-sm uppercase text-slate-500 mb-4">Propriétés du Bac</h3>
        <p className="text-sm text-slate-400">Sélectionnez un bac pour voir ses détails.</p>
      </div>
    </div>
  );
}
```

### Bilan du Chapitre 6

Si vous retournez sur votre Dashboard et cliquez sur un projet créé, vous arrivez sur l'éditeur.
1.  Vous pouvez cliquer sur **"Ajouter un Bac"**.
2.  Des cartes apparaissent.
3.  Vous pouvez **attraper** ces cartes et les **réordonner** par glisser-déposer. L'animation est fluide.
4.  Les numéros de position (#1, #2) se mettent à jour automatiquement grâce à notre logique Zustand.

Pour l'instant, tout se passe dans la mémoire du navigateur. Si vous rafraîchissez la page, tout disparaît.

Dans le **Chapitre 7**, nous allons :
1.  Connecter le panneau de droite (Propriétés) pour éditer le volume et le nom.
2.  Sauvegarder cette configuration en base de données via une **Server Action**.