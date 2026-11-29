# Chapitre 2 — Concepts métier et données

Ce chapitre décrit les notions métier sans imposer leur représentation
technique en base de données.

## 2.1 Étude et périmètre de propriété

Une étude regroupe les informations nécessaires à une analyse. Les anciens
documents décrivent des projets appartenant à des utilisateurs. L'accès aux
données doit rester dans le cadre d'authentification et d'autorisation déjà
fourni par le projet ; la spécification ne crée ni nouveau système de comptes,
ni nouveau rôle.

Une étude peut contenir plusieurs lignes, réseaux et scénarios. La nécessité
de versions nommées ou d'un historique complet reste à confirmer.

## 2.2 Ligne et bac

Une **ligne** est l'installation physique étudiée. Elle contient des bacs
ordonnés selon leur position physique.

Un **bac** représente une cuve et peut porter notamment :

- un nom et une position dans la ligne ;
- un volume nominal en litres ;
- une température en degrés Celsius ;
- des dimensions utiles, si elles sont connues ;
- un rôle de procédé (bain actif, rinçage ou autre rôle défini par le métier) ;
- une composition de bain, le cas échéant ;
- ses conditions hydrauliques : appoint, sorties, transferts et destination
  d'effluents.

Les valeurs numériques doivent être positives ou nulles lorsque leur sens
physique l'exige. Une donnée absente doit rester distincte d'une donnée égale à
zéro. Les dimensions et la température ne doivent pas être considérées comme
une mesure d'évaporation sans modèle et hypothèses approuvés.

## 2.3 Gamme et étape

Une **gamme** décrit le parcours logique d'une production, indépendamment de
l'ordre physique des bacs. Elle comprend :

- un nom ;
- une cadence exprimée en surface traitée par unité de temps ;
- éventuellement une cadence en nombre de pièces, si ce paramètre est utile ;
- un entraînement de liquide, avec une base et une unité à préciser ;
- une séquence ordonnée d'étapes.

Chaque **étape** référence un bac de la ligne et peut préciser le temps de
séjour. Une même ligne peut avoir plusieurs gammes et un même bac peut être
utilisé par plusieurs étapes ou gammes. La répétition d'un bac dans une gamme
ne doit pas être interdite sans règle métier explicite.

## 2.4 Réseaux et flux

Un **réseau d'effluents** représente une destination ou une filière de collecte
à laquelle peuvent être associés des flux. Les sources historiques citent
notamment les effluents physico-chimiques, le rejet zéro, l'évapo-concentrateur
et le recyclage interne. Ces catégories ne sont pas nécessairement exclusives
et leur nomenclature devra être validée.

Chaque transfert doit identifier, au minimum :

- sa source et sa destination ;
- son type (surverse, entraînement par pièces, appoint, pompage, vidange ou
  autre type à valider) ;
- son débit ou les données permettant de le calculer ;
- son caractère continu, périodique ou dépendant d'un scénario ;
- la destination de collecte lorsqu'il quitte le procédé.

Une liaison de réseau ne doit pas être confondue avec un transfert entre
bacs : les deux peuvent contribuer au bilan d'un même bac.

## 2.5 Concepts chimiques

- Un **ion** possède un symbole, un nom, une charge électrique signée et une
  masse molaire.
- Un **produit commercial** décrit un produit fourni, avec ses métadonnées et
  les données de composition réellement disponibles (par exemple densité,
  pureté et référence de sécurité).
- Une **dissociation** relie un produit à un ou plusieurs ions par une
  stœchiométrie validée.
- Un **bain** est une composition de produits dans un bac. Chaque composant
  précise sa quantité et sa base de concentration.
- Une **espèce suivie** désigne le polluant ou ion pour lequel le calcul
  produit une concentration et un flux massique.

Les bases « pourcentage massique », « pourcentage volumique », `g/L` et `g/kg`
ne sont pas interchangeables. La base doit être conservée avec la valeur.

## 2.6 Distinctions à préserver

1. Position physique d'un bac ≠ ordre d'une gamme.
2. Volume nominal d'une cuve ≠ débit d'un flux.
3. Débit d'effluent ≠ charge massique de polluant.
4. Produit commercial ≠ ion dissocié ≠ concentration du bain.
5. Donnée manquante ≠ zéro.
6. Objectif de rejet zéro ≠ preuve que le procédé ne rejette aucun liquide.
