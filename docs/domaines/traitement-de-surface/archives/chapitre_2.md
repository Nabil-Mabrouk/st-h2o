# Architecture Technique et Choix Technologiques

Dans le chapitre précédent, nous avons défini le besoin : remplacer des feuilles Excel fragiles et opaques par une application web robuste, visuelle et collaborative capable de simuler la réalité complexe d'un atelier de traitement de surface.

Pour construire **QuantumH2O**, nous ne pouvons pas nous permettre de choisir des technologies "à la mode" uniquement pour le plaisir. Nous devons choisir des outils qui garantissent la **rigueur scientifique**, la **maintenabilité** et la **flexibilité de déploiement**.

Voici l'architecture technique que nous allons déployer et pourquoi elle est parfaitement adaptée à notre mission.

## La Vue d'Ensemble : Le "Modern Fullstack"

Notre stack repose sur une philosophie unifiée : **TypeScript de bout en bout**.
Du clic sur un bouton dans le navigateur jusqu'à la requête en base de données, en passant par le moteur de calcul, tout est écrit dans un seul langage. Cela réduit la charge cognitive, facilite le partage de code (ex: les types des unités de mesure) et élimine une classe entière de bugs.

**La Stack QuantumH2O :**

*   **Framework :** Next.js 14+ (App Router)
*   **Langage :** TypeScript
*   **Base de données :** PostgreSQL
*   **ORM :** Prisma
*   **État (Frontend) :** Zustand
*   **Infrastructure :** Docker & Nginx sur Ubuntu

## Le Cœur : Next.js (App Router)

Pourquoi Next.js est-il l'outil idéal pour un logiciel d'ingénierie SaaS ?

1.  **L'Hybridation Serveur/Client :** C'est la fonctionnalité clé.

    *   **Côté Serveur (Server Components) :** Nous allons gérer nos données sensibles (la bibliothèque de chimie propriétaire, les algorithmes de coûts) sur le serveur. Ces logiques ne sont jamais exposées au navigateur, protégeant ainsi notre savoir-faire.
    *   **Côté Client (Client Components) :** Le configurateur de ligne (l'interface visuelle) sera une application React pure, ultra-rapide et interactive.
    *   Next.js nous permet de mélanger ces deux mondes dans le même projet de manière transparente.

2.  **L'API Intégrée (Server Actions) :** Nous n'avons pas besoin de créer une API REST complexe séparée. Avec les *Server Actions*, nos formulaires appellent directement des fonctions asynchrones sécurisées. C'est plus simple à maintenir et parfait pour gérer les mises à jour de projets complexes.

## La Rigueur : TypeScript

Dans une application de blog, confondre un chiffre et une chaîne de caractères est un bug mineur. Dans **QuantumH2O**, confondre des `m3/h` avec des `L/min` est une erreur critique de dimensionnement.

TypeScript est notre filet de sécurité. Il nous permet de définir des contrats stricts :

```typescript
interface Tank {
  volume: number; // Impossible d'y mettre du texte
  temperature: number;
}
```
Si nous essayons de multiplier un volume par le nom d'un client dans le code, l'application refusera de compiler. Nous attrapons les erreurs mathématiques avant même qu'elles n'arrivent en production.

## La Mémoire : PostgreSQL & Prisma (Le Modèle de Données)

C'est ici que réside l'intelligence métier de QuantumH2O. La modélisation des données d'un atelier de traitement de surface est complexe car nous devons distinguer l'infrastructure physique de son utilisation logique.

Nous devons modéliser deux concepts distincts que les bases NoSQL géreraient mal :

1.  **La Ligne (Le Physique) :** C'est l'installation "en dur".

    *   C'est une suite de cuves immobiles (Position 1, Position 2... Position N).
    *   *Exemple :* Le Bac n°5 est une cuve de 1000 Litres. Il ne bouge pas.
    *   *En base de données :* Table `Line` liée à une table `Tank`.

2.  **La Gamme (Le Procédé) :** C'est le scénario de traitement (le chemin du robot).

    *   Le robot ne suit pas forcément l'ordre linéaire des bacs. Il peut sauter des étapes ou revenir en arrière (ex: 1 -> 2 -> 5 -> 2 -> 8).
    *   Une même ligne physique peut traiter plusieurs gammes simultanément (ex: 20m²/jour en "Gamme A" et 50m²/jour en "Gamme B").
    *   Par conséquent, un bac "voit" passer des surfaces différentes selon les gammes qui l'utilisent.
    *   *En base de données :* Table `Gamma` liée à `GammaStep` (Étape de gamme).

**Pourquoi PostgreSQL ?**

C'est le standard industriel pour gérer ces relations complexes avec intégrité.

**Pourquoi Prisma ?**

Prisma est un ORM (Object-Relational Mapping) moderne. Il nous permettra d'interroger ces relations "n-to-n" (plusieurs gammes sur plusieurs bacs) avec une simplicité déconcertante, tout en gardant le typage TypeScript.

## L'Interactivité : Zustand

Le défi majeur de l'interface utilisateur est le **Configurateur**.
L'utilisateur va définir des gammes, déplacer des étapes, ajuster des surfaces traitées. Chaque action doit recalculer les débits instantanément sans recharger la page.

React possède un système de gestion d'état interne, mais il peut être lent pour des mises à jour fréquentes sur des objets imbriqués complexes. Nous utiliserons **Zustand**. C'est une librairie de gestion d'état légère et rapide qui gérera la "mémoire vive" de notre configurateur avant la sauvegarde définitive en base de données.

## Le Déploiement : Docker

Nous avons une contrainte spécifique : nous déployons sur un serveur Ubuntu existant, mais nous voulons aussi pouvoir proposer QuantumH2O en version "Privée" (On-Premise) pour des clients industriels.

**Docker** est la réponse absolue.
Nous allons emballer toute l'application (le code Next.js, les dépendances, le moteur de calcul) dans un conteneur standardisé.

*   **Portabilité :** Que ce soit sur votre machine de développement, sur le serveur Ubuntu de production ou sur le serveur interne d'un client, le logiciel s'exécutera *exactement* de la même manière.
*   **Isolation :** Votre serveur Ubuntu héberge déjà d'autres applications. Avec Docker, QuantumH2O aura sa propre version de Node.js isolée, sans risque de conflit ("Dependency Hell").

##  Résumé de l'Architecture

Voici comment les pièces s'assemblent pour résoudre notre problème :

1.  **L'utilisateur** accède à l'application.
2.  **Next.js** charge le projet depuis **PostgreSQL**.
3.  L'utilisateur définit ses **Gammes** (ex: "Gamme Alu : 50m²/h") via l'interface React (**Zustand**).
4.  Le moteur de calcul (**TypeScript**) croise les données "Physiques" (Bacs) et "Logiques" (Gammes) pour déterminer la charge polluante de chaque bac.
5.  Les résultats permettent de dimensionner les réseaux d'effluents pour le Zéro Rejet.

---

Cette architecture est conçue pour être scalable et précise. Elle ne simplifie pas la réalité industrielle, elle l'épouse.

Dans le **Chapitre 3**, nous allons passer à la pratique : préparer notre environnement de développement, installer Docker et initialiser le dépôt de code QuantumH2O.