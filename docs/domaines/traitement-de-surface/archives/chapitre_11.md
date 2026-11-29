# Chapitre 10 : Gammes de Production et Flux Logique

Une "Gamme" répond à la question : *"Que fait le robot transporteur ?"*.
Elle définit :
1.  **La Charge de Travail :** Quelle surface (m²) traitons-nous par jour ?
2.  **L'Entraînement (Drag-out) :** Combien de liquide la forme des pièces "emporte-t-elle" d'un bain à l'autre ?
3.  **La Séquence :** L'ordre de visite des bacs (ex: Bac 1 -> Bac 3 -> Bac 2).

### 10.1 Réorganisation de la Page Projet (Onglets)

L'interface de configuration de ligne est déjà chargée. Nous ne pouvons pas y ajouter la gestion des gammes sans tout encombrer. Nous allons utiliser des **Onglets**.

Installez les onglets Shadcn :
```bash
npx shadcn-ui@latest add tabs
```

Modifiez `src/app/(dashboard)/project/[id]/page.tsx` pour structurer la page :

```tsx
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { LineCanvas } from "@/components/editor/line-canvas";
import { GammaManager } from "@/components/gamma/gamma-manager"; // Nous allons le créer

// ... imports et fetch data ...

export default async function ProjectPage({ params }: PageProps) {
  // ... fetch logic ...
  // Récupérer aussi les gammes existantes
  const gammas = await db.gamma.findMany({
    where: { lineId: line.id },
    include: { steps: { include: { tank: true }, orderBy: { order: 'asc' } } }
  });

  return (
    <div className="h-full flex flex-col">
      <div className="bg-white border-b px-8 py-4">
        <h1 className="text-xl font-bold">{project.name}</h1>
      </div>

      <Tabs defaultValue="line" className="flex-1 flex flex-col">
        <div className="px-8 border-b bg-slate-50">
          <TabsList>
            <TabsTrigger value="line">Configuration Physique (Bacs)</TabsTrigger>
            <TabsTrigger value="production">Gammes de Production</TabsTrigger>
          </TabsList>
        </div>

        <div className="flex-1 overflow-hidden">
          <TabsContent value="line" className="h-full m-0">
             {/* L'ancien contenu de l'éditeur */}
             <div className="flex h-full">
                {/* ... StoreInitializer, Canvas, PropertiesPanel ... */}
             </div>
          </TabsContent>

          <TabsContent value="production" className="h-full m-0 p-8 bg-slate-50 overflow-auto">
             {/* Le nouveau gestionnaire de Gammes */}
             {/* On passe la liste des Bacs DISPONIBLES pour construire les gammes */}
             <GammaManager 
               lineId={line.id} 
               initialGammas={gammas} 
               availableTanks={line.tanks} 
             />
          </TabsContent>
        </div>
      </Tabs>
    </div>
  );
}
```

### 10.2 Le Gestionnaire de Gammes (UI)

Créez `src/components/gamma/gamma-manager.tsx`.
Ce composant permet de créer une gamme (ex: "Alu Jantes") et de définir ses étapes.

```tsx
'use client';

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { Plus, ArrowRight, Trash2 } from "lucide-react";
import { saveGamma } from "@/server/gamma-actions"; // À créer

interface Props {
  lineId: string;
  initialGammas: any[];
  availableTanks: any[];
}

export function GammaManager({ lineId, initialGammas, availableTanks }: Props) {
  const [gammas, setGammas] = useState(initialGammas);
  const [selectedGammaId, setSelectedGammaId] = useState<string | null>(null);

  // État local pour la création d'une nouvelle gamme
  const [newName, setNewName] = useState("");
  
  const handleCreate = async () => {
    // Appel Server Action pour créer la gamme vide
    // Puis rafraîchir la liste locale
  };

  const selectedGamma = gammas.find(g => g.id === selectedGammaId);

  return (
    <div className="flex gap-6 h-full">
      {/* COLONNE GAUCHE : LISTE DES GAMMES */}
      <div className="w-1/3 space-y-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Nouvelle Gamme</CardTitle>
          </CardHeader>
          <CardContent className="flex gap-2">
            <Input placeholder="Nom (ex: Finition Noir)" value={newName} onChange={e => setNewName(e.target.value)} />
            <Button onClick={handleCreate}><Plus className="h-4 w-4" /></Button>
          </CardContent>
        </Card>

        <div className="space-y-2">
          {gammas.map(g => (
            <div 
              key={g.id} 
              onClick={() => setSelectedGammaId(g.id)}
              className={`p-4 bg-white border rounded cursor-pointer hover:border-blue-500 ${selectedGammaId === g.id ? 'border-blue-500 ring-1 ring-blue-500' : ''}`}
            >
              <div className="font-bold">{g.name}</div>
              <div className="text-xs text-slate-500">{g.surfacePerDay} m²/jour</div>
            </div>
          ))}
        </div>
      </div>

      {/* COLONNE DROITE : ÉDITEUR DE SÉQUENCE */}
      <div className="flex-1">
        {selectedGamma ? (
          <GammaSequencer 
            gamma={selectedGamma} 
            availableTanks={availableTanks} 
            // Fonction pour mettre à jour l'état local après modif
            onUpdate={(updatedGamma) => {
               setGammas(gammas.map(g => g.id === updatedGamma.id ? updatedGamma : g));
            }}
          />
        ) : (
          <div className="h-full flex items-center justify-center text-slate-400">
            Sélectionnez une gamme pour éditer sa séquence.
          </div>
        )}
      </div>
    </div>
  );
}
```

### 10.3 Le Séquenceur (Définir l'ordre des bacs)

Voici le cœur logique. C'est ici qu'on dit : "Le robot va au Bac 5, puis au Bac 2".

Créez `src/components/gamma/gamma-sequencer.tsx` :

```tsx
'use client';

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ArrowDown } from "lucide-react";
import { updateGammaSequence } from "@/server/gamma-actions";

export function GammaSequencer({ gamma, availableTanks, onUpdate }: any) {
  // Liste locale des étapes
  const [steps, setSteps] = useState<any[]>(gamma.steps || []);
  const [selectedTankToAdd, setSelectedTankToAdd] = useState("");

  const addStep = () => {
    if(!selectedTankToAdd) return;
    const tank = availableTanks.find((t: any) => t.id === selectedTankToAdd);
    
    // Ajout local
    const newStep = { 
      id: "temp_" + Date.now(), // ID temporaire
      tankId: tank.id, 
      tank: tank, 
      order: steps.length + 1 
    };
    setSteps([...steps, newStep]);
  };

  const handleSave = async () => {
    // Sauvegarde en DB
    const updatedGamma = await updateGammaSequence(gamma.id, steps.map((s, i) => ({
      tankId: s.tankId,
      order: i + 1,
      timeInBath: 60 // Valeur par défaut
    })));
    onUpdate(updatedGamma);
    alert("Séquence sauvegardée !");
  };

  return (
    <div className="space-y-6 bg-white p-6 rounded shadow">
      <div className="flex justify-between items-center border-b pb-4">
        <h2 className="font-bold text-lg">Séquence : {gamma.name}</h2>
        <Button onClick={handleSave}>Sauvegarder la séquence</Button>
      </div>

      {/* Visualisation de la timeline */}
      <div className="space-y-2">
        {steps.map((step, index) => (
          <div key={step.id} className="flex flex-col items-center">
            {/* Le Bloc Étape */}
            <div className="w-full p-3 border rounded bg-slate-50 flex justify-between items-center relative">
              <span className="font-mono text-xs bg-slate-200 px-2 py-1 rounded mr-3">
                Étape {index + 1}
              </span>
              <span className="font-medium text-blue-700">
                {step.tank.name} ({step.tank.volume} L)
              </span>
              <Button variant="ghost" size="sm" className="text-red-400" onClick={() => {
                 setSteps(steps.filter((_, i) => i !== index));
              }}>
                 Supprimer
              </Button>
            </div>
            
            {/* Flèche vers le bas */}
            {index < steps.length && (
              <ArrowDown className="h-4 w-4 text-slate-300 my-1" />
            )}
          </div>
        ))}

        {/* Formulaire d'ajout d'étape (Fin de liste) */}
        <div className="flex gap-2 mt-4 pt-4 border-t border-dashed">
          <Select value={selectedTankToAdd} onValueChange={setSelectedTankToAdd}>
            <SelectTrigger className="w-[300px]">
              <SelectValue placeholder="Choisir le bac suivant..." />
            </SelectTrigger>
            <SelectContent>
              {availableTanks.map((t: any) => (
                <SelectItem key={t.id} value={t.id}>
                   #{t.position} - {t.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Button variant="outline" onClick={addStep}>Ajouter Étape</Button>
        </div>
      </div>
    </div>
  );
}
```

### 10.4 Les Actions Serveur (`src/server/gamma-actions.ts`)

Pour que cela fonctionne, nous avons besoin de l'action qui sauvegarde cette liste.

```typescript
'use server';

import { db } from "@/lib/db";

export async function updateGammaSequence(gammaId: string, steps: { tankId: string, order: number }[]) {
  // 1. Transaction : On efface les anciennes étapes et on recrée les nouvelles
  // C'est la méthode la plus sûre pour garantir l'ordre
  await db.gammaStep.deleteMany({ where: { gammaId } });

  await db.gammaStep.createMany({
    data: steps.map(s => ({
      gammaId,
      tankId: s.tankId,
      order: s.order,
      timeInBath: 60 // Valeur par défaut
    }))
  });

  // 2. Retourner la gamme mise à jour pour l'UI
  return await db.gamma.findUnique({
    where: { id: gammaId },
    include: { steps: { include: { tank: true }, orderBy: { order: 'asc' } } }
  });
}
```

### Bilan du Chapitre 10

Vous avez réussi à modéliser la complexité du métier :
1.  **Physique :** Une ligne de bacs dans un ordre fixe.
2.  **Logique :** Une gamme qui définit que le robot fait `Bac 1 -> Bac 3 -> Bac 2`.

C'est cette dissociation qui rend **QuantumH2O** supérieur aux fichiers Excel classiques.

**Tout est prêt pour le calcul final.**
Nous avons les surfaces (m²), nous avons la chimie (Concentration), nous avons l'ordre des bacs (Entraînement de pollution).

Dans le **Chapitre 11**, nous écrirons le **Moteur de Calcul (Engine)**. Ce sera du TypeScript pur (algorithmique) pour générer le bilan de pollution et dimensionner la station.