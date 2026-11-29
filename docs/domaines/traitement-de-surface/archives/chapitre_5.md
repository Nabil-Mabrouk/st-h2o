# L'Interface Utilisateur et le Système de Design

Nous avons une base de données solide capable de modéliser une usine complexe. Mais pour l'instant, c'est une boîte noire. Dans ce chapitre, nous allons construire le "Cockpit" de l'application : le **Dashboard**.

Nous utiliserons **shadcn/ui**. Ce n'est pas une librairie de composants classique (comme Bootstrap ou MUI). C'est une collection de composants réutilisables que l'on copie-colle directement dans notre code. C'est le standard actuel pour les applications React professionnelles car cela offre une liberté totale de personnalisation.

## 5.1 Installation de Shadcn/ui

Ouvrez votre terminal à la racine du projet :

1. **Initialisation :**

    ```bash
    npx shadcn@latest init
    ```
    
    Répondez aux questions :
    
    *   Style: **Default**
    *   Base Color: **Slate**
    *   CSS Variables: **Yes**

2. **Installation des composants de base :**

    Nous allons avoir besoin de boutons, de cartes, de champs de texte et de boîtes de dialogue.
    
    ```bash
    npx shadcn@latest add button card input label dialog sheet form
    ```
    
    Nous aurons aussi besoin d'icônes. Installons `lucide-react` (standard avec shadcn) :
    ```bash
    npm install lucide-react
    ```

## 5.2 Préparation de la Base de Données

Avant de construire l'interface, finalisons la configuration de Prisma. Nous utilisons Next.js avec Turbopack, ce qui implique l'utilisation du moteur "client" pour les environnements Edge.

**Étape 1 : Configurez votre `schema.prisma`**

Assurez-vous que votre schéma contient bien :

```prisma
generator client {
  provider = "prisma-client"
  output   = "../app/generated/prisma"
  engineType = "client"
}

datasource db {
  provider = "postgresql"
}
```

**Étape 2 : Installez l'adaptateur PostgreSQL**

```bash
npm install @prisma/adapter-pg pg
```

**Étape 3 : Créez la configuration Prisma globale**

Créez le fichier `src/lib/db.ts` avec l'adaptateur :

```typescript
// src/lib/db.ts
import { PrismaClient } from '../app/generated/prisma/client';
import { Pool } from 'pg';
import { PrismaPg } from '@prisma/adapter-pg';

const connectionString = process.env.DATABASE_URL!;
const pool = new Pool({ connectionString });
const adapter = new PrismaPg(pool);

const globalForPrisma = globalThis as unknown as { prisma: PrismaClient };

export const db =
  globalForPrisma.prisma ||
  new PrismaClient({ 
    adapter,
    log: ["query"],
  });

if (process.env.NODE_ENV !== "production") globalForPrisma.prisma = db;
```

**Étape 4 : Créez et appliquez la migration**

```bash
npx prisma migrate dev --name init
```

Cette commande créera les tables dans votre base de données PostgreSQL. Si elle échoue, vérifiez que `DATABASE_URL` est correctement configuré dans votre `.env`.

## 5.3 Organisation des Routes (Route Groups)

Une application SaaS a généralement deux parties distinctes :
1.  Le **Site Marketing** (Landing page, Blog) -> Accessible à tous.
2.  L'**Application** (Dashboard, Configurateur) -> Nécessite une connexion (authentification).

Next.js nous permet de séparer ces mondes proprement avec des "Groupes de Routes" (dossiers avec parenthèses).

Réorganisez votre dossier `src/app` comme ceci :

```text
src/app/
├── (marketing)/      <- Nouveau dossier
│   └── page.tsx      <- Déplacez votre page d'accueil ici
├── (dashboard)/      <- Nouveau dossier
│   ├── layout.tsx    <- Le layout avec la Sidebar
│   └── dashboard/    <- La route /dashboard
│       └── page.tsx
├── globals.css
└── layout.tsx        <- Le RootLayout (reste à la racine)
```

*(Note : Les dossiers entre parenthèses ne changent pas l'URL. `(dashboard)/dashboard` sera accessible via `monsite.com/dashboard`)*.

## 5.4 Le Layout du Dashboard (Sidebar)

Nous allons créer une barre latérale persistante pour naviguer entre les projets et la bibliothèque chimique.

Créez le fichier `src/app/(dashboard)/layout.tsx` :

```tsx
import Link from "next/link";
import { Factory, Home, Settings, FlaskConical } from "lucide-react"; // Icônes

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex h-screen w-full bg-slate-50">
      {/* SIDEBAR GAUCHE */}
      <aside className="w-64 border-r bg-white hidden md:flex flex-col">
        <div className="h-16 flex items-center px-6 border-b">
          <Factory className="h-6 w-6 text-blue-600 mr-2" />
          <span className="font-bold text-lg tracking-tight">QuantumH2O</span>
        </div>
        
        <nav className="flex-1 p-4 space-y-2">
          <Link href="/dashboard" className="flex items-center px-4 py-2 text-slate-700 hover:bg-slate-100 rounded-md">
            <Home className="h-5 w-5 mr-3" />
            Mes Projets
          </Link>
          <Link href="/library" className="flex items-center px-4 py-2 text-slate-700 hover:bg-slate-100 rounded-md">
            <FlaskConical className="h-5 w-5 mr-3" />
            Bibliothèque Chimie
          </Link>
          <Link href="/settings" className="flex items-center px-4 py-2 text-slate-700 hover:bg-slate-100 rounded-md">
            <Settings className="h-5 w-5 mr-3" />
            Paramètres
          </Link>
        </nav>
        
        <div className="p-4 border-t">
          <div className="text-sm text-slate-500">Connecté en tant que Admin</div>
        </div>
      </aside>

      {/* CONTENU PRINCIPAL */}
      <main className="flex-1 overflow-auto">
        {children}
      </main>
    </div>
  );
}
```

## 5.5 Créer un Projet (Server Actions)

Avant d'afficher des projets, il faut pouvoir en créer un. Nous allons utiliser une **Server Action** pour insérer les données en base directement depuis un formulaire.

Créez un fichier `src/server/actions.ts` :

```typescript
'use server'; // Indispensable !

import { db } from "@/lib/db";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

// Pour l'instant, on hardcode l'ID utilisateur (on fera l'auth au chapitre suivant)
const MOCK_USER_ID = "user_demo_123"; 

export async function createProject(formData: FormData) {
  const name = formData.get("name") as string;
  const description = formData.get("description") as string;

  if (!name) return;

  // 1. Création (si User n'existe pas, on le crée à la volée pour la démo)
  // En prod, on utilisera l'ID de la session
  let user = await db.user.findFirst();
  if (!user) {
    user = await db.user.create({ 
      data: { email: "demo@quantumh2o.com", name: "Demo Eng" } 
    });
  }

  const project = await db.project.create({
    data: {
      name,
      description,
      userId: user.id,
    },
  });

  // 2. Rafraîchir le dashboard et rediriger vers le configurateur
  revalidatePath("/dashboard");
  redirect(`/project/${project.id}`);
}
```

## 5.6 La Page Dashboard (Liste des projets)

Enfin, créons la page qui liste les projets et contient le bouton "Nouveau Projet".

Dans `src/app/(dashboard)/dashboard/page.tsx` :

```tsx
import { db } from "@/lib/db";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardDescription, CardFooter } from "@/components/ui/card";
import { Plus } from "lucide-react";
import { Dialog, DialogTrigger, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { createProject } from "@/server/actions";

export default async function DashboardPage() {
  // Récupération des données DIRECTEMENT dans le composant (Server Component)
  // Pas besoin de fetch('/api/projects'), on appelle la DB directement.
  const projects = await db.project.findMany({
    orderBy: { createdAt: 'desc' }
  });

  return (
    <div className="p-8">
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-3xl font-bold text-slate-900">Projets</h1>
        
        {/* MODAL DE CRÉATION */}
        <Dialog>
          <DialogTrigger asChild>
            <Button><Plus className="mr-2 h-4 w-4" /> Nouveau Projet</Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Créer un nouveau projet</DialogTitle>
            </DialogHeader>
            <form action={createProject} className="space-y-4 mt-4">
              <div>
                <label className="text-sm font-medium">Nom du projet</label>
                <input name="name" className="flex h-10 w-full rounded-md border border-input px-3 py-2 text-sm" required placeholder="ex: Usine Renault Tanger" />
              </div>
              <div>
                <label className="text-sm font-medium">Description</label>
                <textarea name="description" className="flex min-h-[80px] w-full rounded-md border border-input px-3 py-2 text-sm" placeholder="Traitement de surface aluminium..." />
              </div>
              <Button type="submit" className="w-full">Créer et Configurer</Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* GRILLE DES PROJETS */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {projects.length === 0 && (
          <p className="text-slate-500">Aucun projet pour le moment.</p>
        )}
        
        {projects.map((project) => (
          <Card key={project.id} className="hover:shadow-md transition-shadow">
            <CardHeader>
              <CardTitle>{project.name}</CardTitle>
              <CardDescription>{project.description}</CardDescription>
            </CardHeader>
            <CardFooter className="text-sm text-slate-500">
              Créé le {project.createdAt.toLocaleDateString()}
            </CardFooter>
          </Card>
        ))}
      </div>
    </div>
  );
}
```

### Bilan du Chapitre 5

Si vous lancez `npm run dev` et allez sur `http://localhost:3000/dashboard`, vous devriez voir une interface professionnelle.

1.  Vous avez une barre latérale.
2.  Vous pouvez cliquer sur "Nouveau Projet".
3.  Une modale s'ouvre.
4.  En validant, le projet s'écrit dans PostgreSQL, la page se rafraîchit et vous redirige (pour l'instant vers une 404 car nous n'avons pas fait la page `/project/[id]`, c'est normal).

**Ce que nous avons résolu :** La configuration de Prisma avec l'adaptateur PostgreSQL pour l'Edge Runtime, puis l'application des migrations pour créer la structure de base de données. Ces étapes sont essentielles quand on utilise Turbopack et déploie sur des environnements Edge.

C'est la puissance de **Next.js App Router** : pas d'API REST à coder, pas de `useEffect` compliqué pour charger les données. Tout est fluide.

Dans le **Chapitre 6**, nous attaquerons le cœur de la bête : **Le Configurateur de Ligne**. Nous mettrons en place le système de **Drag & Drop** pour dessiner l'usine.