# WP6.2 — Développement et évaluation des modèles

## Protocole

- Cible : `soh_pct` (0–100), régression.
- Features : les 5 du contrat (`FEATURE_SCHEMA.md`), **sans feature
  engineering supplémentaire** — les grandeurs dérivées sont déjà calculées
  par le firmware (pente, moyennes, max).
- Split : par cellule (anti-fuite), train 1120 / val 240 / test 240.
- Reproductibilité : `random_state=42` partout, seed dataset 20261222.
- Normalisation : `StandardScaler` **dans le Pipeline** joblib → Fog et
  Cloud reçoivent un objet unique `predict()`-able, aucune pré-normalisation
  côté service.

## Modèles

### Référence simple — Régression linéaire
`LinearRegression` — baseline minimal du CdC.

### Baseline — Random Forest
`RandomForestRegressor(n_estimators=200, max_depth=14, min_samples_leaf=2)`.
Choisie car robuste sur petit jeu tabulaire et peu sensible à la mise à
l'échelle ; sert de référence « classique » face au MLP.

### Avancé — MLP
`Pipeline(StandardScaler, MLPRegressor(64,32), relu, adam, alpha=1e-4,
early_stopping, max_iter=1500)` — 2 497 paramètres. Petit réseau dense,
justifié par : (a) l'export INT8 Edge trivial (poids seuls), (b) la taille
du jeu (1600) incompatible avec CNN/transformers, (c) l'absence de
structure séquentielle dans les 5 features (pas de 1D-CNN pertinent).

Entraînement : 7,5 s sur PC portable. `n_iter` convergé via early stopping.

## Résultats (jeu de test, 240 échantillons / cellules invisibles)

| Modèle | MAE | RMSE | R² | Acc. état | F1 macro |
|---|---|---|---|---|---|
| Linéaire | 8.00 | 9.73 | 0.574 | 0.771 | 0.687 |
| Random Forest | 7.76 | 9.81 | 0.567 | 0.779 | 0.605 |
| **MLP** | **7.66** | **9.62** | **0.584** | 0.771 | 0.625 |

Observations :
- Les trois modèles sont proches → **limite d'information des features**,
  pas de sous-apprentissage (HGB/ExtraTrees testés : 8.7/7.9 MAE).
- Le MLP est retenu comme modèle déployé : meilleure MAE + export int8
  naturel. L'écart avec la baseline est faible mais réel.
- Classification d'état (seuils 80/50 %) : ~77 % d'exactitude — le flou de
  SoH autour des seuils domine les erreurs.

## Figures (`ai/results/figures/`)

- `soh_pred_vs_true.png` — nuage prédit vs réel (RF, MLP)
- `mlp_residuals.png` — distribution des résidus MLP
- `confusion_matrix_mlp.png` — états saine/dégradée/morte
- `mae_comparison.png` — MAE des 3 modèles
- `dataset_eda.png` — distribution SoH + corrélations features

## Artefacts

- `ai/models/baseline/model_rf.joblib`, `model_linear.joblib`
- `ai/models/advanced/model_mlp.joblib` (Pipeline)
- `ai/models/metadata/training_meta.json`
- `ai/results/metrics/{wp6_metrics.json, model_comparison.csv}`
- `ai/results/predictions/test_predictions.csv`
- `fog/models/model_fog.joblib`, `cloud/models/model_cloud.joblib`
  (copies octet-pour-octet du MLP — même modèle partout)
