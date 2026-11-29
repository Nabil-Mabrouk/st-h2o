# Chapitre 3 — Configuration d'une étude

## 3.1 Créer et organiser l'étude

L'utilisateur autorisé doit pouvoir créer une étude et lui attribuer un nom.
Il doit pouvoir y ajouter et organiser des lignes de traitement. Les
informations sauvegardées doivent être retrouvées lors d'une consultation
ultérieure ; une modification non enregistrée ne doit pas être présentée comme
persistée.

Les fonctions d'import, d'export et de duplication d'étude ne sont pas
spécifiées dans cette version.

## 3.2 Configurer une ligne physique

Pour chaque ligne, l'utilisateur doit pouvoir :

- ajouter, renommer et retirer un bac ;
- modifier l'ordre physique des bacs ;
- renseigner le volume et les autres données connues du bac ;
- identifier les bains actifs et les postes de rinçage nécessaires à l'étude ;
- configurer les entrées, sorties et raccordements aux réseaux concernés.

Un déplacement de bac réordonne les positions physiques. Il ne doit pas
réécrire implicitement la séquence des gammes : les références d'étapes restent
attachées aux bacs, et tout problème créé par une modification est signalé.
La règle de suppression d'un bac encore utilisé doit être explicite : empêcher
la suppression ou demander la résolution des références avant confirmation.

## 3.3 Configurer une gamme

L'utilisateur doit pouvoir créer, modifier et supprimer une gamme et :

- saisir son nom et sa cadence de production ;
- choisir les bacs de la ligne dans l'ordre de passage ;
- ajouter, retirer et réordonner les étapes ;
- renseigner les paramètres d'étape disponibles, tels que le temps de séjour ;
- saisir l'entraînement avec son unité et sa base.

La modification d'une gamme ne doit pas modifier l'ordre physique de la ligne.
Les étapes doivent référencer des bacs appartenant à la ligne concernée.

## 3.4 Configurer les flux et les réseaux

L'utilisateur doit pouvoir représenter les appoints d'eau, les transferts de
cascade, les pompages de récupération et les rejets/vidanges nécessaires au
bilan. Un transfert doit avoir un débit explicite ou une méthode de calcul
paramétrée. Le système doit détecter les connexions incomplètes ou
contradictoires avant d'annoncer un résultat exploitable.

Une configuration en cascade à contre-courant doit pouvoir représenter une eau
qui entre dans le rinçage le plus propre puis déborde vers un rinçage plus
chargé. Les transferts de liquide par les pièces suivent, eux, l'ordre de la
gamme : ils sont distincts des surverses.

## 3.5 Configurer la compensation d'évaporation

Pour un bain sujet à évaporation, la configuration doit distinguer :

- le débit évaporé, mesuré ou calculé selon un modèle validé ;
- la source de compensation (eau propre, rinçage ou autre source autorisée) ;
- le débit pompé de cette source ;
- les impacts associés sur les débits et la matière récupérée.

La température et les dimensions d'un bac ne suffisent pas à déterminer un
débit d'évaporation. En l'absence de valeur ou de modèle approuvé, la donnée
est inconnue et le calcul doit avertir l'utilisateur.

> **Réalisation** : le modèle retenu à titre provisoire (D-10) calcule le
> débit à partir des dimensions, des températures du bain et de l'atelier, de
> l'humidité et de la ventilation. Il peut être calé sur des mesures, et un
> débit mesuré peut toujours le remplacer
> ([§9.8](../09-moteur-de-calcul.md#98-modèle-dévaporation-d-10)).

## 3.6 Modification et cohérence

Toute modification d'une donnée utilisée par un calcul doit invalider ou
marquer obsolètes les résultats précédents. Un résultat doit être présenté
comme courant uniquement si les entrées utilisées correspondent à la
configuration sauvegardée ou au scénario explicitement affiché.
