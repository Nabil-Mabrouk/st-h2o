# Chapitre 12 : Déploiement en Production (Docker & Ubuntu)

Votre application fonctionne parfaitement en local. Il est temps de la mettre en ligne.
Pour cela, nous n'allons pas simplement copier les fichiers. Nous allons construire une **Image Docker Optimisée**.

### 12.1 Optimisation de Next.js (`standalone`)

Par défaut, Next.js a besoin de tout le dossier `node_modules` pour tourner, ce qui est lourd. Le mode "Standalone" permet à Next.js de détecter exactement quels fichiers sont nécessaires et de créer un dossier minimaliste pour la production.

Ouvrez `next.config.mjs` (ou `.js`) et ajoutez la ligne `output: 'standalone'` :

```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  // ... autres configs
};

export default nextConfig;
```

### 12.2 Le Dockerfile Multi-Stage

Nous allons créer un fichier `Dockerfile` à la racine qui utilise la technique "Multi-Stage Build".
1.  **Stage Deps :** Installe les dépendances.
2.  **Stage Builder :** Compile le projet TypeScript.
3.  **Stage Runner :** Crée l'image finale ultra-légère (Alpine Linux) avec juste le nécessaire.

Créez le fichier `Dockerfile` (sans extension) :

```dockerfile
# 1. Install dependencies only when needed
FROM node:18-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
# Installation propre pour la CI/Prod
RUN npm ci

# 2. Rebuild the source code only when needed
FROM node:18-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# Génération du client Prisma
RUN npx prisma generate
# Compilation Next.js
RUN npm run build

# 3. Production image, copy all the files and run next
FROM node:18-alpine AS runner
WORKDIR /app
ENV NODE_ENV production

# Création d'un utilisateur non-root pour la sécurité
RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

# Copie des fichiers statiques et du build standalone
COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE 3000
ENV PORT 3000
ENV HOSTNAME "0.0.0.0"

CMD ["node", "server.js"]
```

### 12.3 Configuration Docker Compose (Production)

Créez un fichier spécifique pour la prod : `docker-compose.prod.yml`.

```yaml
version: '3.8'

services:
  # Base de données
  postgres:
    image: postgres:15-alpine
    container_name: quantum_db_prod
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:
      - ./pgdata_prod:/var/lib/postgresql/data # Persistance sur le disque hôte
    restart: always

  # Application Next.js
  app:
    container_name: quantum_app_prod
    build:
      context: .
      dockerfile: Dockerfile
    environment:
      DATABASE_URL: postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}?schema=public
      NEXTAUTH_SECRET: ${NEXTAUTH_SECRET}
      NEXTAUTH_URL: ${NEXTAUTH_URL}
    ports:
      - "3000:3000" # Expose le port 3000 (sera capté par Nginx hôte)
    depends_on:
      - postgres
    restart: always

# Réseau interne (optionnel, Docker le fait par défaut)
```

### 12.4 Déploiement sur le Serveur Ubuntu

Connectez-vous à votre serveur via SSH.

1.  **Cloner le projet :**
    ```bash
    git clone https://github.com/votre-user/quantumh2o.git
    cd quantumh2o
    ```

2.  **Créer le fichier d'environnement :**
    Créez un fichier `.env` sur le serveur avec vos secrets de production.
    ```bash
    nano .env
    ```
    ```env
    POSTGRES_USER=admin_prod
    POSTGRES_PASSWORD=un_mot_de_passe_tres_complique
    POSTGRES_DB=quantum_prod
    NEXTAUTH_SECRET=générez_une_chaine_aléatoire_ici
    NEXTAUTH_URL=https://quantumh2o.com
    ```

3.  **Lancer les conteneurs :**
    ```bash
    docker-compose -f docker-compose.prod.yml up -d --build
    ```
    Docker va construire l'image, télécharger PostgreSQL et tout lancer.

4.  **Appliquer les migrations DB :**
    La base de données est vide. Il faut créer les tables. Exécutez cette commande *à l'intérieur* du conteneur :
    ```bash
    docker exec -it quantum_app_prod npx prisma migrate deploy
    ```

### 12.5 Configuration du Reverse Proxy (Nginx)

Puisque votre serveur a déjà Nginx, vous devez créer une configuration pour rediriger le trafic du domaine `quantumh2o.com` vers le port 3000 de votre conteneur Docker.

Créez `/etc/nginx/sites-available/quantumh2o` :

```nginx
server {
    server_name quantumh2o.com www.quantumh2o.com;

    location / {
        proxy_pass http://localhost:3000; # Redirection vers Docker
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # (Optionnel) Certbot gérera le SSL ici plus tard
}
```

Activez le site et relancez Nginx :
```bash
ln -s /etc/nginx/sites-available/quantumh2o /etc/nginx/sites-enabled/
nginx -t
systemctl restart nginx
```

### Conclusion du Livre

Félicitations ! Vous venez de construire et déployer **QuantumH2O**.

Vous êtes parti d'une idée métier (le traitement de surface), vous l'avez modélisée avec **Prisma**, vous avez créé une interface interactive avec **React/Next.js**, et vous avez livré une solution robuste avec **Docker**.

Vous avez maintenant entre les mains non seulement un logiciel fonctionnel, mais une architecture "SaaS" capable d'évoluer, d'accueillir des milliers de projets et de transformer l'industrie du traitement de l'eau.

La suite ? Ajouter la gestion des coûts (€), la génération de rapports PDF, et connecter des sondes IoT réelles pour comparer la théorie (votre calcul) à la pratique (la réalité).

Bonne route, Ingénieur-Développeur.