# WP6 — Rapport final

Équipe 09 — Battery Capacity Meter · Estimation Edge AI du SoH des
batteries Li-ion · Master 2 I2A, UMBB · 22/12/2026

## 1. Objectif

Réaliser le lot WP6 du cahier des charges : constituer un dataset SoH,
entraîner et comparer des modèles, les compresser pour l'Edge, et les
déployer sur les trois couches (Edge/Fog/Cloud) avec étude comparative
des scénarios S1/S2/S3.

## 2. Dataset et sources

- **100 % simulé** — modèle physique documenté (OCV, R0/τ liés au SoH,
  auto-chauffement, bruit capteurs, coupure 3,00 V). Justification :
  aucune décharge réelle disponible (banc = tests Wokwi à
  potentiomètres, non utilisables).
- 1600 échantillons / 800 cellules, 2 tests/cellule, split par cellule
  (1120/240/240) anti-fuite.
- Détail : `docs/wp6/DATASET_DOCUMENTATION.md`,
  `ai/dataset/processed/dataset_meta.json`.

## 3. Prétraitement et features

- 5 features canoniques de la fenêtre 180 s (contrat unique
  `ai/src/features/schema.py`, aliases legacy acceptés).
- Nettoyage : NaN/doublons/validations physiques — 0 rejet final.
- Pas de feature engineering supplémentaire : les grandeurs dérivées
  sont calculées par le firmware.

## 4. Modèles

| Rôle | Modèle | MAE test | R² |
|---|---|---|---|
| Référence | Régression linéaire | 8.00 | 0.574 |
| **Baseline** | Random Forest (200 arbres) | 7.76 | 0.567 |
| **Avancé** | MLP Pipeline 5-64-32-1 | **7.66** | **0.584** |

Le MLP est déployé à l'identique sur Fog et Cloud ; int8 sur Edge.

## 5. Quantification

INT8 symétrique par tenseur (weight-only) : poids 9988→2788 o (−72 %),
**MAE 7.664→7.676 (+0,012 pt)** — perte négligeable. Artefacts C99
`edge/src/` prêts pour ESP32 (non compilés — voir §12).

## 6. Déploiement et intégration

- Fog : `model_fog.joblib` + extraction de features tolérante + validation.
- Cloud : `model_cloud.joblib` + API durcie (422, endpoint `/modeles` réparé).
- Edge : payload `fenetre` migré au schéma canonique ; modèle int8 exporté.
- **E2E réel vérifié** : broker MQTT + fog_service + FastAPI + simulateur
  → S1 et S2 infèrent en live, alias legacy compatibles, 422 sur payload
  invalide.

## 7. Comparaison des scénarios

Voir `docs/wp6/SCENARIO_COMPARISON.md` +
`ai/results/comparisons/scenario_comparison.csv`. Synthèse : qualité
identique partout ; S3 minimal en latence/réseau/énergie et maximal en
robustesse ; S2 bon compromis (recommandé comme placement principal) ;
S1 dépend du Cloud mais centralise supervision et ré-entraînement.

## 8. Tests

`python -m pytest ai/tests tests -q` → **31 passed** :
- dataset (taille, ranges, anti-fuite) — 6 tests
- schéma features (canonique + legacy + invalides) — 7 tests
- modèles (chargement, ordre, npz int8, copies identiques) — 6 tests
- API Cloud (TestClient : health, inference, 422, mesures, modeles) — 8 tests
- Fog features unitaires — 3 tests
- MQTT pub/sub réel (skip si pas de broker) — 1 test

## 9. Résultats numériques clés

- MAE SoH : 7.66 pts (MLP), 7.76 (RF), 8.00 (linéaire) — jeu test 240.
- Quantification : +0,012 pt MAE, −72 % poids.
- Inférence : 0,177 ms PC (pipeline) ; <1 ms ESP32 estimé [E].
- Trafic : ~8,2 Ko/min montant en S1/S2 ; réduit en S3.
- E2E live : fog_ml=cloud_ml=54.33 sur payload test ; S1 relayé OK.

## 10. Limitations

Dataset synthétique, MAE élevé (limite features 180 s), Edge non compilé
sur ESP32, latences réseau/énergie estimées, Mosquitto+ACL non rejoué
(Docker éteint — amqtt anonyme en substitut de test), Node-RED non
re-testé. Détail : `docs/wp6/LIMITATIONS_AND_ASSUMPTIONS.md`.

## 11. Travail restant (WP7/WP8 — non implémenté)

- Campagne expérimentale répétée (latence e2e mesurée, robustesse
  coupures, volumes réels) — WP7.
- Passage sur matériel réel ESP32 + Wokwi, rejeu `test_data.h`.
- Ré-entraînement/supervision continue, OTA modèle.
- Rapport final 15-25 p., diaporama, vidéo, archive ZIP, Gantt final.

## 12. Fichiers créés/modifiés (WP6)

Créés : `scripts/data/generate_battery_dataset.py`,
`scripts/training/train_wp6_models.py`,
`scripts/deployment/export_edge_model.py`,
`scripts/dashboard_matplotlib.py`,
`scripts/validation/local_mqtt_broker.py` + `amqtt_broker.yaml`,
`ai/src/features/schema.py`, `ai/tests/*`, `tests/*`,
`edge/src/{model_edge_int8.h,soh_inference.h,test_data.h}`,
`ai/dataset/**`, `ai/models/**`, `ai/results/**`, `docs/wp6/*`,
`docs/audit/PROJECT_AUDIT.md`, `docs/architecture/ARCHITECTURE.md`,
`reports/wp6/WP6_FINAL_REPORT.md` (ce fichier).

Modifiés : `firmware/esp32/sketch.ino` (payload fenetre canonique),
`fog/fog_service/fog_service.py` (features canoniques + validation +
normalisation DB), `cloud/app.py` (features + 422 + endpoint modeles),
`scripts/validation/simulate_edge_e2e.py` (edge/soh S3).

Copié (inchangé) : tout le code WP1–WP5 dans la nouvelle arborescence ;
originaux conservés dans `docs/original_documents/`.
