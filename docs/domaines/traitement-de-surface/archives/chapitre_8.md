# Gestion des Effluents et Connexions Hydrauliques

Une usine propre est une usine où chaque tuyau est connecté au bon endroit. Pour dimensionner une station "Zéro Rejet", nous devons savoir exactement où vont les eaux usées.

Dans ce chapitre, nous allons :

1.  Mettre à jour la base de données pour gérer les types de réseaux.
2.  Créer un gestionnaire de réseaux (ex: "Acide", "Alcalin").
3.  Connecter physiquement chaque bac à ces réseaux via l'interface.

## Mise à jour du Schéma de Données (Prisma)

C'est l'étape qui bloque souvent si on l'oublie. Nous devons dire à PostgreSQL qu'il existe différents types de réseaux (Physico-Chimique, Recyclage, etc.).

Ouvrez `prisma/schema.prisma` et ajoutez ceci :

```prisma
// 1. Définition des types de réseaux
enum NetworkType {
  PHYSICO_CHIMIQUE
  REJET_ZERO
  EVAPO_CONCENTRATEUR
  RECYCLAGE_INTERNE
}

// 2. Le modèle de Réseau
model EffluentNetwork {
  id        String      @id @default(cuid())
  name      String
  projectId String
  project   Project     @relation(fields: [projectId], references: [id], onDelete: Cascade)
  
  type      NetworkType @default(PHYSICO_CHIMIQUE)
  
  // Relations inverses (Qui se déverse ici ?)
  rinsingSources Tank[] @relation("RinsingFlow")
  dumpingSources Tank[] @relation("DumpingFlow")
}

// 3. Mise à jour du modèle Tank (si ce n'est pas déjà fait)
model Tank {
  // ... champs existants ...
  
  // Relations vers les réseaux
  rinsingNetworkId String?
  rinsingNetwork   EffluentNetwork? @relation("RinsingFlow", fields: [rinsingNetworkId], references: [id])
  
  dumpingNetworkId String?
  dumpingNetwork   EffluentNetwork? @relation("DumpingFlow", fields: [dumpingNetworkId], references: [id])
}
```

**Appliquez les changements immédiatement :**
```bash
npx prisma db push
```

### 8.2 Mise à jour du Store (`src/store/line-store.ts`)

Le frontend doit pouvoir stocker temporairement ces connexions avant la sauvegarde.

```typescript
import { create } from 'zustand';
import { v4 as uuidv4 } from 'uuid';

export type TankUI = {
  id: string;
  name: string;
  volume: number;
  position: number;
  temp: number;
  length: number;
  width: number;
  // --- NOUVEAUX CHAMPS ---
  rinsingNetworkId?: string | null; // Où va le débordement ?
  dumpingNetworkId?: string | null; // Où va la vidange ?
};

interface LineState {
  tanks: TankUI[];
  selectedId: string | null;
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

### 8.3 Mise à jour des Actions (`src/server/actions.ts`)

Nous ajoutons la création de réseaux et mettons à jour la sauvegarde des bacs pour inclure les liens hydrauliques.

```typescript
'use server';

import { db } from "@/lib/db";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

// --- Gestion Projets (inchangé) ---
export async function createProject(formData: FormData) {
  const name = formData.get("name") as string;
  const description = formData.get("description") as string;
  if (!name) return;

  let user = await db.user.findFirst();
  if (!user) {
    user = await db.user.create({ data: { email: "demo@quantumh2o.com", name: "Demo Eng" } });
  }

  const project = await db.project.create({
    data: { name, description, userId: user.id },
  });

  revalidatePath("/dashboard");
  redirect(`/project/${project.id}`);
}

// --- Gestion Réseaux (NOUVEAU) ---

export async function createNetwork(projectId: string, name: string) {
  await db.effluentNetwork.create({
    data: {
      name,
      projectId,
      type: "PHYSICO_CHIMIQUE" // Valeur par défaut définie dans l'Enum
    }
  });
  revalidatePath(`/project/${projectId}`);
}

// --- Gestion Configuration Ligne ---

type TankInput = {
  id: string;
  name: string;
  volume: number;
  position: number;
  temp: number;
  length: number;
  width: number;
  // Ajout des réseaux dans le type d'entrée
  rinsingNetworkId?: string | null;
  dumpingNetworkId?: string | null;
};

export async function saveLineConfiguration(projectId: string, tanks: TankInput[]) {
  let line = await db.treatmentLine.findFirst({ where: { projectId } });
  
  if (!line) {
    line = await db.treatmentLine.create({
      data: { name: "Ligne Principale", projectId }
    });
  }

  const lineId = line.id;

  await db.$transaction([
    db.tank.deleteMany({ where: { lineId: lineId } }),
    db.tank.createMany({
      data: tanks.map((t) => ({
        id: t.id,
        position: t.position,
        name: t.name,
        volume: t.volume,
        temperature: t.temp,
        length: t.length,
        width: t.width,
        lineId: lineId,
        freshWaterFlow: 0,
        // Sauvegarde des liens réseaux
        rinsingNetworkId: t.rinsingNetworkId,
        dumpingNetworkId: t.dumpingNetworkId
      }))
    })
  ]);

  revalidatePath(`/project/${projectId}`);
  return { success: true };
}
```

### 8.4 Le Gestionnaire de Réseaux (UI)

Créez le fichier `src/components/editor/network-manager.tsx`.

```tsx
'use client';

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Plus } from "lucide-react";
import { createNetwork } from "@/server/actions";

export function NetworkManager({ projectId, networks }: { projectId: string, networks: any[] }) {
  const [name, setName] = useState("");
  const [isPending, setIsPending] = useState(false);

  const handleAdd = async () => {
    if (!name) return;
    setIsPending(true);
    await createNetwork(projectId, name);
    setName("");
    setIsPending(false);
  };

  return (
    <div className="p-4 border rounded-md bg-slate-50 mb-6">
      <h3 className="text-sm font-semibold mb-3">Réseaux de Collecte</h3>
      
      <div className="space-y-2 mb-4">
        {networks.length === 0 && <p className="text-xs text-slate-400">Aucun réseau défini.</p>}
        {networks.map(n => (
          <div key={n.id} className="flex justify-between items-center bg-white p-2 rounded border text-sm">
            <span>{n.name}</span>
          </div>
        ))}
      </div>

      <div className="flex gap-2">
        <Input 
          placeholder="Nouveau (ex: Acide)" 
          value={name} 
          onChange={e => setName(e.target.value)} 
          className="h-8 text-sm"
        />
        <Button size="sm" onClick={handleAdd} disabled={isPending}>
          <Plus className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
}
```

### 8.5 Le Panneau Propriétés (`src/components/editor/properties-panel.tsx`)

Mise à jour pour inclure les sélecteurs de réseaux.

```tsx
'use client';

import { useLineStore } from "@/store/line-store";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";

interface Props {
  networks: { id: string, name: string }[];
}

export function PropertiesPanel({ networks }: Props) {
  const { tanks, selectedId, updateTank } = useLineStore();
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

      {/* --- CONNEXIONS HYDRAULIQUES --- */}
      <div className="border-t pt-4">
        <h3 className="font-bold text-sm mb-4 text-blue-600">Connexions Hydrauliques</h3>
        
        <div className="space-y-2 mb-4">
          <Label>Débordement continu (Rinçage)</Label>
          <Select 
            value={selectedTank.rinsingNetworkId || "none"} 
            onValueChange={(val) => updateTank(selectedTank.id, { rinsingNetworkId: val === "none" ? null : val })}
          >
            <SelectTrigger>
              <SelectValue placeholder="Choisir un réseau..." />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="none">Aucun (Égout / Recyclage interne)</SelectItem>
              {networks.map(n => (
                <SelectItem key={n.id} value={n.id}>{n.name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-2">
          <Label>Vidange périodique</Label>
          <Select 
            value={selectedTank.dumpingNetworkId || "none"} 
            onValueChange={(val) => updateTank(selectedTank.id, { dumpingNetworkId: val === "none" ? null : val })}
          >
            <SelectTrigger>
              <SelectValue placeholder="Choisir un réseau..." />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="none">Aucun</SelectItem>
              {networks.map(n => (
                <SelectItem key={n.id} value={n.id}>{n.name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>
    </div>
  );
}
```

### 8.6 La Carte Visuelle (`src/components/editor/tank-card.tsx`)

Mise à jour pour afficher les badges.

```tsx
'use client';

import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { GripVertical, Trash2, ArrowRightCircle, AlertTriangle } from "lucide-react";
import { TankUI, useLineStore } from "@/store/line-store";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge"; 

interface Props {
  tank: TankUI;
}

export function TankCard({ tank }: Props) {
  const { removeTank, selectTank, selectedId } = useLineStore();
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
            ? 'border-2 border-blue-600 shadow-md' 
            : 'hover:border-blue-500'
        }`}
      >
        <CardHeader className="p-4 pb-2 flex flex-row items-center space-y-0">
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
              e.stopPropagation();
              removeTank(tank.id);
            }}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </CardHeader>

        {/* NOUVEAU : Badges visuels */}
        {(tank.rinsingNetworkId || tank.dumpingNetworkId) && (
          <div className="px-4 pb-3 flex gap-2">
            {tank.rinsingNetworkId && (
              <Badge variant="secondary" className="text-xs flex gap-1 bg-blue-100 text-blue-700 hover:bg-blue-200">
                <ArrowRightCircle className="h-3 w-3" /> Rinçage
              </Badge>
            )}
            {tank.dumpingNetworkId && (
              <Badge variant="secondary" className="text-xs flex gap-1 bg-amber-100 text-amber-700 hover:bg-amber-200">
                <AlertTriangle className="h-3 w-3" /> Vidange
              </Badge>
            )}
          </div>
        )}
      </Card>
    </div>
  );
}
```

### 8.7 La Page Principale (`src/app/(dashboard)/project/[id]/page.tsx`)

On récupère les réseaux depuis la base et on les passe aux composants.

```tsx
import { LineCanvas } from "@/components/editor/line-canvas";
import { PropertiesPanel } from "@/components/editor/properties-panel";
import { NetworkManager } from "@/components/editor/network-manager"; // NOUVEAU
import { StoreInitializer } from "@/components/editor/store-initializer";
import { db } from "@/lib/db";
import { notFound } from "next/navigation";

interface PageProps {
  params: Promise<{ id: string }>;
}

export default async function ProjectPage(props: PageProps) {
  const params = await props.params;

  // 1. Récupérer le projet
  const project = await db.project.findUnique({
    where: { id: params.id },
    include: { 
      lines: { 
        include: { 
          tanks: { orderBy: { position: 'asc' } } 
        } 
      } 
    }
  });

  if (!project) return notFound();

  // 2. NOUVEAU : Récupérer les réseaux d'effluents
  const networks = await db.effluentNetwork.findMany({
    where: { projectId: params.id }
  });

  // 3. Mapping DB -> UI
  const line = project.lines[0]; 
  const initialTanks = line ? line.tanks.map(t => ({
    id: t.id,
    name: t.name,
    volume: t.volume,
    position: t.position,
    temp: t.temperature,
    length: t.length || 1000,
    width: t.width || 800,
    // Mapping des réseaux (si existants)
    rinsingNetworkId: t.rinsingNetworkId,
    dumpingNetworkId: t.dumpingNetworkId
  })) : [];

  return (
    <div className="flex h-full">
      <StoreInitializer initialTanks={initialTanks} />

      {/* ZONE CENTRALE */}
      <div className="flex-1 bg-slate-50 overflow-auto">
        <div className="border-b bg-white px-8 py-4">
          <h1 className="text-xl font-bold">{project.name}</h1>
          <p className="text-sm text-slate-500">Configurateur de ligne</p>
        </div>
        
        <LineCanvas projectId={project.id} />
      </div>

      {/* SIDEBAR DROITE */}
      <div className="w-80 border-l bg-white flex flex-col h-full">
        {/* Partie 1: Gestionnaire de Réseaux (Haut de sidebar) */}
        <div className="p-4 border-b">
           <NetworkManager projectId={project.id} networks={networks} />
        </div>

        {/* Partie 2: Propriétés (Reste de la sidebar) */}
        <div className="flex-1 overflow-auto">
           {/* On passe les réseaux au panel */}
           <PropertiesPanel networks={networks} />
        </div>
      </div>
    </div>
  );
}
```

### Bilan du Chapitre 8

Vous disposez maintenant d'un système complet pour gérer l'architecture hydraulique. Vous pouvez créer des réseaux (Acide, Alcalin, Chrome...) et connecter chaque bac à ces réseaux, avec un retour visuel immédiat grâce aux badges sur les cartes.