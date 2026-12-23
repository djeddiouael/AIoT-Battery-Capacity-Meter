# WP7 — Banc de mesure : protocole

**Objectif** : mesurer sur la chaîne réelle (broker MQTT + fog_service + API
Cloud FastAPI) les métriques exigées par la section 4.2 du cahier des charges
pour les scénarios S1 (Cloud), S2 (Fog), S3 (Edge).

## Environnement de mesure [M]

| Composant | Détail |
|---|---|
| Broker MQTT | amqtt (Python), localhost:1883, QoS 1 |
| Fog | `fog/fog_service/fog_service.py`, `SCENARIO=S1` puis `S2` |
| Cloud | `cloud/app.py` (FastAPI/uvicorn), localhost:8000 |
| Edge | simulateur Python publiant `edge/fenetre` / `edge/soh` |
| Machine | PC Windows (pas de matériel ESP32 — voir Limites) |

## Protocole

1. **Latence E2E** : N=15 fenêtres de features publiées toutes les 2 s sur
   `m2i2a/equipe09/edge/fenetre`. Un abonné mesure le temps entre
   `publish()` et la réception du `fog/soh` correspondant (appariement FIFO,
   ordre garanti par QoS 1 et la boucle de synchronisation séquentielle).
   - S2 : inférence immédiate au Fog → latence = MQTT + inférence (~0,18 ms).
   - S1 : la fenêtre est stockée puis synchronisée vers le Cloud. La boucle
     est **événementielle** (réveil à chaque insertion, `SYNC_INTERVAL_S=5`
     en filet de sécurité) ; une variante polling a été mesurée pour
     comparaison (`bench_S1_polling.csv`).
   - S3 : latence = inférence Edge int8 (2,317 ms mesurée Wokwi [I-sim]) +
     publication MQTT `edge/soh` (puback mesuré [M]).
   - **Précautions banc** : le subscriber attend le SUBACK avant le premier
     envoi et le Fog dispose de 6 s de démarrage (import sklearn + chargement
     joblib) — sinon la première fenêtre peut être publiée avant l'abonnement
     du Fog et perdu silencieusement.
2. **Réseau** : comptage réel des octets payload par topic, ramené en Ko/min.
   S1 ajoute le POST REST Fog→Cloud (≈ taille d'une fenêtre).
3. **Robustesse** : 3 fenêtres OK → arrêt du broker (~12 s) → 5 fenêtres
   publiées pendant la coupure → redémarrage → mesure du temps de reprise et
   du nombre de `fog/soh` reçus après récupération.

## Reproduction

```bash
python scripts/wp7/run_bench.py --n 15 --interval 2.0
python scripts/wp7/analyze_results.py
```

Résultats : `ai/results/wp7/bench_all.csv`, `scenario_study.csv`,
`figures/*.png`. Banc de test DB isolées : `ai/results/wp7/fog_bench_*.db`.
Runs conservés : `verified_model_fix/` (référence actuelle, Cloud `cloud_ml`),
`pre_model_fix/` (Cloud heuristique, avant correctif MODELS_DIR),
`bench_S1_polling.csv` / `bench_all_polling.csv` (variante polling 5 s).
