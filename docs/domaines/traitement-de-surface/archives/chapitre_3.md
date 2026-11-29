# Initialisation de l'Environnement de Développement

La théorie est posée. L'architecture est validée. Il est temps de construire **QuantumH2O**.

Dans ce chapitre, nous allons transformer un dossier vide en une application Next.js fonctionnelle, connectée à une base de données PostgreSQL isolée dans Docker. L'objectif est d'avoir, à la fin de ce chapitre, une "Page Blanche" techniquement parfaite, prête à accueillir notre logique métier.

## Les Prérequis

Avant de taper la première commande, assurez-vous d'avoir installé les outils suivants sur votre machine de développement (Mac, Windows ou Linux) :

1.  **Node.js (LTS version) :** Le moteur d'exécution (version 18 ou 20 recommandée).
2.  **Docker Desktop (ou Docker Engine) :** Indispensable pour faire tourner notre base de données localement sans polluer votre système.
3.  **Visual Studio Code (VS Code) :** L'éditeur de code standard pour l'écosystème TypeScript.
4.  **Git :** Pour le versionning du code.

## Création du projet Next.js

Nous allons utiliser l'outil officiel de Next.js pour échafauder l'application. Ouvrez votre terminal et placez-vous dans votre dossier de projets.

Exécutez la commande suivante :

```bash
npx create-next-app@latest quantumh2o
```

L'outil va vous poser une série de questions. Voici les réponses strictes pour respecter notre architecture "Production Ready" :

*   Would you like to use TypeScript? **Yes** (Non-négociable)
*   Would you like to use ESLint? **Yes** (Pour la qualité du code)
*   Would you like to use Tailwind CSS? **Yes** (Pour le styling)
*   Would you like to use `src/` directory? **Yes** (Pour séparer le code des fichiers de config)
*   Would you like to use App Router? **Yes** (C'est notre architecture cible)
*   Would you like to customize the default import alias (@/*)? **Yes** (Tapez Entrée pour valider `@/*`)

Une fois l'installation terminée, entrez dans le dossier :
```bash
cd quantumh2o
```

## Nettoyage du "Boilerplate"

Par défaut, Next.js installe une page de démonstration avec le logo Vercel. Nous voulons une toile vierge.

1.  **Nettoyer le CSS :** Ouvrez `src/app/globals.css`. Supprimez tout le contenu et gardez *uniquement* les directives Tailwind :

    ```css
    @import "tailwindcss";
    ```

2.  **Nettoyer la Page d'accueil :** Ouvrez `src/app/page.tsx`. Remplacez tout le contenu par ceci :

    ```tsx
    export default function Home() {
      return (
        <main className="flex min-h-screen flex-col items-center justify-center p-24">
          <h1 className="text-4xl font-bold">QuantumH2O</h1>
          <p className="text-xl text-gray-500 mt-2">Engineering Platform</p>
        </main>
      );
    }
    ```

Vous pouvez maintenant lancer le serveur de développement pour vérifier :
```bash
npm run dev
```
Rendez-vous sur `http://localhost:3000`. Vous devriez voir votre titre s'afficher proprement.

## La Base de Données (Docker)

C'est ici que nous nous distinguons d'un projet amateur. Nous n'allons pas installer PostgreSQL directement sur votre ordinateur. Nous allons le lancer dans un conteneur **Docker**. Cela garantit que tous les développeurs du projet (et le serveur de prod) utilisent exactement la même version de la base de données.

Créez un fichier nommé `docker-compose.yml` à la racine du projet (au même niveau que `package.json`) :

```yaml
version: '3.8'

services:
  # Service Base de Données
  postgres:
    image: postgres:15-alpine
    container_name: quantumh2o_db
    environment:
      POSTGRES_USER: quantum_user
      POSTGRES_PASSWORD: quantum_password
      POSTGRES_DB: quantumh2o
    ports:
      - "5432:5432"
    volumes:
      - db_data:/var/lib/postgresql/data
    restart: always

volumes:
  db_data:
```

Lancez la base de données :
```bash
docker-compose up -d
```
Docker va télécharger l'image PostgreSQL et lancer le serveur en arrière-plan. Votre base de données est active sur le port 5432.

## Initialisation de Prisma (ORM)

Maintenant, nous devons connecter Next.js à cette base de données.

1.  Installez Prisma en dépendance de développement :

    ```bash
    npm install prisma --save-dev
    ```

2.  Initialisez Prisma :

    ```bash
    npx prisma init
    ```

Cela va créer un dossier `prisma/` et un fichier `.env`.

3.  Configurez la connexion. Ouvrez le fichier `.env` à la racine et modifiez la ligne `DATABASE_URL` pour qu'elle corresponde aux identifiants définis dans votre `docker-compose.yml` :

    ```env
    # Format: postgresql://USER:PASSWORD@HOST:PORT/DB_NAME
    DATABASE_URL="postgresql://quantum_user:quantum_password@localhost:5432/quantumh2o?schema=public"
    ```

4.  Vérifions que tout fonctionne en définissant un premier modèle "Test". Ouvrez `prisma/schema.prisma` et ajoutez ceci à la fin :

    ```prisma
    model SystemCheck {
      id        String   @id @default(cuid())
      status    String
      createdAt DateTime @default(now())
    }
    ```

5.  Envoyez ce schéma à la base de données ("Push") :

    ```bash
    npx prisma db push
    ```

Si vous voyez le message `🚀  Your database is now in sync with your Prisma schema`, félicitations ! Votre application Next.js est physiquement connectée à votre base de données PostgreSQL dockerisée.

## Configuration de Git

Enfin, sécurisons notre travail.

1.  Créez un dépôt sur GitHub (ou GitLab) nommé `quantumh2o`.
2.  Initialisez git localement :

    ```bash
    git init
    git add .
    git commit -m "Initial commit: Setup Next.js, Docker and Prisma"
    git branch -M main
    git remote add origin https://github.com/VOTRE_USER/quantumh2o.git
    git push -u origin main
    ```

## Bilan du Chapitre 3

Nous avons maintenant :

1.  Une application **Next.js** propre.
2.  Un style **Tailwind CSS** configuré.
3.  Une base de données **PostgreSQL** qui tourne dans un conteneur **Docker**.
4.  Une connexion **Prisma** validée entre les deux.

L'infrastructure locale est prête. Dans le **Chapitre 4**, nous allons attaquer la structure de la base de données réelle : les tables `Project`, `Line`, `Tank` et `Gamma`. C'est là que QuantumH2O va commencer à prendre forme.