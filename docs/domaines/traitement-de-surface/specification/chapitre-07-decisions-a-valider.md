# Chapitre 7 — Décisions métier à valider

Les archives expriment des intentions utiles, mais ne règlent pas plusieurs
choix qui changent les résultats. Ces questions doivent être tranchées avec un
spécialiste procédé avant de déclarer les calculs de production conformes.

## 7.1 Unités et périodes

- La cadence de production est-elle exprimée en `m²/h`, `m²/jour`, ou les
  deux ? Quelle durée de production journalière utiliser pour convertir ?
- L'entraînement est-il en `L/m²`, `L/pièce`, `L/charge` ou varie-t-il par
  gamme, étape ou bac ?
- Les débits de vidange périodique doivent-ils être convertis en débit moyen,
  ou présentés séparément des flux continus ?
- Quelle convention d'unités et de précision doit s'appliquer aux
  concentrations, charges et équivalents ?

## 7.2 Modèle hydraulique

- L'ordre et la convention de sens exacts des cascades sont-ils définis par
  l'utilisateur ou dérivés des positions des bacs ?
- Comment calculer le débit de surverse lorsque les entrées/sorties ne
  s'équilibrent pas : erreur, niveau variable, ou ajustement d'un flux
  contrôlé ?
- Les pertes autres que l'évaporation (égouttage, rétention, fuite) sont-elles
  dans le périmètre ?
- L'évaporation est-elle une mesure saisie, une valeur de référence ou le
  résultat d'un modèle ? Quelles données et quel domaine de validité sont
  requis ?
- Une compensation par rinçage peut-elle être partielle, ou limitée à un
  débit maximal et à des conditions de compatibilité chimique ?

## 7.3 Modèle chimique

- Comment les concentrations commerciales et les teneurs de bain sont-elles
  saisies et converties ? Comment interpréter chaque unité et chaque
  pourcentage ?
- La stœchiométrie décrit-elle des molécules, des unités de formule ou des
  ions produits ? Comment traiter dissociations partielles, hydrates,
  réactions secondaires et spéciation ?
- Les ions sont-ils les seules espèces suivies, ou faut-il aussi gérer des
  indicateurs agrégés (par exemple DCO) qui ne sont pas des ions ?
- Comment une mise à jour de la bibliothèque affecte-t-elle la composition
  historique d'une étude ?
- Les concentrations et charges doivent-elles être corrigées pour
  température, densité ou activité chimique ?

## 7.4 Résolution et qualité du résultat

- Le calcul de référence est-il un état stationnaire uniquement ?
- Quelle méthode, tolérance, condition de convergence et précision sont
  acceptables pour les boucles ?
- Que doit faire le système pour un système singulier, un débit nul ou un
  résultat physiquement négatif ?
- Quel seuil d'écart de bilan est tolérable et comment est-il communiqué ?
- Quels scénarios industriels mesurés serviront de jeux d'essai validés ?

## 7.5 Utilisation et portée produit

- Un projet peut-il contenir plusieurs scénarios indépendants et des
  comparaisons nommées ?
- Quelles fonctions d'export et quels formats sont nécessaires ?
- Les familles de lignes mentionnées dans l'archive (trempé, tunnel,
  continu) appartiennent-elles à une version ultérieure ?
- Quels indicateurs constituent un résultat suffisant pour un premier
  livrable : bilan d'eau, charge par ion, qualité du dernier rinçage, ou
  tous ces éléments ?
- Quelles autorisations existantes déterminent qui peut consulter ou modifier
  une étude ?

> **Réponses provisoires** : pour avancer, la V1 adopte une réponse
> provisoire à plusieurs de ces questions (D-01 à D-10 du
> [journal des décisions](../decisions.md)). Elles ne valent pas
> validation. Elles seront confirmées ou remplacées pendant la phase 5 du
> [plan de réalisation](../../../plan-de-realisation.md).

## 7.6 Écarts connus dans les archives

- Les chapitres historiques décrivent une stack Next.js/Prisma qui n'est plus
  celle du dépôt. Leurs commandes, modèles techniques et instructions de
  déploiement sont hors spécification.
- La numérotation des fichiers est décalée : `chapitre_11.md` est intitulé
  « Chapitre 10 », et `chapitre_12.md` commence par un texte de raisonnement
  collé par erreur.
- Les exemples de dilution et d'évaporation ont été recalculés :
  - `tuto-01-rincage-simple.md` : le résultat de 0,495 g/L est juste, mais le
    tutoriel confond la soude et l'ion OH⁻ (non conservatif) ;
  - `tutorial-1.md` : C_R1 = 2,984 g/L, C_R2 = 0,2082 g/L et 567 g/h vers la
    station sont justes. En revanche, l'affirmation « sans récupération
    5,45 g/L, −45 % » est **fausse** : la récupération ne change pas C_R1
    (cas T3, §11.2) ;
  - `evaporation-compensation-zld.md` : le passage de 5,45 à 4,28 g/L est
    **faux**, car il viole la conservation des volumes.
- La formule de conversion produit → ions de l'archive (chapitre 9) omet la
  division par la masse molaire du produit (§9.1).
- `chemical_database.json` traite H⁺ et OH⁻ comme des espèces conservatives,
  décompose l'acide borique en 3 H⁺ + BO₃³⁻, donne la pureté en % sans base,
  et ne contient aucune masse molaire de produit (§8.7).
- Le retour pompé d'un rinçage vers un bain n'est pas modélisé dans les
  calculs de l'archive.
- Les défauts trouvés dans le code de QuantumH2O, de Quantum Core et de
  quantum-st sont listés au §9.12.
- Les termes « rejet zéro » et « récupération » sont des objectifs ou
  stratégies ; ils ne constituent pas un résultat garanti par le logiciel.

## 7.7 Gouvernance de validation

Avant d'implémenter un point bloquant, consigner la décision, son unité, les
hypothèses, un exemple chiffré vérifié à la main et le validateur métier. Le
chapitre concerné doit ensuite être mis à jour avec la règle approuvée et un
scénario de test de référence.
