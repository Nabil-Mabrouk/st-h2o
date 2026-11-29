# Chapitre 4 — Bibliothèque chimique et bains

## 4.1 Bibliothèque d'ions

Une entrée d'ion doit permettre d'identifier son symbole, son nom, sa charge
signée et sa masse molaire. Les valeurs sont exprimées avec des unités
explicites et doivent être validées avant d'être utilisées dans un calcul.

Le symbole d'un ion identifie une espèce unique dans une bibliothèque donnée.
Les règles de fusion, de provenance et de validation des données de la
bibliothèque restent à définir.

## 4.2 Produits commerciaux

Une fiche produit peut contenir son nom, son fournisseur, sa densité, sa
pureté, sa composition ionique et les références documentaires associées,
notamment la fiche de données de sécurité. Les champs sont renseignés
uniquement quand la source et l'unité sont connues.

La densité, la pureté et la teneur commerciale ont des définitions distinctes.
Le système ne doit pas supposer que la pureté est égale à 100 % ni appliquer
une conversion de concentration sans connaître la base correspondante.

## 4.3 Dissociation et composition ionique

Une dissociation indique les ions contribuant à un produit et leur
stœchiométrie. Le calcul de contribution doit tenir compte de la quantité de
produit, de sa pureté, de sa densité si une conversion volumique est requise,
de la stœchiométrie et de la masse molaire.

La formule numérique exacte dépend des unités et de la représentation
chimique saisies. Elle doit être documentée et validée avant mise en œuvre ;
les expressions présentes dans les archives ne sont pas réputées validées.
Des produits différents qui apportent une même espèce suivie doivent voir
leurs contributions agrégées.

## 4.4 Composition des bains

Un bac actif peut contenir plusieurs produits. Chaque composant du bain doit
indiquer :

- le produit concerné ;
- la quantité ou concentration ;
- la base de cette valeur (par exemple `g/L`, `g/kg`, fraction massique ou
  fraction volumique) ;
- le cas échéant, les conditions ou la date de référence.

Le système doit calculer la concentration des espèces suivies dans le bain
uniquement lorsque la composition et les données de conversion sont
suffisantes. Les bains de rinçage peuvent recevoir des espèces par transfert
sans composition initiale déclarée.

## 4.5 Charge électrique et équivalents

La charge ionique est une propriété utile à des analyses telles que le
dimensionnement de résines. Si l'analyse en équivalents est activée, le
résultat doit distinguer la concentration massique de l'espèce de sa
contribution en équivalents, en tenant compte de la charge ionique.

La capacité des résines, leurs règles de sélection et leur dimensionnement ne
sont pas définis par les sources disponibles et ne constituent pas une
fonction garantie par ce chapitre.

## 4.6 Qualité et provenance des données

Pour chaque donnée chimique, l'utilisateur doit pouvoir distinguer une valeur
connue d'une valeur absente. La provenance (fiche technique, mesure,
hypothèse) devrait être conservée afin de pouvoir qualifier la fiabilité des
résultats. Les règles de versionnement de la bibliothèque et l'impact d'une
mise à jour sur les études existantes restent à définir.
