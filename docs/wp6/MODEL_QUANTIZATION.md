# WP6.3 — Compression et déploiement Edge

## Stratégie retenue : quantification INT8 des poids (weight-only)

Le modèle avancé est un MLP dense 5→64→32→1 (2 497 paramètres). Options
évaluées :

| Option | Décision |
|---|---|
| INT8 quantization | **Retenue** — compatible MLP, export C trivial, exigence CdC |
| Pruning | Non retenu : seulement 2,5 k paramètres, gain marginal |
| Distillation | Non retenu : le professeur = l'élève (même MLP) |
| TFLite Micro | Non retenu : pas de TensorFlow dans l'environnement ; le C généré est plus léger et auditable |

Schéma : **symétrique par tenseur**, `scale = max|W|/127`, `w_q = round(W/scale)`
∈ [−127 ; 127]. Biais, normalisation (StandardScaler) et accumulation en
float32 — coût négligeable (≈400 o) et précision conservée. C'est le schéma
« weight-only int8 » standard du TinyML.

## Résultats de compression [M sur PC]

| Métrique | float32 | int8 | Gain |
|---|---|---|---|
| Poids | 9 988 o | 2 788 o | **−72 %** |
| Taille artefact | — | npz 6 138 o / `model_edge_int8.h` 12,6 Ko (texte C) | — |
| MAE test | 7.664 | 7.676 | **+0,012 pt** |
| Écart max de prédiction | — | 0,371 pt SoH | — |
| Accuracy état | 0.771 | 0.763 | −0,008 |

La perte de précision est **négligeable** — la quantification est validée.

## Artefacts Edge (`edge/src/`)

| Fichier | Rôle |
|---|---|
| `model_edge_int8.h` | poids int8 + échelles + biais + moyenne/scale du scaler (tableaux `static const`) |
| `soh_inference.h` | `soh_predict_edge(x[5])` — C99, ~2500 MAC float, buffer ~512 o stack |
| `test_data.h` | 200 échantillons du jeu de test + sorties attendues int8 (rejeu Annexe F.6) |

Intégration firmware : `#include "soh_inference.h"` dans `sketch.ino`,
appel après la fenêtre 180 s avec `[v_debut, v_fin, pente_mv_min,
i_moy_ma, t_max_c]` → publier `edge/soh` avec `methode:"tinyml_int8"`.
**Non câblé dans sketch.ino** : pas de toolchain ESP32 ni de Wokwi
disponible ici — l'intégration est documentée, pas vérifiée à la
compilation (voir LIMITATIONS).

## Estimations ESP32 [E]

- Flash : ~3,3 Ko (poids+biais+scaler) ≪ 520 Ko RAM / 4 Mo flash.
- RAM : buffer ~512 o + file existante.
- Latence : ~2 500 MAC → **< 1 ms à 240 MHz** [E, ordre de grandeur].
- Énergie : une inférence par test (toutes les 3 min de fenêtre) →
  coût marginal négligeable vs radio Wi-Fi.

## Vérification

- `test_int8_npz_consistency` : npz int8 ≡ pipeline sklearn à <0,5 pt.
- Le miroir Python de `export_edge_model.py` reproduit **exactement** les
  opérations du C généré (même ordre, mêmes types) — l'écart mesuré
  (0,37 pt max) est la borne de la quantification int8.
- **Non vérifié** : compilation C sur ESP32, exécution Wokwi, mesure
  `micros()` réelle — à faire lors du passage au réel (WP10/démo).
