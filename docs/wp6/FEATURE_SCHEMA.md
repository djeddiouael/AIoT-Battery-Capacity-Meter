# WP6 — Contrat de features (schema canonique unique)

Source de vérité : `ai/src/features/schema.py`. Toute la chaîne
(firmware → MQTT → Fog → Cloud → modèles) utilise ce contrat.

## Topic et payload

Topic : `m2i2a/equipe09/edge/fenetre` (MQTT, QoS 1, une fois par test,
à la fin des 180 premières secondes de décharge).

```json
{
  "ts": 1797960147,
  "n": 180,
  "v_debut": 4.12,
  "v_fin": 3.95,
  "pente_mv_min": -25.0,
  "i_moy_ma": 600.0,
  "t_max_c": 28.0
}
```

## Champs

| Champ | Type | Unité | Requis | Règle de validation |
|---|---|---|---|---|
| `ts` | int | epoch s | non | défaut `time.time()` |
| `n` | int | échantillons | non | fenêtre = 180 |
| `v_debut` | float | V | **oui** | ∈ [2.5 ; 4.5] |
| `v_fin` | float | V | **oui** | ∈ [2.5 ; 4.5] |
| `pente_mv_min` | float | mV/min | **oui** | aucun bornage strict |
| `i_moy_ma` | float | **mA** | **oui** | ∈ [0 ; 2000] |
| `t_max_c` | float | °C | **oui** | aucun bornage strict |

Ordre du vecteur d'entrée modèle : `[v_debut, v_fin, pente_mv_min,
i_moy_ma, t_max_c]` — **figé**, toute permutation change la prédiction
(vérifié par `test_feature_order_contract`).

## Unités — point critique

Le firmware mesure le courant en **ampères** (`i_a`) ; le contrat exige
**mA** : `i_moy_ma = i_moy_A × 1000`. Le firmware publie désormais
`i_moy_ma` directement (correctif WP6 dans `sketch.ino`).

## Compatibilité ascendante (aliases legacy)

Payloads de l'ancien firmware Jalon 2 acceptés par `fog_service.py` et
`cloud/app.py` :

| Clé legacy | Conversion |
|---|---|
| `i_moy` (A) | `i_moy_ma = i_moy × 1000` |
| `t_max` (°C) | `t_max_c = t_max` |

Requête API équivalente : `POST /api/v1/inference` accepte le même JSON
(donc le même alias) — testé par `test_inference_legacy_aliases`.

Payload invalide → HTTP 422 (Cloud) / warning + pas d'inférence (Fog).

## Sorties (topic `m2i2a/equipe09/fog/soh`, retained=false)

```json
{"ts": 1797960147, "soh_pct": 54.33, "scenario": "S2",
 "methode": "fog_ml", "etat_cellule": "degradee"}
```

`scenario` ∈ {S1 Cloud, S2 Fog, S3 Edge} — numérotation du CdC §4.2.
`etat_cellule` : `saine` ≥ 80 %, `degradee` ∈ [50 ; 80[, `morte` < 50 %
(seuils identiques dans `schema.soh_to_etat`, `app.py`, `fog_service.py`).
