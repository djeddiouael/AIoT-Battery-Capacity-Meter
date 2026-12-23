# Cloud — Équipe 09 (WP5 + intégration WP6)

API FastAPI : réception des mesures, inférence S1, versionnement des
modèles, supervision.

## Endpoints

| Route | Rôle |
|---|---|
| `GET /health` | état + `model_loaded` |
| `POST /api/v1/mesures` | lots de mesures (depuis Fog) |
| `POST /api/v1/inference` | fenêtre 180 s → SoH (features canoniques + aliases legacy ; 422 si invalide) |
| `GET /api/v1/modeles` | liste les `.joblib` |
| `GET /api/v1/modeles/{version}` | `latest`/`cloud` → `model_cloud.joblib`, `fog` → `model_fog.joblib`, sinon fichier direct |
| `GET /api/v1/tests` | compteurs + dernières inférences |

## Lancement

```bash
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
# ou : docker build -t eq09-cloud . && docker run -p 8000:8000 eq09-cloud
```

Variables : `CLOUD_DB_PATH` (défaut `./cloud_battery.db`),
`MODELS_DIR` (défaut `./models`).

## Modèles

`models/model_cloud.joblib` — Pipeline MLP WP6 (chargé au startup).
`models/model_fog.joblib` — même modèle, servi au Fog via
`GET /api/v1/modeles/fog` pour la mise à jour distante.
