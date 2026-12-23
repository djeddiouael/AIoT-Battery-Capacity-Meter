# WP6 — IA : données, modèle, compression, déploiement (22/11–27/12/2026)

Livré le 22/12/2026. Documents :

- `WP6_OVERVIEW.md` — vue d'ensemble et résultats clés
- `DATASET_DOCUMENTATION.md` — dataset 1600 échantillons (simulé, documenté)
- `FEATURE_SCHEMA.md` — contrat canonique des 5 features
- `MODEL_DEVELOPMENT.md` — baseline RF + avancé MLP, protocole
- `MODEL_EVALUATION.md` — métriques et interprétation
- `MODEL_QUANTIZATION.md` — INT8 + export Edge
- `FOG_CLOUD_INTEGRATION.md` — intégration et test E2E réel
- `SCENARIO_COMPARISON.md` — étude S1/S2/S3
- `LIMITATIONS_AND_ASSUMPTIONS.md` — limites honnêtes

Code : `ai/` (dataset, modèles, résultats, tests), `scripts/{data,
training,deployment,validation}/`, `edge/src/`, `fog/models/`,
`cloud/models/`. Rapport : `reports/wp6/WP6_FINAL_REPORT.md`.

Statut : **terminé** (voir LIMITATIONS pour ce qui reste à vérifier sur
matériel réel).
