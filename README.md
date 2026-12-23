# AIoT Battery Capacity Meter — Équipe 09

Système AIoT d'estimation de l'état de santé (SoH) des batteries Li-ion :
acquisition Edge (ESP32 + FreeRTOS), broker MQTT sécurisé, Fog (stockage +
inférence locale), Cloud (API + inférence distante + supervision), et
modèle TinyML quantifié int8 pour l'Edge.

Master 2 I2A — UMBB · Module Systèmes Embarqués et IoT · 2026-2027

## Architecture

Voir `docs/architecture/ARCHITECTURE.md`. En bref :

```
ESP32/Wokwi ──MQTT QoS1──> Mosquitto (auth+ACL+TLS)
                              │ m2i2a/equipe09/edge/*
                    ┌─────────▼──────── Fog ─────────┐
                    │ fog_service.py + SQLite WAL    │
                    │ model_fog.joblib (S2)          │
                    │ Node-RED dashboard :1880       │
                    └─────────┬──────────────────────┘
                              │ REST /api/v1/*
                    ┌─────────▼─────── Cloud ─────────┐
                    │ FastAPI + SQLite                │
                    │ model_cloud.joblib (S1)         │
                    └─────────────────────────────────┘
                    Edge int8 (S3) : edge/src/*.h
```

Scénarios : **S1 = Cloud, S2 = Fog, S3 = Edge** (numérotation CdC §4.2).

## Structure du dépôt

| Dossier | Contenu |
|---|---|
| `docs/original_documents/` | PDFs, DOCX, XLSX, ZIPs sources (jalons 1-3, CdC) |
| `docs/wp1` … `docs/wp6` | documentation par lot de travail |
| `docs/audit/` | `PROJECT_AUDIT.md` |
| `docs/architecture/` | schéma et contrats |
| `docs/planification/` | Gantt |
| `firmware/esp32/` | sketch FreeRTOS + MQTT ESP-IDF + composant ADS1115 Wokwi |
| `edge/src/` | modèle int8 + inférence C + jeu de test (TinyML) |
| `fog/` | docker-compose, Mosquitto (config+ACL), fog_service, Node-RED, `models/` |
| `cloud/` | API FastAPI, Dockerfile, `models/` |
| `ai/` | dataset (raw/processed/splits), src, models, results, tests |
| `scripts/` | setup sécurité, génération dataset, training, export edge, simulateurs, dashboard |
| `tests/` | tests API, MQTT, intégration Fog |
| `reports/wp6/` | rapport final WP6 |

## Prérequis

- Python 3.10+ : `pip install -r requirements.txt`
- Docker Desktop (optionnel, pour la pile Fog conteneurisée)
- Pour l'ESP32 : Arduino IDE / PlatformIO + core ESP32 (Wokwi :
  https://wokwi.com/projects/482521322292156417)

## Installation et exécution

### 1. Sécurité MQTT (optionnel, génère `passwd` + certificats TLS)

```powershell
.\scripts\setup\setup_security.ps1     # Windows
# ou : bash scripts/setup/setup_security.sh
```

### 2. Dataset + modèles (WP6)

```bash
python scripts/data/generate_battery_dataset.py     # -> ai/dataset/
python scripts/training/train_wp6_models.py         # -> ai/models + fog/models + cloud/models
python scripts/deployment/export_edge_model.py      # -> edge/src/*.h + ai/models/quantized/
```

### 3. Services

```bash
# Cloud (API)
cd cloud && uvicorn app:app --host 0.0.0.0 --port 8000

# Fog — option A : Docker (recommandé)
cd fog && docker compose up -d --build        # mosquitto+fog+nodered

# Fog — option B : broker local sans Docker (tests)
python scripts/validation/local_mqtt_broker.py  # amqtt anonyme, TEST ONLY
cd .. && SCENARIO=S2 python fog/fog_service/fog_service.py

# Edge simulé
python scripts/validation/simulate_edge_e2e.py
```

Node-RED : http://localhost:1880 → importer `fog/nodered/flows.json` → UI sur `/ui`.
Dashboard Matplotlib : `python scripts/dashboard_matplotlib.py --db fog/data/fog_battery.db`.

### 4. Tests

```bash
python -m pytest ai/tests tests -q
```

## Résultats WP6 (résumé)

- Dataset : 1600 échantillons / 800 cellules (simulé, documenté).
- Modèles : linéaire MAE 8.00 · RF 7.76 · **MLP 7.66** (R² 0.584).
- Quantification int8 : MAE +0.012, poids −72 %.
- Edge/Fog/Cloud : E2E MQTT+REST vérifié en live (S1, S2).
- Détail : `reports/wp6/WP6_FINAL_REPORT.md`, `docs/wp6/`.

## Résultats WP7 (résumé)

- Banc de mesure E2E réel (broker + fog + cloud) : `scripts/wp7/run_bench.py`.
- Latence E2E mesurée : **S3 ≈ 5,6 ms · S2 ≈ 21,3 ms · S1 ≈ 41,2 ms** (sync événementielle, Cloud `cloud_ml` vérifié ; polling 5 s mesuré à 2 881 ms).
- Réseau : S1 ~15,5 · S2 ~7,1 · S3 ~4,1 Ko/min [M].
- Robustesse : coupure broker 12 s → 5/5 messages récupérés, reprise ~30 s [M].
- Recommandation : placement hybride S2 principal + S3 décision + S1 supervision.
- Détail : `docs/wp7/`, `ai/results/wp7/`, `reports/wp7/`.

## État et limites

WP1–WP7 livrés. WP8 (rapport final consolidé, vidéo, archive de dépôt)
restant. Dataset simulé et mesures sur PC/Wokwi — voir
`docs/wp6/LIMITATIONS_AND_ASSUMPTIONS.md` et `docs/wp7/COMPARATIVE_STUDY.md`
(encadré Limites de la simulation).
