# Projet IoT Domotique - ESP32

Salut ! Voila le repo de mon projet IoT pour la maison. En gros c'est un petit systeme de surveillance et de suivi temperature/humidite controle depuis un dashboard web en temps reel.

Lien du site en ligne : https://brilliant-creponne-1b2f1f.netlify.app/

## Comment c'est fait
Tout tourne sans serveur local, direct via internet :
- **Broker MQTT** : `broker.emqx.io` (pour faire passer les messages entre l'ESP32 et la page web)
- **Base de donnees** : Firebase Realtime Database (pour garder l'historique des alertes quand la page est ouverte)
- **Interface web** : hebergee sur Netlify (j'ai mis un theme JoJo's Bizarre Adventure parce que c'etait plus sympa a regarder qu'un dashboard gris classique)

A noter que sur la maquette physique les 2 modules logiques demandés (ESP1 capteurs et ESP2 actionneurs) tournent sur la meme carte ESP32 mais utilisent des topics MQTT bien separes (`romain_iot/esp1/...` et `romain_iot/esp2/...`).

## Cablage rapide (ESP32)
- DHT11 (temp/hum) -> GPIO 17
- PIR (mouvement) -> GPIO 14
- Bouton MQTT -> GPIO 16
- Bouton PIR -> GPIO 27
- Bouton stop alarme -> GPIO 26
- Buzzer passif -> GPIO 25
- LED RGB -> GPIO 18 (R), 13 (G), 19 (B)
- WS2812 -> GPIO 23
- Ecran LCD I2C -> SDA 32 / SCL 33

## Lancer le projet
1. Remplacer `WIFI_SSID` et `WIFI_PASS` dans `main.py` par vos identifiants wifi.
2. Envoyer `main.py` sur l'ESP32 (via mpremote ou Thonny) et reset la carte.
3. Ouvrir le lien Netlify (ou `index.html`).

## Auto-evaluation

| Critere | Points | Mon avis / etat |
| :--- | :---: | :--- |
| ESP1 (DHT11, PIR, btn MQTT, btn PIR) | 3/3 | Tout marche, j'ai mis un filtre anti parasite sur le PIR pour eviter les faux positifs |
| ESP2 (Buzzer, LED RGB, btn stop, ecran) | 3/3 | Fonctionnel, l'ecran affiche bien si la surveillance et le buzzer sont ON ou OFF |
| Changer la tonalite du buzzer | 1/1 | Curseur en direct pour frequence, volume et tempo + 3 sons de base |
| Graphique temps reel temp/hum | 1/1 | Courbe Chart.js mise a jour en direct |
| Histogramme detections jour/nuit | 1/1 | Barres 9h-18h et 18h-9h depuis l'ouverture de la page |
| Persistance Firebase (sans serveur) | OK | Les alertes s'enregistrent direct sur Firebase tant que l'onglet est ouvert |
| Temperature moyenne | 1/1 | Calculee depuis l'ouverture de la page |
| Personnalisation / drag & drop | 1/1 | On peut cacher des modules et les deplacer avec la poignee `⋮⋮` |
| Disponibilite des composants | 3/3 | Si un composant repond plus il passe hors-ligne et les commandes se grisent |
| Scenario surveillance & alarme | 3/3 | Si active et mouvement detecte -> buzzer + LED qui clignote, coupable au bouton ou sur le site |
| Communication MQTT | 1/1 | Passe par EMQX avec purge des anciens ordres au demarrage |
| Broker, BDD et UI en ligne | 2/2 | EMQX, Firebase et Netlify sont tous en ligne |

**Total estime : 20 / 20** (a noter que j'ai regroupe ESP1 et ESP2 sur une seule carte physique faute de materiel, mais le code et les topics sont separes comme si y'en avait deux).

Dans l'ensemble j'ai un peu galere au debut avec les faux declenchements du capteur PIR et les anciens messages MQTT qui faisaient sonner le buzzer tout seul au demarrage, mais une fois purge et filtre ca tourne super bien.