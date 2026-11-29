# Modélisation des Données Métier

Une application SaaS robuste repose sur une base de données bien conçue. Si notre schéma est bancal, tout le code que nous écrirons par la suite (le configurateur, le moteur de calcul) sera compliqué à maintenir.

Dans ce chapitre, nous allons définir le fichier `schema.prisma`. C'est le plan d'architecte de **QuantumH2O**. Nous allons traduire les concepts de "Ligne", "Bac", "Gamme" et "Chimie" en tables relationnelles.

## La Stratégie de Modélisation

Ouvrez le fichier `prisma/schema.prisma` dans votre éditeur.
Nous allons le construire section par section. Vous pouvez supprimer le modèle `SystemCheck` créé au chapitre précédent.

L'identifiant unique (`id`) est crucial. Nous utiliserons le format `cuid()` (Collision Resistant Unique Identifier). C'est plus moderne et plus sûr que les simples nombres entiers (1, 2, 3) pour une application web distribuée.

## Le Noyau SaaS (Utilisateurs et Projets)

Commençons par la base : qui utilise l'app et sur quoi travaillent-ils ?

Ajoutez ce code dans `schema.prisma` :

```prisma
// --- GESTION UTILISATEURS ---

model User {
  id        String    @id @default(cuid())
  email     String    @unique
  name      String?
  createdAt DateTime  @default(now())
  
  // Relations
  projects  Project[]
}

model Project {
  id          String   @id @default(cuid())
  name        String
  description String?
  createdAt   DateTime @default(now())
  updatedAt   DateTime @updatedAt
  
  // Relation: Un projet appartient à un User
  userId      String
  user        User     @relation(fields: [userId], references: [id])

  // Le contenu du projet
  lines       TreatmentLine[]
  networks    EffluentNetwork[]
}
```

## La Bibliothèque Chimique (Chemical Library)

QuantumH2O doit posséder une "intelligence" chimique. Nous allons créer une table pour stocker les produits standards (Acides, Dégraissants, etc.).

```prisma
// --- BIBLIOTHÈQUE CHIMIQUE ---

model ChemicalProduct {
  id            String  @id @default(cuid())
  name          String  // ex: "Dégraissant 305"
  supplier      String? // ex: "Chimie Corp"
  
  // Données Physiques
  density       Float   // Densité
  concentration Float   // Concentration commerciale (ex: 100% ou 50%)
  
  // La composition polluante est stockée en JSON pour la flexibilité
  // ex: { "COD": 500, "Ni": 0, "P": 12.5 } (en g/kg)
  pollutants    Json    
  
  // Relations: Quels bacs utilisent ce produit ?
  tanks         Tank[]
}
```
*Note : Nous utilisons le type `Json` pour les polluants. Cela nous permet d'ajouter de nouveaux types de polluants (Fluorures, Cyanures...) sans devoir modifier la structure de la base de données à chaque fois.*

## L'Infrastructure Physique (Lignes et Bacs)

C'est la représentation "Hardware" de l'usine. Les cuves immobiles.

```prisma
// --- INFRASTRUCTURE PHYSIQUE ---

model TreatmentLine {
  id          String   @id @default(cuid())
  name        String   // ex: "Ligne Automatique Zinc"
  
  projectId   String
  project     Project  @relation(fields: [projectId], references: [id], onDelete: Cascade)
  
  tanks       Tank[]   // Les bacs physiques de cette ligne
  gammas      Gamma[]  // Les gammes qui tournent sur cette ligne
}

model Tank {
  id          String   @id @default(cuid())
  position    Int      // Ordre physique (1, 2, 3...)
  name        String   // ex: "Dégraissage Chimique"
  volume      Float    // En Litres
  temperature Float    @default(20.0) // En °C
  
  lineId      String
  line        TreatmentLine @relation(fields: [lineId], references: [id], onDelete: Cascade)

  // Chimie du bac (Optionnel, car un rinçage n'a pas de produit chimique initial)
  chemicalId  String?
  chemical    ChemicalProduct? @relation(fields: [chemicalId], references: [id])
  bathConcentration Float? // Concentration de mise en bain (%)

  // Connexions Hydrauliques (Vers où va l'eau ?)
  rinsingNetworkId String?
  rinsingNetwork   EffluentNetwork? @relation("RinsingFlow", fields: [rinsingNetworkId], references: [id])

  dumpingNetworkId String?
  dumpingNetwork   EffluentNetwork? @relation("DumpingFlow", fields: [dumpingNetworkId], references: [id])

  // Utilisation dans les Gammes
  usedInSteps GammaStep[]
}
```

## Le Procédé Logique (Gammes)

C'est ici que nous intégrons la distinction cruciale **Ligne vs Gamme**.
Une gamme définit *comment* les pièces circulent.

```prisma
// --- PROCÉDÉ & PRODUCTION ---

model Gamma {
  id             String   @id @default(cuid())
  name           String   // ex: "Finition Noire"
  
  // Données de Production
  surfacePerDay  Float    // m² traités par jour sur cette gamme
  partsPerDay    Int?     // Nombre de pièces (optionnel)
  dragOut        Float    // Entraînement moyen (L/m²) pour cette gamme

  lineId         String
  line           TreatmentLine @relation(fields: [lineId], references: [id], onDelete: Cascade)

  steps          GammaStep[] // La séquence logique
}

model GammaStep {
  id        String @id @default(cuid())
  order     Int    // Étape 1, Étape 2...
  
  // Paramètres spécifiques à l'étape
  timeInBath Int?  // Temps de séjour (secondes)

  // Relation vers le Parent (Gamme)
  gammaId   String
  gamma     Gamma  @relation(fields: [gammaId], references: [id], onDelete: Cascade)

  // Relation vers le Physique (Quel bac est utilisé à cette étape ?)
  tankId    String
  tank      Tank   @relation(fields: [tankId], references: [id])
}
```

## Les Réseaux de Collecte (Pour le Zéro Rejet)

Enfin, pour dimensionner la station, nous devons savoir où vont les tuyaux.

```prisma
// --- RÉSEAUX D'EFFLUENTS ---

model EffluentNetwork {
  id          String   @id @default(cuid())
  name        String   // ex: "Réseau Acido-Basique"
  description String?
  
  projectId   String
  project     Project  @relation(fields: [projectId], references: [id], onDelete: Cascade)

  // Qui se déverse ici ?
  rinsingSources Tank[] @relation("RinsingFlow") // Les débordements continus
  dumpingSources Tank[] @relation("DumpingFlow") // Les vidanges périodiques
}
```

## Application des Changements

Maintenant que notre modèle est défini, nous devons l'appliquer à notre base de données locale (celle qui tourne dans Docker).

Ouvrez votre terminal et lancez :

```bash
npx prisma db push
```

Cette commande va :

1.  Se connecter à PostgreSQL.
2.  Créer toutes les tables (`User`, `Project`, `Gamma`, etc.) avec les bonnes colonnes et les bonnes clés étrangères.
3.  Générer le **Client Prisma** (la librairie TypeScript qui nous permet d'utiliser ces tables dans notre code).

Pour vérifier que tout est en ordre, vous pouvez lancer l'interface visuelle de Prisma :

```bash
npx prisma studio
```
Cela ouvrira une page web où vous pourrez voir vos tables vides, prêtes à recevoir des données.

## Bilan du Chapitre 4

Nous avons accompli une étape majeure. Nous avons transformé la complexité d'un atelier de traitement de surface en un modèle de données structuré et typé.

*   Nous distinguons le matériel (**Tank**) du procédé (**Gamma**).
*   Nous avons centralisé la chimie (**ChemicalProduct**).
*   Nous avons préparé le terrain pour les calculs hydrauliques (**EffluentNetwork**).

Dans le **Chapitre 5**, nous allons commencer à construire l'interface utilisateur (UI). Nous allons installer notre librairie de composants (**shadcn/ui**) et créer le Layout principal de l'application (Barre latérale, Navigation).