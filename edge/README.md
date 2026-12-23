# Edge — TinyML SoH (WP6.3)

Artefacts d'inférence embarquée pour l'ESP32 : MLP 5-64-32-1 quantifié
INT8, exporté en C99 sans dépendance.

## Fichiers (`edge/src/`)

| Fichier | Rôle |
|---|---|
| `model_edge_int8.h` | poids int8 + échelles + biais + normalisation (généré) |
| `soh_inference.h` | `soh_predict_edge(const float x[5])` → SoH % |
| `test_data.h` | 200 échantillons test + sorties attendues (rejeu F.6) |

## Contrat d'entrée

`x = {v_debut[V], v_fin[V], pente_mv_min[mV/min], i_moy_ma[mA], t_max_c[°C]}`
— ordre et unités figés (`ai/src/features/schema.py`,
`docs/wp6/FEATURE_SCHEMA.md`).

## Intégration firmware

```cpp
#include "soh_inference.h"   // edge/src/
// après la fenêtre 180 s (mêmes variables que le payload fenetre) :
float x[5] = { vFirst, s.v, pente_mv_min, i_moy_A * 1000.0f, tMaxWin };
float soh = soh_predict_edge(x);
// publier edge/soh avec methode="tinyml_int8"
```

## Statut

- Vérifié numériquement : le miroir Python des ops C reproduit le
  pipeline sklearn à <0,5 pt (MAE int8 = 7,68 vs 7,66 float).
- **Non compilé** sur ESP32/Wokwi (pas de toolchain ici) — voir
  `docs/wp6/LIMITATIONS_AND_ASSUMPTIONS.md`.
- Régénération : `python scripts/deployment/export_edge_model.py`.
