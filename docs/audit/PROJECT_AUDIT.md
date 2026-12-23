# PROJECT AUDIT — AIoT Battery Capacity Meter (Équipe 09)

Date : 22/12/2026 — Périmètre : WP1 → WP6 (arrêt avant WP7/WP8).

## 1. Vue d'ensemble

Projet Master 2 I2A (UMBB, module Systèmes Embarqués et IoT) : banc de mesure de
capacité de batteries Li-ion devenu système AIoT Edge/Fog/Cloud avec estimation du
SoH (State of Health) par IA. Livrables existants :

| Lot | Contenu | État |
|---|---|---|
| WP1 | Fiche projet + état de l'art (10 réf. IEEE) + Gantt initial | Terminé (PDF `docs/wp1/`) |
| WP2 | Architecture Edge/Fog/Cloud, firmware ESP32 FreeRTOS, simulation Wokwi | Terminé (PDFs `docs/wp2/`, firmware `firmware/esp32/`) |
| WP3 | Acquisition 3 capteurs, prétraitement, simulation prouvée | Terminé (preuves `docs/wp3/`) |
| WP4 | MQTT sécurisé : Mosquitto (passwd+ACL+TLS), `edge_mqtt_esp32.h`, simulateur E2E | Implémenté et testé (`docs/wp4/`) |
| WP5 | SQLite Fog (WAL + tampon hors-ligne), API FastAPI Cloud, Node-RED | Implémenté et testé (`docs/wp5/`) |
| WP6 | Données, modèles, compression, déploiement Edge/Fog/Cloud | **À implémenter** |

## 2. Inventaire des fichiers

### Documents originaux (`docs/original_documents/`)
- `09-jalon 1 (1).pdf` — fiche projet WP1 (copie `docs/wp1/`).
- `09-jalon 2 (2).pdf` — rapport Jalon 2 officiel.
- `Dossier_Jalon2_Equipe09.pdf` (dans le ZIP BatteryMeter) — dossier Jalon 2 détaillé.
- `Cahier_des_charges_...docx` — exigences E1–E8, scénarios §4.2, lots WP1–WP10, Annexe F.
- `Compte_Rendu_Jalon3_...pdf` — bilan WP4/WP5 (copie `docs/wp4/`, `docs/wp5/`).
- `Modele_Gantt_Projet_AIoT_M2_I2A.xlsx`, `Gantt_AIoT_Equipe09_J2.xlsx` — Gantt.
- `SEI2027-Equipe09-BatteryMeter-main.zip` — dépôt Jalon 2 (firmware, simulation, données).
- `Jalon3_Equipe09_WP4_WP5.zip` — code WP4/WP5 (broker, fog_service, cloud API, simulateur).

### Code
- `firmware/esp32/` : `sketch.ino` (4 tâches FreeRTOS : acq/trait/com/affich),
  `diagram.json`, `ads1115.chip.*`, `libraries.txt`, `edge_mqtt_esp32.h` (client
  ESP-IDF MQTT avec QoS 1, prêt pour Jalon 3).
- `fog/` : `docker-compose.yml` (mosquitto + fog-service + nodered),
  `mosquitto/config/{mosquitto.conf,acl}` (+ `passwd` généré par script, non commité),
  `fog_service/fog_service.py` (abonné `m2i2a/equipe09/edge/#`, SQLite WAL, tampon
  `synced`, synchro REST Cloud, inférence Fog si `model_fog.joblib` présent),
  `nodered/flows.json` (dashboard).
- `cloud/` : `app.py` FastAPI (`POST /api/v1/mesures`, `POST /api/v1/inference`,
  `GET /api/v1/modeles/{version}`, `GET /api/v1/tests`), SQLite `cloud_battery.db`,
  charge `models/model_cloud.joblib` si présent.
- `scripts/` : `setup_security.{sh,ps1}`, `validation/simulate_edge_e2e.py`.
- `docs/wp3/` : preuves Wokwi (chronogramme, captures) + extrait données simulation.
- `docs/wp4/environnement_jalon2/` : test Mosquitto local du Jalon 2 (archivé).

## 3. Architecture existante

```
ESP32/Wokwi ──MQTT QoS1──> Mosquitto (auth+ACL, 1883/8883)
                              │ m2i2a/equipe09/edge/{telemetrie,etat,fenetre,soh}
                              ▼
                    fog_service.py ──SQLite fog_battery.db (WAL, tampon synced)
                              │ POST /api/v1/mesures + /api/v1/inference (par lots)
                              ▼
                    Cloud FastAPI ──SQLite cloud_battery.db + model_cloud.joblib
Node-RED (:1880/ui) lit le broker ; scripts/dashboard_matplotlib.py (à recréer,
référencé dans le CR Jalon 3 mais absent du ZIP).
```

## 4. Statut WP1–WP6 et exigences manquantes

- WP1–WP5 : conformes aux jalons remis. `model_fog.joblib` et `model_cloud.joblib`
  **n'existent pas** → les services tournent en mode relais/heuristique
  (`cloud_heuristique_attente_wp6`).
- WP6 manquant en entier : dataset ≥1000 échantillons, modèles baseline+avancé,
  quantification int8, déploiement Edge/Fog/Cloud, étude comparative S1/S2/S3.

## 5. Problèmes et incohérences détectés

1. **Contrat de features `fenetre`** : le firmware `sketch.ino` publie
   `{"v_debut","v_fin","pente_mv_min","i_moy","t_max"}` avec `i_moy` **en ampères**
   et `t_max`. `fog_service.py` et `cloud/app.py` attendent `i_moy_ma` (mA) et
   `t_max_c`. Le simulateur Python envoie déjà le schéma canonique. → Risque de
   features nulles (i_moy=0) en production réelle. **Correctif WP6** : schéma
   canonique unique + tolérance rétro-compatible dans fog/cloud.
2. **Endpoint modèles Cloud** : `GET /api/v1/modeles/{version}` cherche
   `model_fog_{version}.joblib` / `model_fog_latest.joblib` — noms incohérents avec
   `model_cloud.joblib` chargé au démarrage et avec le rôle Fog←Cloud décrit au
   Jalon 2. **Correctif WP6**.
3. **`dashboard_matplotlib.py` absent** : cité dans le compte rendu Jalon 3,
   introuvable dans le ZIP. **Recréé en WP6** (lit `fog/data/fog_battery.db`).
4. **Mapping des scénarios** : incohérence documentaire résolue — la fiche WP1
   utilisait S1=Edge/S3=Cloud, mais le dossier Jalon 2 documente explicitement le
   passage à la numérotation du CdC §4.2 : **S1=Cloud, S2=Fog, S3=Edge**. Le code
   (`SCENARIO=S2` fog, `"scenario":"S1"` cloud, `S3` edge) suit déjà le CdC.
   L'audit recommande de conserver cette convention et de la documenter.
5. **Données d'entraînement** : `telemetrie_simulation.csv` est une simulation
   Wokwi à potentiomètres, explicitement « ne sert pas à entraîner un modèle ».
   Aucun jeu de données réel de décharges n'existe → dataset WP6.1 à constituer
   (généré, documenté, ou public type NASA si accessible).
6. `fog/docker-compose.yml` monte `./models` qui n'existait pas → créé.
7. `passwd` Mosquitto et certificats : générés par `scripts/setup/` au runtime,
   jamais commités (correct).

## 6. Dépendances entre lots

WP3 (firmware, schéma `fenetre`) → WP4/WP5 (topics, SQLite, API) → WP6 (dataset
calé sur les 5 features, modèles `.joblib` déposés dans `fog/models/` et
`cloud/models/`, inférence Edge TinyML) → WP7 (campagne comparative, hors périmètre).

## 7. Plan d'implémentation WP6

1. **Dataset** : générateur Python de décharges Li-ion physiques (courbe OCV,
   résistance interne croissante avec le vieillissement, bruit capteurs),
   5 features fenêtre 180 s conformes au firmware, label SoH = Q_mesurée/Q_nom,
   split par cellule (anti-fuite). ≥1000 échantillons, tout étiqueté « synthétique ».
2. **Modèles** : baseline RandomForest ; avancé MLP (sklearn) ; métriques
   MAE/RMSE/R² + classification saine/dégradée/morte (seuils 80/50 du code existant).
3. **Compression** : quantification int8 par couche des poids du MLP → en-tête C
   `edge/src/model_edge_int8.h` + fonction d'inférence C + `test_data.h` (rejeu
   F.6) ; vérification numérique exacte en Python miroir ; tailles et MAE avant/
   après mesurés [M PC].
4. **Intégration** : `model_fog.joblib` → `fog/models/`, `model_cloud.joblib` →
   `cloud/models/`, correctif schéma `fenetre` firmware + tolérance fog/cloud,
   endpoint `/api/v1/modeles` corrigé, `dashboard_matplotlib.py` recréé.
5. **Comparaison** : tableau S1/S2/S3 étiqueté [M]/[I]/[E] (latence, taille,
   trafic, énergie estimée, robustesse).
6. **Tests** : pytest (dataset, modèles, schéma features, API TestClient, MQTT si
   broker disponible).

## 8. Risques

- Pas de matériel ESP32 ni de compilateur C sur ce poste → inférence Edge vérifiée
  numériquement (miroir Python des ops C) et non compilée : documenté [I]/[E].
- Dataset synthétique : documenté comme tel, avec modèle physique explicite ;
  limite assumée (le CdC l'autorise « avec mention explicite »).
- Docker/broker possiblement indisponibles → tests MQTT marqués skip si nécessaire.
