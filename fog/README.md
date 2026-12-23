# Fog — Équipe 09 (WP4/WP5 + intégration WP6)

Nœud Fog : broker MQTT sécurisé + service d'ingestion + inférence S2 +
stockage SQLite + dashboard Node-RED.

## Contenu

- `docker-compose.yml` — mosquitto + fog-service + nodered
- `mosquitto/config/` — `mosquitto.conf` (auth, ACL, TLS 8883), `acl`
- `fog_service/` — `fog_service.py`, Dockerfile, requirements
- `nodered/flows.json` — dashboard à importer
- `models/model_fog.joblib` — modèle S2 (copie du MLP WP6)
- `data/` — SQLite `fog_battery.db` (créé au runtime, non commité)

## Lancement

```bash
# 1. pile complète (Docker)
docker compose up -d --build

# 2. ou service seul en local (broker déjà lancé)
SCENARIO=S2 MQTT_HOST=localhost DB_PATH=./fog/data/fog_battery.db \
  MODEL_PATH=./fog/models/model_fog.joblib CLOUD_URL=http://localhost:8000 \
  python fog/fog_service/fog_service.py
```

Variables : `SCENARIO` (S1=Cloud, S2=Fog), `MQTT_*`, `CLOUD_URL`,
`DB_PATH`, `MODEL_PATH`.

## Schéma SQLite (`fog_battery.db`, WAL)

`telemetrie`, `etats`, `fenetres`, `resultats_soh` — voir
`fog_service.py:init_db`. Tampon hors-ligne : colonnes `synced`.

## Dashboard

Node-RED : http://localhost:1880 → importer `nodered/flows.json` → `/ui`.
Ou `python scripts/dashboard_matplotlib.py --db fog/data/fog_battery.db`.
