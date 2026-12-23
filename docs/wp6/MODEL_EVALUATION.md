# WP6 — Évaluation des modèles

Protocole et résultats complets : `MODEL_DEVELOPMENT.md` +
`ai/results/metrics/wp6_metrics.json`.

## Métriques de régression (SoH, points de %)

| Modèle | MAE ↓ | RMSE ↓ | R² ↑ |
|---|---|---|---|
| Linéaire | 8.00 | 9.73 | 0.574 |
| RF (baseline) | 7.76 | 9.81 | 0.567 |
| **MLP (avancé)** | **7.66** | **9.62** | **0.584** |

## Classification d'état (saine ≥80 / dégradée 50–80 / morte <50)

| Modèle | Accuracy | Precision macro | Recall macro | F1 macro |
|---|---|---|---|---|
| Linéaire | 0.771 | — | — | 0.687 |
| RF | 0.779 | — | — | 0.605 |
| MLP | 0.771 | — | — | 0.625 |

Matrice de confusion MLP : `ai/results/figures/confusion_matrix_mlp.png`.

## Interprétation honnête

- MAE ≈ 7,7 points de SoH : **élevé en absolu** mais attendu — la prédiction
  du SoH sur 180 s avec 5 features est un problème intrinsèquement dur
  (cf. littérature [3][4] : la prédiction précoce reste un défi même avec
  des centaines de cycles de données).
- L'**utilité système** n'est pas la précision absolue mais le **gain de
  temps** : le banc met >1 h (souvent ~10 h) pour une cellule saine ;
  l'estimation est disponible à 180 s. Un erreur de ±8 pts sur un tri
  saine/morte reste opérationnellement utile pour le tri de cellules
  (cas d'usage WP1).
- Sur données simulées, ces chiffres sont **indicatifs** [I] : à re-mesurer
  sur décharges réelles (limitation documentée).

## Vérifications de cohérence

- `test_feature_order_contract` : permuter les features change la
  prédiction → l'ordre canonique est bien contractuel.
- `test_deployed_models_identical` : les 3 copies `.joblib` sont
  identiques (md5).
- `test_int8_npz_consistency` : le npz int8 reproduit le pipeline à <0,5 pt.
