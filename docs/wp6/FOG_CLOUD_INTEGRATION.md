# WP6 — Intégration Fog / Cloud / Edge

## Fog (S2) — `fog/fog_service/fog_service.py`

- Modèle : `fog/models/model_fog.joblib` (Pipeline MLP, 80 Ko) chargé au
  démarrage si présent (`MODEL_PATH`, défaut `/models/model_fog.joblib`
  dans le conteneur ; `./fog/models/model_fog.joblib` en local).
- Scénario : `SCENARIO=S2` → à chaque `edge/fenetre`, inférence locale,
  publication `fog/soh` (QoS 1) + insertion `resultats_soh`.
- **Correctif WP6** : `extract_features_canoniques()` accepte le schéma
  canonique ET les aliases legacy (`i_moy` A→mA, `t_max`) ; validation
  physique (V∈[2,5;4,5], I∈[0;2000] mA) ; colonnes `fenetres` normalisées
  en base même pour les anciens payloads.
- Mode `SCENARIO=S1` : la fenêtre est transmise au Cloud par le tampon
  `synced` et le résultat Cloud est relayé sur `fog/soh`.
- Robustesse : tampon SQLite hors-ligne (`synced=0`), resync auto toutes
  les 5 s — **vérifié en live** (coupure Cloud = file d'attente).

## Cloud (S1) — `cloud/app.py`

- Modèle : `cloud/models/model_cloud.joblib` chargé au startup
  (`MODELS_DIR`, `MODEL_CLOUD_PATH`).
- `POST /api/v1/inference` : features canoniques + aliases, **422** si
  invalide (auparavant : défauts silencieux 4,1/3,9/−20/500/25 — corrigé).
- `GET /api/v1/modeles` (nouveau) : liste les `.joblib` du dossier.
- `GET /api/v1/modeles/{version}` : **corrigé** — `latest`/`cloud` →
  `model_cloud.joblib`, `fog` → `model_fog.joblib`, sinon nom de fichier
  direct (avant : cherchait `model_fog_*.joblib` inexistants → 404).
- Persistance : tables `mesures` + `inferences` dans `cloud_battery.db`.

## Edge (S3) — `edge/src/` + `firmware/esp32/`

- `sketch.ino` : payload `fenetre` migré au schéma canonique
  (`i_moy_ma`, `t_max_c`, `ts` ajouté) — compatible avec les aliases
  côté services.
- `edge_mqtt_esp32.h` : client MQTT ESP-IDF QoS 1 (inchangé, WP4).
- `edge/src/` : modèle int8 + `soh_predict_edge()` + `test_data.h` —
  prêt à inclure ; non câblé (pas de toolchain, voir LIMITATIONS).
- `edge/soh` : le firmware publie déjà SoH par comptage de Coulomb en
  fin de test ; la version TinyML remplacera `methode` par `tinyml_int8`.

## Vérification E2E réelle (22/12/2026)

Chaîne exécutée sur ce PC : `amqtt` (broker MQTT 1883) + `fog_service.py`
+ `uvicorn app:app` + `simulate_edge_e2e.py`.

| Test | Résultat |
|---|---|
| Edge→MQTT→Fog stockage | 10 télémétries + 1 état + 1 fenêtre en SQLite ✓ |
| S2 fog_ml | `soh_pct=54.33`, topic `fog/soh` ✓ |
| Sync Fog→Cloud | 10 mesures + 1 inférence `cloud_ml` en base Cloud ✓ |
| S1 cloud_ml | fenêtre→Cloud→relais `fog/soh` `scenario:S1` ✓ |
| Payload legacy (`i_moy` A) | même prédiction 54.33 qu'en canonique ✓ |
| Payload incomplet | HTTP 422 ✓ |
| `/api/v1/modeles` | liste + téléchargement `latest` ✓ |
| `edge/soh` S3 | archivé dans `resultats_soh` ✓ |

Non testé ici : Mosquitto+ACL+TLS (Docker éteint), ESP32/Wokwi, Node-RED.
