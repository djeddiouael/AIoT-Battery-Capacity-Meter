# WP6 — Limites et hypothèses

## Données

- **Dataset 100 % simulé** (modèle physique documenté, seed fixe). Aucune
  décharge réelle n'a été utilisée : le banc n'a produit que des tests
  Wokwi à potentiomètres, non représentatifs. Les métriques (MAE ~7,7) sont
  **indicatives** et doivent être re-mesurées sur données réelles.
- Le label SoH = capacité mesurée par coupure à 3,00 V / 4800 mAh inclut
  l'effet rate-capacity : la même cellule donne des SoH différents selon le
  courant — bruit de label physique conservé (volontairement réaliste).
- Distribution SoH uniforme 45–100 % : pas nécessairement représentative
  d'un parc réel (probablement plus de cellules saines).

## Modèles

- MAE ~7,7 pts de SoH : limite d'information des 5 features sur 180 s.
  Toutes les classes de modèles testées plafonnent au même niveau → le
  goulot est la fenêtre d'observation, pas l'algorithme. Améliorer
  demanderait plus de cycles/d'historique (WP7+).
- Pas de CNN : les features sont des agrégats scalaires, pas une série —
  un 1D-CNN n'apporterait rien (justifié dans MODEL_DEVELOPMENT.md).

## Edge / TinyML

- Le code C int8 est **généré et vérifié numériquement** (miroir exact des
  ops, écart max 0,37 pt) mais **non compilé** : pas de toolchain
  Arduino/ESP32 ni de Wokwi dans cet environnement. L'intégration dans
  `sketch.ino` est documentée, pas testée à la compilation.
- Latence/énergie ESP32 : **estimations [E]**, pas des mesures — à
  confirmer par `micros()` et compteur sur carte réelle.
- `test_data.h` prêt pour le rejeu F.6 dès que le sketch est flashé.

## Infrastructure

- Docker Desktop éteint pendant les tests → Mosquitto+ACL+TLS non
  rejoués ; un broker `amqtt` anonyme a servi de substitut **pour le test
  E2E fonctionnel uniquement**. L'authentification/ACL reste prouvée par
  la configuration et le CR Jalon 3 (tests Mosquitto précédents).
- `passwd` Mosquitto et certificats TLS : générés par `setup_security.*`
  au runtime, non commités (conforme règle secrets).
- Node-RED `flows.json` : flux fourni mais non re-importé/testé ici.

## Scénarios

- Latence bout-en-bout S1/S2 : estimée [E] (pas de mesures WAN/LAN
  répétées) — à instrumenter en WP7 avec timestamps MQTT.
- Le scénario S3 est vérifié côté pipeline (edge/soh archivé) mais
  l'inférence int8 n'a pas tourné sur un vrai ESP32.

## Gabarit « Limites de la simulation » (Annexe F.8)

- **Hypothèses** : capteurs et décharges simulés (modèle physique
  documenté) ; réseau MQTT réel via amqtt ; Fog/Cloud réels (Python).
- **Étiquetage** : MAE/modèles/tailles [M PC] ; latence ESP32, énergie,
  flash [E] ; E2E MQTT+REST [M] ; latences réseau [E].
- **Écarts attendus sur le réel** : bruit capteurs réel > gaussien,
  R0/τ différents, latence inférence ESP32 > miroir PC, dérive thermique.
- **Menaces** : dataset synthétique, 1 seed, broker anonyme pour les tests
  (Mosquitto+ACL à refaire pour la démo).
- **Passage au réel** : flasher `sketch.ino` + `soh_inference.h` sur
  ESP32/Wokwi, rejouer `test_data.h`, mesurer `micros()`, refaire le test
  E2E avec Mosquitto sécurisé.
