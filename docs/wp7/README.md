# WP7 — Expérimentations et étude comparative

Contenu :

- `BENCH_PROTOCOL.md` — protocole de mesure (latence, réseau, robustesse)
- `COMPARATIVE_STUDY.md` — résultats chiffrés [M]/[I]/[E], discussion,
  recommandation de placement, encadré « Limites de la simulation »

Scripts :

- `scripts/wp7/run_bench.py` — banc de mesure E2E (broker + fog + cloud)
- `scripts/wp7/analyze_results.py` — analyse → `ai/results/wp7/`

Résultats : `ai/results/wp7/` (`bench_all.csv`, `scenario_study.csv`,
`figures/`).
