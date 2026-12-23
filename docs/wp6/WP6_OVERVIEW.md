# WP6 — Vue d'ensemble : IA Edge/Fog/Cloud pour l'estimation du SoH

Équipe 09 — Battery Capacity Meter · Master 2 I2A, UMBB · 22/12/2026

## Objectif

Estimer le State of Health (SoH, %) d'une cellule Li-ion à partir des
**5 features de la fenêtre initiale de 180 s** de décharge, puis comparer
trois placements de l'inférence conformément au cahier des charges §4.2 :

| Scénario | Inférence | Implémentation |
|---|---|---|
| **S1** | Cloud | `POST /api/v1/inference` → `model_cloud.joblib` (FastAPI) |
| **S2** | Fog | `fog_service.py` → `model_fog.joblib` (si `SCENARIO=S2`) |
| **S3** | Edge | `soh_predict_edge()` int8 dans `edge/src/` (C99, ESP32-ready) |

## Contenu du lot

| Sous-livraison | Livrable | Fichier principal |
|---|---|---|
| WP6.1 | Dataset + preprocessing + splits | `ai/dataset/`, `scripts/data/generate_battery_dataset.py` |
| WP6.2 | Baseline + avancé + évaluation | `scripts/training/train_wp6_models.py`, `ai/models/`, `ai/results/` |
| WP6.3 | Quantification int8 + export Edge | `scripts/deployment/export_edge_model.py`, `edge/src/` |
| WP6.4 | Intégration Edge/Fog/Cloud + scénarios | `fog/`, `cloud/`, `docs/wp6/SCENARIO_COMPARISON.md` |

## Schéma de features canonique (contrat unique)

Voir `docs/wp6/FEATURE_SCHEMA.md`. Résumé : `v_debut[V]`, `v_fin[V]`,
`pente_mv_min[mV/min]`, `i_moy_ma[mA]`, `t_max_c[°C]` — ordre figé,
unités figées, aliases legacy (`i_moy` A, `t_max`) tolérés en entrée.

## Résultats clés (jeu de test, split par cellule)

| Modèle | MAE (pts SoH) | RMSE | R² | Acc. état |
|---|---|---|---|---|
| Régression linéaire | 8.00 | 9.73 | 0.574 | 0.771 |
| Random Forest (baseline) | 7.76 | 9.81 | 0.567 | 0.779 |
| **MLP 5-64-32-1 (avancé)** | **7.66** | **9.62** | **0.584** | **0.771** |
| MLP int8 (Edge) | 7.68 (+0.012) | — | — | 0.763 |

Le MLP est déployé à l'identique sur Fog (`model_fog.joblib`) et Cloud
(`model_cloud.joblib`) ; sa version int8 est embarquée côté Edge.

## Rejouer la chaîne complète

```bash
# 1. dataset + entrainement + export edge
python scripts/data/generate_battery_dataset.py
python scripts/training/train_wp6_models.py
python scripts/deployment/export_edge_model.py

# 2. pile complete (broker + fog + cloud) puis simulateur edge
python scripts/validation/local_mqtt_broker.py   # ou docker compose -f fog/docker-compose.yml
python -m uvicorn app:app --port 8000             # dans cloud/
SCENARIO=S2 python fog/fog_service/fog_service.py # dans la racine
python scripts/validation/simulate_edge_e2e.py

# 3. tests
python -m pytest ai/tests tests -q
```

## Limites principales (détaillées dans LIMITATIONS_AND_ASSUMPTIONS.md)

- Dataset **100 % simulé** (modèle physique documenté) — aucune décharge
  réelle disponible ; les résultats sont indicatifs, pas une validation
  terrain.
- Le modèle int8 Edge est **vérifié numériquement** (miroir exact des ops C)
  mais **non compilé sur ESP32** (pas de toolchain ni de Wokwi ici).
- MAE ~7.7 pts de SoH : plafond d'information des 5 features sur 180 s,
  cohérent avec la difficulté de la prédiction précoce rapportée en
  littérature [3][4] de la fiche WP1.
