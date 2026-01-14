# Installation et Lancement du projet

> Groupe 6 : Baptiste BILLEBAUT + Logan LUCAS + Élian DELMAS\
> **Wash'n'Go**

### Prérequis
- **Docker** & **Docker Compose**
- **Python 3.x**

## I. Partie Edge et Things

### 1. Couche Edge (Services)

La couche Edge orchestre l'intelligence locale, notamment le broker MQTT, l'agrégation des données et la gestion des réservations.

**Étapes :**

1. Accéder au répertoire `edge` :
   ```bash
   cd edge
   ```

2. Construire et démarrer les services :
   ```bash
   docker-compose up -d --build
   ```

Cela lancera :
- **Mosquitto** (broker MQTT)
- **Booking Subscriber** (gestion des réservations de laverie)
- **Aggregator** (agrégation des données capteurs)
- **FIWARE Bridge** (connexion au cloud)
- **Service NFC** (gestion des interactions NFC)

### 2. Couche Things (Capteurs)

#### Capteurs virtuels (Simulation)

Pour lancer des machines à laver et des sèche-linge simulés :

1. Accéder au répertoire du générateur :
   ```bash
   cd things/FakeDataGenerator
   ```

2. Démarrer les capteurs virtuels :
   ```bash
   docker-compose up -d --build
   ```

*Remarque : assurez-vous que la couche Edge est déjà en cours d'exécution, car ce service se connecte au réseau `edge_default`.*

### 3. Vérification et Logs

Pour vérifier que les données sont bien transmises et traitées entre les différents conteneurs, vous pouvez utiliser les commandes `docker logs` suivantes :

#### a. Couche Edge

- **Broker MQTT (Mosquitto)** : Vérifier les connexions et messages
  ```bash
  docker logs -f mosquitto
  ```

- **Booking Subscriber** : Vérifier la réception des réservations
  ```bash
  docker logs -f wash-n-go-booking-subscriber-laundry-a
  ```

- **Aggregator** : Vérifier l'agrégation des données capteurs
  ```bash
  docker logs -f wash-n-go-aggregator-laundry-a
  ```

- **FIWARE Bridge** : Vérifier l'envoi vers le cloud
  ```bash
  docker logs -f wash-n-go-fiware-bridge-laundry-a
  ```

- **Service NFC** : Vérifier les logs du lecteur simulé
  ```bash
  docker logs -f nfc-service
  ```

#### b. Couche Things (Exemples)

- **Capteur Machine A** :
  ```bash
  docker logs -f wash-n-go-machine-a
  ```

## II. Partie interface Gérant

1. Aller dans le sous-dossier "/interfaces/manager" : `cd /interfaces/manager`

2. Lancer la commande `docker compose up -d` : l'interface Grafana est alors disponible à l'adresse http://localhost:3001
    - Session Administrateur : identifiant = 'admin' / mot de passe = 'admin'
    - Session du Gérant : identifiant = 'test' / mot de passe = 'test'

3. Dans l'interface Grafana, 2 dashboards sont disponibles dans l'onglet "Tableaux de bord", dont le but est de représenter la répartition des réservations d'une laverie pour la semaine à venir :
    - le premier, intitulé "Launderette1", correspond à une laverie de taille moyenne, équipée de 10 machines (lave-linge ou sèche-linge)
    - le second, intitulé "Launderette2", correspond à une autre laverie bien plus petite, équipée de seulements 4 machines (lave-linge ou sèche-linge)

4. Pour ajouter des réservations sur la semaine à venir, que vous pourrez ensuite visualiser dans l'interface Grafana, il suffit de les créer dans la base de données MySQL :
    - accéder au conteneur de la base de données avec `docker exec -it mysql mysql -u root -p` puis rentrer le mot de passe `root`
    - utiliser la base de données reliée à Grafana : `USE database;`
    - enregistrer de nouvelles réservations dans les tables "launderette1" et "launderrette2", qui contiennenent chacunes les réservations d'une laverie :
      * exemple de commandes pour la laverie "launderette1" **(à l'aide de l'outil "Rechercher et Remplacer", remplacer toutes les occurrences de 'DATE_DU_JOUR' par la date du jour au format 'YYYY-MM-JJ')** :
      ```bash
      INSERT INTO launderette1 (id_user, id_machine, start, end) VALUES 
      (101, 1, 'DATE_DU_JOUR 08:00:00', 'DATE_DU_JOUR 09:00:00'),
      (102, 2, 'DATE_DU_JOUR 08:15:00', 'DATE_DU_JOUR 09:15:00'),
      (105, 5, 'DATE_DU_JOUR 08:20:00', 'DATE_DU_JOUR 09:50:00'),
      (123, 3, 'DATE_DU_JOUR 08:30:00', 'DATE_DU_JOUR 09:00:00'),
      (44,  4, 'DATE_DU_JOUR 08:30:00', 'DATE_DU_JOUR 10:00:00'),
      (12,  1, 'DATE_DU_JOUR 08:40:00', 'DATE_DU_JOUR 09:40:00'),
      (89,  6, 'DATE_DU_JOUR 08:45:00', 'DATE_DU_JOUR 09:15:00'),
      (33,  7, 'DATE_DU_JOUR 08:50:00', 'DATE_DU_JOUR 09:50:00'),
      (10,  8, 'DATE_DU_JOUR 08:55:00', 'DATE_DU_JOUR 09:25:00'),
      (55,  2, 'DATE_DU_JOUR 13:00:00', 'DATE_DU_JOUR 14:30:00'),
      (56,  3, 'DATE_DU_JOUR 13:15:00', 'DATE_DU_JOUR 13:45:00'),
      (57,  9, 'DATE_DU_JOUR 13:20:00', 'DATE_DU_JOUR 14:20:00'),
      (58,  1, 'DATE_DU_JOUR 13:30:00', 'DATE_DU_JOUR 15:00:00'),
      (59,  5, 'DATE_DU_JOUR 13:45:00', 'DATE_DU_JOUR 14:15:00'),
      (60,  4, 'DATE_DU_JOUR 18:00:00', 'DATE_DU_JOUR 19:00:00'),
      (61,  6, 'DATE_DU_JOUR 18:15:00', 'DATE_DU_JOUR 19:45:00'),
      (62,  7, 'DATE_DU_JOUR 18:30:00', 'DATE_DU_JOUR 19:00:00');
      ```
      ```bash
      INSERT INTO launderette1 (id_user, id_machine, start, end) VALUES 
      (201, 10, 'DATE_DU_LENDEMAIN 09:00:00', 'DATE_DU_LENDEMAIN 10:30:00'),
      (202, 11, 'DATE_DU_LENDEMAIN 09:30:00', 'DATE_DU_LENDEMAIN 10:00:00'),
      (203, 12, 'DATE_DU_LENDEMAIN 09:45:00', 'DATE_DU_LENDEMAIN 11:15:00'),
      -- Pic de chevauchement vers 15h00
      (204, 1,  'DATE_DU_LENDEMAIN 14:00:00', 'DATE_DU_LENDEMAIN 15:30:00'),
      (205, 2,  'DATE_DU_LENDEMAIN 14:10:00', 'DATE_DU_LENDEMAIN 15:10:00'),
      (206, 3,  'DATE_DU_LENDEMAIN 14:20:00', 'DATE_DU_LENDEMAIN 15:50:00'),
      (207, 4,  'DATE_DU_LENDEMAIN 14:30:00', 'DATE_DU_LENDEMAIN 15:00:00'),
      (208, 5,  'DATE_DU_LENDEMAIN 14:40:00', 'DATE_DU_LENDEMAIN 15:40:00'),
      (209, 6,  'DATE_DU_LENDEMAIN 14:50:00', 'DATE_DU_LENDEMAIN 16:20:00'),
      (210, 7,  'DATE_DU_LENDEMAIN 14:55:00', 'DATE_DU_LENDEMAIN 15:25:00'),
      (211, 8,  'DATE_DU_LENDEMAIN 15:00:00', 'DATE_DU_LENDEMAIN 16:00:00'),
      (212, 9,  'DATE_DU_LENDEMAIN 18:00:00', 'DATE_DU_LENDEMAIN 19:30:00');
      ```


CREATE TABLE launderette1 (id INT AUTO_INCREMENT PRIMARY KEY, id_user INT NOT NULL, id_machine INT NOT NULL, start DATETIME NOT NULL, end DATETIME NOT NULL);

INSERT INTO launderette1 (id_user, id_machine, start, end) VALUES (1, 1, '2025-12-01 12:00:00', '2025-12-01 12:30:00');

## III.