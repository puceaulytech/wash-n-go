# Développement de Systèmes Cyber-Physiques

> Groupe 6 : Baptiste BILLEBAUT + Logan LUCAS + Élian DELMAS\
> **Wash'n'Go**

Les laveries collectives, notamment au sein des résidences universitaires, représentent souvent une source d'inefficacité et de frustration pour leurs usagers. Le problème identifié est double : d'une part, les étudiants subissent une expérience utilisateur médiocre, caractérisée par des déplacements inutiles pour vérifier la disponibilité des machines, des temps d'attente incertains et des conflits d'usage. D'autre part, les gérants de ces laveries manquent d'outils pour optimiser le rendement de leur parc de machines, anticiper les pannes et gérer les flux d'utilisateurs de manière fluide.
Dans ce contexte, notre projet Wash’n’Go propose la conception d'un système visant à moderniser et optimiser cette expérience. La solution prend la forme d'une plateforme centralisée, accessible via une application mobile, qui orchestre l'interaction entre les utilisateurs et les machines physiques (lave-linges et sèche-linges). Ce système permet non seulement de consulter l'état du parc en temps réel, mais aussi de réserver des créneaux, d'être notifié du déroulement des cycles et d'assurer une transition fluide entre les utilisateurs.

Vous trouverez les instructions d'installation [ici](./instructions.md).

## Scénario d'utilisation développé

```
L’utilisateur regarde le planning, il réserve un créneau disponible pour 18h avec un programme de 1h10, coûtant 4,5€.

Il se présente devant la laverie à 17h55, il s’identifie à la borne à l’aide de son smartphone, il paie le montant indiqué sur l’écran de la borne.

La borne lui indique la machine qui lui est réservée, la machine se déverrouille.

L’utilisateur rempli la machine, et la ferme, la machine lance le programme.

L’utilisateur quitte la laverie.

L’utilisateur est notifié 5 min avant la fin que son programme va se terminer

L’utilisateur se rend à la laverie, il s’identifie à la borne, sa machine se déverrouille à la fin du programme, il vide sa machine.

La note de l’utilisateur à était impacter par sa ponctualité.
```

## Fonctionnalités développées

### Frontend

Interface de l'utilisateur:
 - sélection d'une laverie parmi le parc disponible
 - consultation du planning d'utilisation de la laverie
 - écran de réservation (choix du jour et du créneau horaire puis du programme)

Interface du gérant:
 - dashboard pour connaître l'état de chaque machine de chaque laverie du parc
 - dashboard pour connaître le planning de réservation de chaque laverie du parc (avec calcul du taux d'occupation)

### Backend Cloud

Service _Réservations_ => enregistrement de l'ensemble des réservations { identifiant de l'utilisateur ayant réservé + date et heure de la réservation + machine à laver attribuée + programme sélectionné } réalisées par les utilisateurs

Service _Planning_ => affichage de l'ensemble des réservations sous la forme d'un planning pour mettre en évidence les disponibilités

Service _Authentification_ => gère les identifiants et mots de passes de l'ensemble des utilisateurs de l'application

Service _Notation_ => stocke et actualise les notes internes de chaque utilisateur de l'application

Service _Hyperviseur_ => orchestre la fusion et l’interprétation des données en exploitant un module d’intelligence artificielle (ML)

## Capteurs mis en place

Capteurs utilisés:
 - température de l'eau dans la machine
 - IMU pour la vitesse de rotation du tambour de la machine
 - interrupteur de la porte de la machine (Ouvert/fermé | Verrouillée/Déverrouillée)
 - NFC pour l'identification des clients dans la laverie

Capteur mocké:
- information du programme lancé sur une machine
