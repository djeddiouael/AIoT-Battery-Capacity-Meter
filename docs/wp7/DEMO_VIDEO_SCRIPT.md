# WP7 — Vidéo de démonstration (3–5 min) : script proposé

> La vidéo doit être enregistrée par l'équipe. Ce script garantit que tous
> les points exigés sont visibles à l'écran.

## Séquence suggérée

| Temps | Action à l'écran | Ce que le jury doit voir |
|---|---|---|
| 0:00–0:30 | Ouvrir `docs/wp7/COMPARATIVE_STUDY.md` + `scenario_study.csv` | Le protocole et les métriques [M]/[E] |
| 0:30–1:15 | `python scripts/wp7/run_bench.py --quick` dans le terminal | La chaîne réelle MQTT + Fog + Cloud en action |
| 1:15–2:00 | Ouvrir `ai/results/wp7/figures/latency_scenarios.png` | S1 ≈ 41 ms (était 2,9 s en polling) vs S2 ≈ 21 ms vs S3 ≈ 6 ms |
| 2:00–2:45 | `network_volume.png` + `quality_size_latency.png` | Trafic, taille modèle, MAE identique |
| 2:45–3:30 | `bench_robustness.csv` + explication coupure broker | 5/5 messages récupérés, ~30 s de reprise |
| 3:30–4:30 | Wokwi : `firmware/esp32/wokwi_soh_test` Serial Monitor | Inférence int8 sur ESP32, MAE = 0,000 |
| 4:30–5:00 | `docs/wp7/COMPARATIVE_STUDY.md` §3 recommandation | Placement hybride justifié par les mesures |

## Checklist avant enregistrement

- [ ] Terminal visible avec les commandes (pas de cheat sheet caché)
- [ ] Serial Wokwi visible : "MAE vs attendu = 0.000"
- [ ] Les 3 figures WP7 affichées une par une
- [ ] Durée totale 3–5 min
- [ ] Sous-titres ou voix off expliquant [M] vs [E]
