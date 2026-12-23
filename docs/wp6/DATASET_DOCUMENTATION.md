# WP6.1 — Documentation du dataset SoH

## Source et nature

**Dataset 100 % SIMULÉ** — aucune mesure réelle n'existe dans le projet :

- Le banc physique n'a produit que quelques tests Wokwi à potentiomètres
  (`docs/wp3/donnees/`), explicitement déclarés « ne servent pas à entraîner
  un modèle ».
- Aucun jeu public (NASA, etc.) n'a été retenu : la taille et le format des
  jeux publics de cycles complets ne correspondent pas à l'interface à
  5 features de la fenêtre 180 s du firmware, et aucun accès fiable n'a pu
  être vérifié dans le temps imparti.

Conformément au cahier des charges (« jeu de données public **ou généré par
la simulation**, au moins 1 000 échantillons, source et méthode documentées,
mention explicite »), le dataset est **généré par un modèle physique
documenté** (`scripts/data/generate_battery_dataset.py`). Il ne doit jamais
être présenté comme des mesures expérimentales.

## Modèle de génération (hypothèses physiques)

Pour chaque cellule (800) et chaque test (2 courants différents) :

- `Q_max = SoH × 4800 mAh` ; `SoH ~ U(0.45, 1.00)` — label = capacité
  mesurée par comptage de Coulomb jusqu'à coupure à 3,00 V, rapportée à
  4800 mAh (identique à la définition SoH du firmware).
- Tension de sortie : `V(t) = OCV(soc(t)) − I·R0 − I·Rpol·(1−e^(−t/τ))`,
  avec `soc(t)` = SOC restante, `R0` et `τ` **croissants quand le SoH
  baisse** (vieillissement : resistance interne et diffusion dégradées).
- OCV : interpolation d'une table Li-ion 18650 typique (3,00 V @0 % →
  4,20 V @100 %).
- Auto-chauffement `T(t) = T_amb + K·I²·R0·(1−e^(−t/900))`, `T_amb ~ U(15,35) °C`.
- Bruit capteurs : σV=2,5 mV, σI=6 mA, σT=0,2 °C (chaîne ADS1115+DS18B20).
- Départ « pleine charge » : `v_start ~ U(4,10 ; 4,18) V` → SOC initial
  résolu par inversion de la table OCV.

## Features (fenêtre des 180 premières secondes, 1 Hz — identique au firmware)

| Feature | Unité | Définition |
|---|---|---|
| `v_debut` | V | tension au 1er échantillon de la fenêtre |
| `v_fin` | V | tension au 180e échantillon |
| `pente_mv_min` | mV/min | `(v_fin − v_debut)·1000 / 3` |
| `i_moy_ma` | mA | courant moyen ×1000 (le firmware produit des A) |
| `t_max_c` | °C | température max de la fenêtre |

Label : `soh_pct` = Q_mesurée / 4800 mAh × 100.

## Statistiques (dataset_processed.csv — 1600 échantillons, 800 cellules)

| Feature | min | moy | max |
|---|---|---|---|
| v_debut (V) | 4.03 | 4.12 | 4.18 |
| v_fin (V) | 3.95 | 4.09 | 4.16 |
| pente_mv_min | −26.8 | −11.1 | −2.7 |
| i_moy_ma | 300 | 551 | 799 |
| t_max_c | 15.9 | 27.0 | 38.9 |
| **soh_pct** | **44.6** | **71.5** | **99.7** |

Classes (seuils 80/50 %) : saine 537, dégradée 929, morte 134.
Durée de test : 9 787 – 53 686 s (≈2,7–14,9 h) — cohérent avec une
décharge réelle à 0,3–0,8 A.

## Nettoyage (`clean_dataset`)

- NaN : 0 ; doublons : 0 ; invalides physiquement : 0 après calibrage
  thermique (voir `dataset_meta.json` → `cleaning`).
- Règles : plages V ∈ [2,5 ; 4,3], I ∈ [50 ; 1200] mA, T ∈ [−10 ; 80] °C,
  SoH ∈ ]0 ; 105], `v_fin ≤ v_debut`, `valide = 1`.

## Split anti-fuite

`GroupShuffleSplit` par `cell_id` : train 1120 / val 240 / test 240.
Les 2 tests d'une même cellule ne sont jamais des deux côtés — évaluation
sur cellules **invisibles** (vérifié par `test_no_cell_leakage`).

## Limites assumées

- Distribution SoH large et uniforme — pas forcément représentative du
  parc réel ; à documenter dans le rapport.
- Le label inclut l'effet rate-capacity (capacité apparente au courant de
  test) : deux tests de la même cellule à des courants différents ont des
  SoH mesurés différents — bruit de label physique réel, non supprimé.
- Bruit capteurs gaussien simple ; pas de dérive, hysteresis ou mémoire
  longue du modèle RC au-delà de τ.
