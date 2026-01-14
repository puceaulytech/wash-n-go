## Installation et Lancement

### Prérequis
- **Docker** & **Docker Compose**
- **Python 3.x**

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